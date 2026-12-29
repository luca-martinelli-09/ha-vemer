"""Base for the entities of a thermostat."""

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
    """An entity that belongs to a thermostat."""

    _attr_has_entity_name = True
    # False for what stays useful while the thermostat is offline.
    _needs_thermostat = True

    def __init__(
        self, coordinator: VemerCoordinator, device_id: int, name: str
    ) -> None:
        """Bind the entity to its device."""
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
        """Return False if the cloud is down or cannot hear the thermostat."""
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
        # After a change on the panel the thermostat ignores the cloud until unlocked.
        # Read the status again: the cached one can be 15 minutes old.
        client = self.coordinator.client
        status = await client.get_status(self._device_id)
        self.coordinator.resume()
        if status.get("flFunzionamentoLocaleUser"):
            await client.unlock(self._device_id)
        await command(self._device_id, *args)
        # async_request_refresh waits 10 seconds between two close commands.
        await self.coordinator.async_refresh()
