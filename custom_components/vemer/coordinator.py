"""Lettura periodica dei termostati."""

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
    """Stato di tutti i termostati dell'account, per id."""

    config_entry: VemerConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: VemerConfigEntry, client: VemerClient
    ) -> None:
        """Collega il client all'aggiornamento periodico."""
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
        """Termina la pausa: un comando ha riaperto la sessione."""
        self._paused_until = None

    async def reload(self) -> None:
        """Rilegge subito tutto, anche in pausa: se serve scollega l'app."""
        # Una pausa già scaduta fa rientrare e rileggere programmi e vacanze.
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
        """Legge i termostati, lasciando la sessione all'app se è in uso."""
        now = dt_util.utcnow()
        if self._paused_until and now < self._paused_until:
            return self.data
        try:
            # Ogni login scollega l'app: rientra solo all'avvio o a pausa finita.
            relogin = self.data is None or self._paused_until is not None
            statuses = await self._read_all(relogin=relogin)
            if relogin:
                # Si modificano dall'app: li rilegge dopo ogni suo uso.
                await self.read_programs()
                await self.read_holidays()
        except VemerSessionLostError:
            _LOGGER.info("App Vemer in uso: letture sospese per %s", APP_PAUSE)
            self._paused_until = now + APP_PAUSE
            return self.data
        self._paused_until = None
        return statuses

    async def read_programs(self) -> None:
        """Rilegge programmi e temperature; se fallisce il termostato resta usabile."""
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
            _LOGGER.warning("Programmi non leggibili: %s", err)

    async def read_holidays(self) -> None:
        """Rilegge le vacanze; se fallisce il termostato resta usabile."""
        try:
            self.holidays = {
                device_id: await self.client.get_holidays(device_id)
                for device_id in self.devices
            }
        except VemerError as err:
            _LOGGER.warning("Vacanze non leggibili: %s", err)

    async def _read_wifi_signal(self, device_id: int, status: Json) -> int | None:
        """Il segnale cambia solo quando il termostato comunica."""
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
            _LOGGER.debug("Segnale Wi-Fi di %s non leggibile: %s", device_id, err)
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
                _LOGGER.warning("Termostato %s non leggibile: %s", device_id, err)
        return statuses
