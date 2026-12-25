"""Client dell'API cloud Vemer."""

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

# Campi che GetAdvancedSettings restituisce ma SaveAdvancedSettings non prevede.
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
    """L'API ha rifiutato la richiesta."""


class VemerAuthError(VemerError):
    """Credenziali rifiutate."""


class VemerSessionLostError(VemerError):
    """Un altro login, di solito l'app, ha chiuso la sessione."""


class VemerConnectionError(VemerError):
    """API non raggiungibile o risposta illeggibile."""


class VemerClient:
    """Sessione autenticata verso l'API Vemer."""

    def __init__(self, session: ClientSession, username: str, password: str) -> None:
        """Prepara il client senza contattare il server."""
        self._session = session
        self._credentials = {"User": username, "Password": password}
        self._auth: Json = {}
        # Un login può invalidare il token precedente: una richiesta alla volta.
        self._lock = asyncio.Lock()

    async def login(self) -> int:
        """Apre la sessione e restituisce l'id dell'utente."""
        async with self._lock:
            return await self._login()

    async def get_devices(self) -> dict[int, str]:
        """Restituisce i termostati dell'account: id -> nome."""
        reply = await self._call("GetMithosListV3")
        return {
            device["Id"]: device.get("deDescrizione") or f"Vemer {device['Id']}"
            for group in reply.get("List") or []
            for device in group.get("List") or []
        }

    async def get_status(self, device_id: int, *, relogin: bool = True) -> Json:
        """Legge lo stato di un termostato."""
        return await self._call("GetStatus", relogin=relogin, idMithos=device_id)

    async def get_wifi_signal(self, device_id: int) -> int | None:
        """Legge il segnale Wi-Fi, in dBm, senza riaprire una sessione persa."""
        reply = await self._call("GetMithosSettings", relogin=False, idMithos=device_id)
        signal: int | None = reply.get(WIFI_FIELD)
        return signal

    async def get_programs(self) -> list[Json]:
        """Restituisce i programmi settimanali dell'account."""
        reply = await self._call("GetUserPrograms", service="Program")
        return reply.get("Programs") or []

    async def get_program(self, program_id: int) -> Json:
        """Legge gli orari di un programma."""
        reply = await self._call(
            "GetUserProgram", service="Program", idProgramma=program_id
        )
        program: Json | None = reply.get("Program")
        if not program:
            raise VemerError(f"Programma {program_id} non trovato")
        return program

    async def save_program(self, program: Json) -> None:
        """Sovrascrive un programma."""
        await self._call("SaveUserProgram", service="Program", Program=program)

    async def create_program(self, program: Json) -> int:
        """Crea un programma e restituisce il suo id."""
        reply = await self._call(
            "CreateUserProgram", service="Program", Program=program
        )
        return int(reply["idProgramma"])

    async def delete_program(self, program_id: int) -> None:
        """Elimina un programma dall'account."""
        await self._call("DeleteUserProgram", service="Program", idProgramma=program_id)

    async def get_settings(self, device_id: int) -> Json:
        """Legge le impostazioni avanzate, comprese le temperature T1-T3."""
        return await self._call("GetAdvancedSettings", idMithos=device_id)

    async def save_settings(self, settings: Json) -> None:
        """Sovrascrive tutte le impostazioni avanzate con quelle lette e modificate."""
        await self._call(
            "SaveAdvancedSettings",
            **{k: v for k, v in settings.items() if k not in READ_ONLY_SETTINGS},
        )

    async def get_holidays(self, device_id: int) -> list[date]:
        """Restituisce i giorni di vacanza, uno per uno."""
        reply = await self._call(
            "ViewYearHolidays", service="Holidays", idMithos=device_id
        )
        try:
            return [date.fromisoformat(day) for day in reply.get("Dates") or []]
        except ValueError as err:
            raise VemerError(f"Data di vacanza non riconosciuta: {err}") from err

    async def save_holiday(self, device_id: int, first: date, last: date) -> None:
        """Aggiunge una vacanza; l'ultimo giorno è compreso."""
        await self._holiday("SaveHolidayFlutter", device_id, first, last)

    async def delete_holiday(self, device_id: int, first: date, last: date) -> None:
        """Cancella i giorni di vacanza indicati, ultimo compreso."""
        await self._holiday("DeleteHolidayFlutter", device_id, first, last)

    async def unlock(self, device_id: int) -> None:
        """Annulla la modifica fatta dal pannello."""
        await self._call("Unlock", idMithos=device_id)

    async def turn_off(self, device_id: int) -> None:
        """Spegne il termostato."""
        await self._call("SetMithosOff", idMithos=device_id)

    async def set_season(self, device_id: int, summer: bool) -> None:
        """Passa a estate (raffrescamento) o inverno (riscaldamento)."""
        await self._call("SetSeason", idMithos=device_id, flSummer=summer)

    async def set_program(self, device_id: int, program_id: int) -> None:
        """Avvia un programma settimanale."""
        await self._call(
            "SetMode",
            idMithos=device_id,
            cdStatoMithos=Mode.PROGRAM,
            idProgramma=program_id,
        )

    async def set_manual(
        self, device_id: int, temperature: float, minutes: int | None = None
    ) -> None:
        """Imposta una temperatura manuale, senza scadenza se mancano i minuti."""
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
        # shortcut: ogni codice diverso da 0 vale "credenziali rifiutate",
        # da distinguere quando si conoscono i codici di User/Login.
        if reply.get("StatusCode") != STATUS_OK or not reply.get("tokenGUID"):
            raise VemerAuthError(f"Login rifiutato: codice {reply.get('StatusCode')}")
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
                    raise VemerSessionLostError("Sessione chiusa da un altro login")
                await self._login()
                reply = await self._post(path, params | self._auth)
        if reply.get("StatusCode") != STATUS_OK:
            raise VemerError(f"{operation} rifiutato: codice {reply.get('StatusCode')}")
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
            raise VemerConnectionError(f"{path} non raggiungibile: {err}") from err
        if not isinstance(reply, dict):
            raise VemerConnectionError(f"{path}: risposta inattesa")
        return reply
