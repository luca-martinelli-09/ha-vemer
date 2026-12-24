"""Azioni per leggere e modificare i programmi."""

import probatio
from homeassistant.components.climate.const import DOMAIN as CLIMATE_DOMAIN
from homeassistant.core import HomeAssistant, SupportsResponse, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_platform_entity_service

from .const import DOMAIN, MAX_TEMP, MIN_TEMP
from .programs import DAYS, HOURS, LEVELS

DAY_SCHEMA = probatio.All([probatio.In(LEVELS)], probatio.Length(min=HOURS, max=HOURS))
WEEK_SCHEMA = probatio.All([DAY_SCHEMA], probatio.Length(min=DAYS, max=DAYS))

TEMPERATURE_SCHEMA = probatio.All(
    probatio.Coerce(float), probatio.Range(min=MIN_TEMP, max=MAX_TEMP)
)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Registra le azioni."""
    async_register_platform_entity_service(
        hass,
        DOMAIN,
        "get_programs",
        entity_domain=CLIMATE_DOMAIN,
        schema=None,
        func="async_get_programs",
        supports_response=SupportsResponse.ONLY,
    )
    async_register_platform_entity_service(
        hass,
        DOMAIN,
        "save_program",
        entity_domain=CLIMATE_DOMAIN,
        schema={
            probatio.Required("program_id"): cv.positive_int,
            probatio.Required("week"): WEEK_SCHEMA,
            probatio.Optional("expected_week"): WEEK_SCHEMA,
        },
        func="async_save_program",
    )
    async_register_platform_entity_service(
        hass,
        DOMAIN,
        "set_temperatures",
        entity_domain=CLIMATE_DOMAIN,
        schema={
            **{
                probatio.Optional(level.lower()): TEMPERATURE_SCHEMA for level in LEVELS
            },
            probatio.Optional("expected_temperatures"): {
                probatio.In(LEVELS): probatio.Any(None, probatio.Coerce(float))
            },
        },
        func="async_set_temperatures",
    )
