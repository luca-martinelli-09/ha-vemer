"""Season of the Vemer thermostats."""

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VemerConfigEntry, VemerCoordinator
from .entity import VemerEntity

# The client already sends one command at a time.
PARALLEL_UPDATES = 0

SUMMER = "summer"
WINTER = "winter"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VemerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the season selector of each thermostat."""
    coordinator = entry.runtime_data
    async_add_entities(
        VemerSeason(coordinator, device_id, name)
        for device_id, name in coordinator.devices.items()
    )


class VemerSeason(VemerEntity, SelectEntity):
    """Season selector: summer uses cooling, winter uses heating."""

    _attr_translation_key = "season"
    _attr_options = [WINTER, SUMMER]  # noqa: RUF012

    def __init__(
        self, coordinator: VemerCoordinator, device_id: int, name: str
    ) -> None:
        """Bind the entity to its thermostat."""
        super().__init__(coordinator, device_id, name)
        self._attr_unique_id = f"{device_id}_season"

    @property
    def current_option(self) -> str:
        """Return the current season."""
        return SUMMER if self._status.get("flSummerUser") else WINTER

    async def async_select_option(self, option: str) -> None:
        """Change the season."""
        await self._send(self.coordinator.client.set_season, option == SUMMER)
