"""Base delle entità di un termostato."""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import Json
from .const import DOMAIN, OFFLINE_AFTER
from .coordinator import VemerCoordinator


class VemerEntity(CoordinatorEntity[VemerCoordinator]):
    """Un'entità legata a un termostato."""

    _attr_has_entity_name = True
    # Falso per ciò che resta utile mentre il termostato è scollegato.
    _needs_thermostat = True

    def __init__(
        self, coordinator: VemerCoordinator, device_id: int, name: str
    ) -> None:
        """Associa l'entità al dispositivo."""
        super().__init__(coordinator)
        self._device_id = device_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(device_id))},
            manufacturer="Vemer",
            name=name,
            sw_version=self._status.get("defrmwVersion"),
        )

    @property
    def _status(self) -> Json:
        return self.coordinator.data.get(self._device_id, {})

    @property
    def available(self) -> bool:
        """Falso se il cloud non risponde o non sente il termostato."""
        return (
            super().available
            and bool(self._status)
            and not (self._needs_thermostat and self._offline)
        )

    @property
    def _last_communication(self) -> datetime | None:
        value = dt_util.parse_datetime(self._status.get("dtLastCommunicationUTC") or "")
        return value and value.replace(tzinfo=UTC)

    @property
    def _offline(self) -> bool:
        last = self._last_communication
        if last is None:
            return bool(self._status.get("flRitardoComunicazione"))
        return dt_util.utcnow() - last > OFFLINE_AFTER

    async def _send(self, command: Callable[..., Awaitable[None]], *args: Any) -> None:
        # Dopo una modifica dal pannello il termostato ignora il cloud finché bloccato.
        # Rilegge lo stato: quello in memoria può essere vecchio di 15 minuti.
        client = self.coordinator.client
        status = await client.get_status(self._device_id)
        self.coordinator.resume()
        if status.get("flFunzionamentoLocaleUser"):
            await client.unlock(self._device_id)
        await command(self._device_id, *args)
        # async_request_refresh attende 10 secondi tra due comandi ravvicinati.
        await self.coordinator.async_refresh()
