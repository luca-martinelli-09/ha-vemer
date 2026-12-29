"""Holidays of the Vemer thermostats."""

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.components.calendar.const import (
    EVENT_END,
    EVENT_RRULE,
    EVENT_START,
    CalendarEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import VemerConfigEntry, VemerCoordinator
from .entity import VemerEntity

# The client already sends one command at a time.
PARALLEL_UPDATES = 0

ONE_DAY = timedelta(days=1)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VemerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the calendar of each thermostat."""
    coordinator = entry.runtime_data
    async_add_entities(
        VemerHolidays(coordinator, device_id, name)
        for device_id, name in coordinator.devices.items()
    )


def _periods(days: list[date]) -> list[tuple[date, date]]:
    """Merge consecutive days: Vemer returns them one by one."""
    periods: list[tuple[date, date]] = []
    for day in sorted(set(days)):
        if periods and day - periods[-1][1] == ONE_DAY:
            periods[-1] = (periods[-1][0], day)
        else:
            periods.append((day, day))
    return periods


class VemerHolidays(VemerEntity, CalendarEntity):
    """Holiday periods, in whole days."""

    _attr_translation_key = "holidays"
    _attr_supported_features = (
        CalendarEntityFeature.CREATE_EVENT | CalendarEntityFeature.DELETE_EVENT
    )
    # Vemer stores them even while the thermostat is offline.
    _needs_thermostat = False

    def __init__(
        self, coordinator: VemerCoordinator, device_id: int, name: str
    ) -> None:
        """Bind the calendar to its thermostat."""
        super().__init__(coordinator, device_id, name)
        self._attr_unique_id = f"{device_id}_holidays"

    @property
    def _days(self) -> list[date]:
        return self.coordinator.holidays.get(self._device_id, [])

    @property
    def _events(self) -> list[CalendarEvent]:
        return [
            CalendarEvent(
                start=first,
                end=last + ONE_DAY,
                summary="Holiday",
                uid=f"{first}/{last}",
            )
            for first, last in _periods(self._days)
        ]

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current holiday, or the next one."""
        today = dt_util.now().date()
        return next((event for event in self._events if event.end > today), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the holidays in the given period, from the latest data read."""
        return [
            event
            for event in self._events
            if event.start_datetime_local < end_date
            and event.end_datetime_local > start_date
        ]

    async def async_create_event(self, **kwargs: Any) -> None:
        """Add a holiday and check that Vemer stored it."""
        first, end = kwargs[EVENT_START], kwargs[EVENT_END]
        if isinstance(first, datetime) or kwargs.get(EVENT_RRULE):
            raise ServiceValidationError(
                "Holidays are whole days and cannot repeat: "
                "turn on All day and remove the recurrence"
            )
        last = end - ONE_DAY
        await self.coordinator.client.save_holiday(self._device_id, first, last)
        await self._reload()
        wanted = {first + ONE_DAY * n for n in range((end - first).days)}
        if not wanted <= set(self._days):
            raise HomeAssistantError(
                "The dates stored by Vemer do not match: check the calendar"
            )

    async def async_delete_event(
        self,
        uid: str,
        recurrence_id: str | None = None,
        recurrence_range: str | None = None,
    ) -> None:
        """Delete a holiday."""
        period = next(
            (days for days in _periods(self._days) if f"{days[0]}/{days[1]}" == uid),
            None,
        )
        if period is None:
            raise HomeAssistantError("Holiday not found: reload the calendar")
        await self.coordinator.client.delete_holiday(self._device_id, *period)
        await self._reload()
        if any(period[0] <= day <= period[1] for day in self._days):
            raise HomeAssistantError("Vemer did not delete the whole holiday")

    async def _reload(self) -> None:
        self.coordinator.resume()
        await self.coordinator.read_holidays()
        self.coordinator.async_update_listeners()
