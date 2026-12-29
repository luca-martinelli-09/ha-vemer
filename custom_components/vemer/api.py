"""Vemer cloud API client."""

import asyncio
from datetime import date
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout
from homeassistant.exceptions import HomeAssistantError

from .const import (
    BASE_URL,
    REQUEST_TIMEOUT,
    STATUS_INVALID_SESSION,
    STATUS_OK,
    WIFI_FIELD,
    Mode,
)

type Json = dict[str, Any]

# Fields that GetAdvancedSettings returns but SaveAdvancedSettings does not accept.
READ_ONLY_SETTINGS = {
    "StatusCode",
    "TensioneBatteria",
    "TodayProgramDetails",
    "TodayProgramName",
    "dtLastCommunication",
    "flOnline",
    "vlSogliaBatteria",
    "vlTempoMedioModem",
    *(f"debug_info{index}" for index in range(8)),
}


class VemerError(HomeAssistantError):
    """The API refused the request."""


class VemerAuthError(VemerError):
    """Credentials refused."""


class VemerSessionLostError(VemerError):
    """Another login, usually the app, closed the session."""


class VemerConnectionError(VemerError):
    """API unreachable or unreadable reply."""


class VemerClient:
    """Authenticated session with the Vemer API."""

    def __init__(self, session: ClientSession, username: str, password: str) -> None:
        """Prepare the client without contacting the server."""
        self._session = session
        self._credentials = {"User": username, "Password": password}
        self._auth: Json = {}
        # A login can invalidate the previous token: one request at a time.
        self._lock = asyncio.Lock()

    async def login(self) -> int:
        """Open the session and return the user id."""
        async with self._lock:
            return await self._login()

    async def get_devices(self) -> dict[int, str]:
        """Return the thermostats of the account: id -> name."""
        reply = await self._call("GetMithosListV3")
        return {
            device["Id"]: device.get("deDescrizione") or f"Vemer {device['Id']}"
            for group in reply.get("List") or []
            for device in group.get("List") or []
        }

    async def get_status(self, device_id: int, *, relogin: bool = True) -> Json:
        """Read the status of a thermostat."""
        return await self._call("GetStatus", relogin=relogin, idMithos=device_id)

    async def get_wifi_signal(self, device_id: int) -> int | None:
        """Read the Wi-Fi signal, in dBm, without reopening a lost session."""
        reply = await self._call("GetMithosSettings", relogin=False, idMithos=device_id)
        signal: int | None = reply.get(WIFI_FIELD)
        return signal

    async def get_programs(self) -> list[Json]:
        """Return the weekly programs of the account."""
        reply = await self._call("GetUserPrograms", service="Program")
        return reply.get("Programs") or []

    async def get_program(self, program_id: int) -> Json:
        """Read the schedule of a program."""
        reply = await self._call(
            "GetUserProgram", service="Program", idProgramma=program_id
        )
        program: Json | None = reply.get("Program")
        if not program:
            raise VemerError(f"Program {program_id} not found")
        return program

    async def save_program(self, program: Json) -> None:
        """Overwrite a program."""
        await self._call("SaveUserProgram", service="Program", Program=program)

    async def create_program(self, program: Json) -> int:
        """Create a program and return its id."""
        reply = await self._call(
            "CreateUserProgram", service="Program", Program=program
        )
        return int(reply["idProgramma"])

    async def delete_program(self, program_id: int) -> None:
        """Delete a program from the account."""
        await self._call("DeleteUserProgram", service="Program", idProgramma=program_id)

    async def get_settings(self, device_id: int) -> Json:
        """Read the advanced settings, including the T1-T3 temperatures."""
        return await self._call("GetAdvancedSettings", idMithos=device_id)

    async def save_settings(self, settings: Json) -> None:
        """Overwrite all the advanced settings with the ones read and changed."""
        await self._call(
            "SaveAdvancedSettings",
            **{k: v for k, v in settings.items() if k not in READ_ONLY_SETTINGS},
        )

    async def get_holidays(self, device_id: int) -> list[date]:
        """Return the holidays, day by day."""
        reply = await self._call(
            "ViewYearHolidays", service="Holidays", idMithos=device_id
        )
        try:
            return [date.fromisoformat(day) for day in reply.get("Dates") or []]
        except ValueError as err:
            raise VemerError(f"Unrecognized holiday date: {err}") from err

    async def save_holiday(self, device_id: int, first: date, last: date) -> None:
        """Add a holiday; the last day is included."""
        await self._holiday("SaveHolidayFlutter", device_id, first, last)

    async def delete_holiday(self, device_id: int, first: date, last: date) -> None:
        """Delete the given holidays, last day included."""
        await self._holiday("DeleteHolidayFlutter", device_id, first, last)

    async def unlock(self, device_id: int) -> None:
        """Cancel the change made on the panel."""
        await self._call("Unlock", idMithos=device_id)

    async def turn_off(self, device_id: int) -> None:
        """Turn the thermostat off."""
        await self._call("SetMithosOff", idMithos=device_id)

    async def set_season(self, device_id: int, summer: bool) -> None:
        """Switch to summer (cooling) or winter (heating)."""
        await self._call("SetSeason", idMithos=device_id, flSummer=summer)

    async def set_program(self, device_id: int, program_id: int) -> None:
        """Start a weekly program."""
        await self._call(
            "SetMode",
            idMithos=device_id,
            cdStatoMithos=Mode.PROGRAM,
            idProgramma=program_id,
        )

    async def set_manual(
        self, device_id: int, temperature: float, minutes: int | None = None
    ) -> None:
        """Set a manual temperature, with no expiry if minutes is missing."""
        expiry: Json = {} if minutes is None else {"vlMinutiManuale": minutes}
        await self._call(
            "SetMode",
            idMithos=device_id,
            cdStatoMithos=Mode.MANUAL,
            vlTManuale=temperature,
            **expiry,
        )

    async def _holiday(
        self, operation: str, device_id: int, first: date, last: date
    ) -> None:
        await self._call(
            operation,
            service="Holidays",
            idMithos=device_id,
            dtVacanzaFrom=first.isoformat(),
            dtVacanzaTo=last.isoformat(),
        )

    async def _login(self) -> int:
        reply = await self._post("User/Login", self._credentials)
        # shortcut: any code other than 0 counts as "credentials refused",
        # tell them apart once the User/Login codes are known.
        if reply.get("StatusCode") != STATUS_OK or not reply.get("tokenGUID"):
            raise VemerAuthError(f"Login refused: code {reply.get('StatusCode')}")
        self._auth = {"idUtente": reply["idUtente"], "tokenGUID": reply["tokenGUID"]}
        return int(reply["idUtente"])

    async def _call(
        self,
        operation: str,
        *,
        service: str = "Mithos",
        relogin: bool = True,
        **params: Any,
    ) -> Json:
        path = f"{service}/{operation}"
        async with self._lock:
            if not self._auth:
                await self._login()
            reply = await self._post(path, params | self._auth)
            if reply.get("StatusCode") == STATUS_INVALID_SESSION:
                if not relogin:
                    raise VemerSessionLostError("Session closed by another login")
                await self._login()
                reply = await self._post(path, params | self._auth)
        if reply.get("StatusCode") != STATUS_OK:
            raise VemerError(f"{operation} refused: code {reply.get('StatusCode')}")
        return reply

    async def _post(self, path: str, payload: Json) -> Json:
        try:
            async with self._session.post(
                f"{BASE_URL}/{path}",
                json=payload,
                timeout=ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                response.raise_for_status()
                reply = await response.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            raise VemerConnectionError(f"{path} unreachable: {err}") from err
        if not isinstance(reply, dict):
            raise VemerConnectionError(f"{path}: unexpected reply")
        return reply
