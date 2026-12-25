"""Dati diagnostici dei cronotermostati Vemer."""

from datetime import datetime

from homeassistant.components.sensor import SensorEntity
from homeassistant.components.sensor.const import SensorDeviceClass, SensorStateClass
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import WIFI_FIELD
from .coordinator import VemerConfigEntry, VemerCoordinator
from .entity import VemerEntity

# Sola lettura: aggiorna il coordinator.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VemerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Crea i sensori di ogni termostato."""
    coordinator = entry.runtime_data
    async_add_entities(
        sensor(coordinator, device_id, name)
        for device_id, name in coordinator.devices.items()
        for sensor in (VemerLastCommunication, VemerWifiSignal)
    )


class VemerLastCommunication(VemerEntity, SensorEntity):
    """Quando il termostato ha parlato con il cloud l'ultima volta."""

    _attr_translation_key = "last_communication"
    # Resta visibile quando il termostato tace: è allora che serve.
    _needs_thermostat = False
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: VemerCoordinator, device_id: int, name: str
    ) -> None:
        """Associa il sensore al termostato."""
        super().__init__(coordinator, device_id, name)
        self._attr_unique_id = f"{device_id}_last_communication"

    @property
    def native_value(self) -> datetime | None:
        """Data e ora UTC."""
        return self._last_communication


class VemerWifiSignal(VemerEntity, SensorEntity):
    """Segnale Wi-Fi all'ultima comunicazione."""

    _attr_translation_key = "wifi_signal"
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: VemerCoordinator, device_id: int, name: str
    ) -> None:
        """Associa il sensore al termostato."""
        super().__init__(coordinator, device_id, name)
        self._attr_unique_id = f"{device_id}_wifi_signal"

    @property
    def native_value(self) -> int | None:
        """Intensità in dBm."""
        value: int | None = self._status.get(WIFI_FIELD)
        return value
