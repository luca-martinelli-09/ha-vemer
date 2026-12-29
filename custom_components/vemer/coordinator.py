"""Periodic reading of the thermostats."""

import logging
from datetime import date, datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    Json,
    VemerAuthError,
    VemerClient,
    VemerConnectionError,
    VemerError,
    VemerSessionLostError,
)
from .const import APP_PAUSE, DOMAIN, SCAN_INTERVAL, WIFI_FIELD

_LOGGER = logging.getLogger(__name__)

type VemerConfigEntry = ConfigEntry[VemerCoordinator]


class VemerCoordinator(DataUpdateCoordinator[dict[int, Json]]):
    """Status of every thermostat of the account, by id."""

    config_entry: VemerConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: VemerConfigEntry, client: VemerClient
    ) -> None:
        """Bind the client to the periodic update."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = client
        self.devices: dict[int, str] = {}
        self.programs: list[Json] = []
        self.settings: dict[int, Json] = {}
        self.holidays: dict[int, list[date]] = {}
        self._paused_until: datetime | None = None

    def resume(self) -> None:
        """End the pause: a command reopened the session."""
        self._paused_until = None

    async def reload(self) -> None:
        """Reload everything now, even while paused: signs the app out if needed."""
        # An expired pause triggers a new login and reloads programs and holidays.
        self._paused_until = dt_util.utcnow()
        await self.async_refresh()
        if not self.last_update_success:
            raise HomeAssistantError(str(self.last_exception))

    async def _async_setup(self) -> None:
        try:
            self.devices = await self.client.get_devices()
        except VemerAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except VemerError as err:
            raise UpdateFailed(str(err)) from err

    async def _async_update_data(self) -> dict[int, Json]:
        """Read the thermostats, leaving the session to the app while it is in use."""
        now = dt_util.utcnow()
        if self._paused_until and now < self._paused_until:
            return self.data
        try:
            # Every login signs the app out: only log in at startup or after a pause.
            relogin = self.data is None or self._paused_until is not None
            statuses = await self._read_all(relogin=relogin)
            if relogin:
                # The app can change them: reload them each time it has been used.
                await self.read_programs()
                await self.read_holidays()
        except VemerSessionLostError:
            _LOGGER.info("Vemer app in use: updates paused for %s", APP_PAUSE)
            self._paused_until = now + APP_PAUSE
            return self.data
        self._paused_until = None
        return statuses

    async def read_programs(self) -> None:
        """Reload programs and temperatures; on failure the thermostat stays usable."""
        try:
            self.programs = await self.client.get_programs()
            self.programs = [
                await self.client.get_program(program["id"])
                for program in self.programs
            ]
            self.settings = {
                device_id: await self.client.get_settings(device_id)
                for device_id in self.devices
            }
        except VemerError as err:
            _LOGGER.warning("Cannot read the programs: %s", err)

    async def read_holidays(self) -> None:
        """Reload the holidays; on failure the thermostat stays usable."""
        try:
            self.holidays = {
                device_id: await self.client.get_holidays(device_id)
                for device_id in self.devices
            }
        except VemerError as err:
            _LOGGER.warning("Cannot read the holidays: %s", err)

    async def _read_wifi_signal(self, device_id: int, status: Json) -> int | None:
        """Read the signal, which only changes when the thermostat communicates."""
        previous = (self.data or {}).get(device_id, {})
        field = "dtLastCommunicationUTC"
        if previous and previous.get(field) == status.get(field):
            signal: int | None = previous.get(WIFI_FIELD)
            return signal
        try:
            return await self.client.get_wifi_signal(device_id)
        except VemerSessionLostError:
            raise
        except VemerError as err:
            _LOGGER.debug("Cannot read the Wi-Fi signal of %s: %s", device_id, err)
            return None

    async def _read_all(self, *, relogin: bool) -> dict[int, Json]:
        statuses: dict[int, Json] = {}
        for device_id in self.devices:
            try:
                status = await self.client.get_status(device_id, relogin=relogin)
                statuses[device_id] = status | {
                    WIFI_FIELD: await self._read_wifi_signal(device_id, status)
                }
            except VemerSessionLostError:
                raise
            except VemerAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except VemerConnectionError as err:
                raise UpdateFailed(str(err)) from err
            except VemerError as err:
                _LOGGER.warning("Cannot read thermostat %s: %s", device_id, err)
        return statuses
