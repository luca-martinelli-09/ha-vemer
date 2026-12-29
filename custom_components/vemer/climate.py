"""Climate entity of the Vemer thermostats."""

from datetime import timedelta
from typing import Any

from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import (
    ATTR_HVAC_MODE,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import READ_ONLY_SETTINGS, Json
from .const import MAX_TEMP, MIN_TEMP, Mode
from .coordinator import VemerConfigEntry, VemerCoordinator
from .entity import VemerEntity
from .programs import LEVELS, Week, program_with_week, week_from_program

# The client already sends one command at a time.
PARALLEL_UPDATES = 0

# Vemer updates these on its own: they can change after a save.
VOLATILE_SETTINGS = {"flToFlush", "vlCounterTemporizzazioni"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VemerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create one entity per thermostat."""
    coordinator = entry.runtime_data
    async_add_entities(
        VemerClimate(coordinator, device_id, name)
        for device_id, name in coordinator.devices.items()
    )


class VemerClimate(VemerEntity, ClimateEntity):
    """A programmable thermostat."""

    _attr_name = None
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 0.5
    _attr_min_temp = MIN_TEMP
    _attr_max_temp = MAX_TEMP

    def __init__(
        self, coordinator: VemerCoordinator, device_id: int, name: str
    ) -> None:
        """Bind the entity to its thermostat."""
        super().__init__(coordinator, device_id, name)
        self._attr_unique_id = str(device_id)

    @property
    def _manual_mode(self) -> HVACMode:
        return HVACMode.COOL if self._status.get("flSummerUser") else HVACMode.HEAT

    @property
    def supported_features(self) -> ClimateEntityFeature:
        """Return the features; programs only appear if the account has any."""
        features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        )
        if self._programs:
            features |= ClimateEntityFeature.PRESET_MODE
        return features

    @property
    def _programs(self) -> dict[str, int]:
        """Programs of the current season: name -> id."""
        summer = bool(self._status.get("flSummerUser"))
        programs = [
            (program.get("deDescrizione") or "Program", program["id"])
            for program in self.coordinator.programs
            if bool(program.get("flSummer")) == summer
        ]
        names = [name for name, _ in programs]
        return {
            name if names.count(name) == 1 else f"{name} ({program_id})": program_id
            for name, program_id in programs
        }

    @property
    def preset_modes(self) -> list[str]:
        """Return the names of the available programs."""
        return list(self._programs)

    @property
    def preset_mode(self) -> str | None:
        """Return the running program, if the thermostat is following one."""
        if self.hvac_mode != HVACMode.AUTO:
            return None
        active = self._status.get("idProgramma")
        return next(
            (name for name, id_ in self._programs.items() if id_ == active), None
        )

    @property
    def hvac_modes(self) -> list[HVACMode]:
        """Return the modes; manual follows the season set on the thermostat."""
        return [HVACMode.OFF, HVACMode.AUTO, self._manual_mode]

    @property
    def hvac_mode(self) -> HVACMode | None:
        """Return the current mode; None if the code is unknown."""
        match self._status.get("cdStatoUser"):
            case Mode.PROGRAM:
                return HVACMode.AUTO
            case Mode.MANUAL:
                return self._manual_mode
            case Mode.OFF:
                return HVACMode.OFF
            case _:
                return None

    @property
    def hvac_action(self) -> HVACAction:
        """Return what the heating or cooling system is doing."""
        if self._status.get("flCaldaiaON"):
            return HVACAction.HEATING
        if self._status.get("flRefrigeratoreON"):
            return HVACAction.COOLING
        return HVACAction.OFF if self.hvac_mode == HVACMode.OFF else HVACAction.IDLE

    @property
    def current_temperature(self) -> float | None:
        """Return the room temperature."""
        return self._status.get("vlTInterna")

    @property
    def target_temperature(self) -> float | None:
        """Return the requested temperature, or the one the program is applying."""
        status = self._status
        running_program = (
            status.get("cdStatoUser") == status.get("cdStatoMithos") == Mode.PROGRAM
        )
        setpoint: float | None = status.get(
            "vlTSetPointMithos" if running_program else "vlTSetPointUser"
        )
        return setpoint

    @property
    def _manual_temperature(self) -> float | None:
        temperature: float | None = self._status.get("vlTManualeUser")
        return temperature

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Change the mode."""
        client = self.coordinator.client
        if hvac_mode == HVACMode.OFF:
            await self._send(client.turn_off)
        elif hvac_mode == HVACMode.AUTO:
            await self._send(client.set_program, self._last_program())
        else:
            if self._manual_temperature is None:
                raise HomeAssistantError("Manual temperature not available")
            await self._send(client.set_manual, self._manual_temperature)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Switch to manual at the requested temperature."""
        hvac_mode = kwargs.get(ATTR_HVAC_MODE)
        if hvac_mode in (HVACMode.OFF, HVACMode.AUTO):
            # Off and program modes do not accept a temperature.
            await self.async_set_hvac_mode(hvac_mode)
            return
        await self._send(self.coordinator.client.set_manual, kwargs[ATTR_TEMPERATURE])

    async def async_set_manual(self, temperature: float, duration: timedelta) -> None:
        """Switch to manual for a limited time."""
        await self._send(
            self.coordinator.client.set_manual,
            temperature,
            int(duration.total_seconds() // 60),
        )

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Start the chosen program."""
        await self._send(
            self.coordinator.client.set_program, self._programs[preset_mode]
        )

    async def async_reload(self) -> None:
        """Reload everything from Vemer now."""
        await self.coordinator.reload()

    async def async_get_programs(self) -> Json:
        """Return the programs of the season, from the latest data read."""
        settings = self.coordinator.settings.get(self._device_id, {})
        programs = {program["id"]: program for program in self.coordinator.programs}
        return {
            "active_program_id": self._status.get("idProgramma"),
            "temperatures": {
                level: settings.get(self._temperature_field(level)) for level in LEVELS
            },
            "programs": [
                {
                    "id": program_id,
                    "name": name,
                    "editable": not programs[program_id].get("flProgrammaDefault"),
                    "week": week,
                }
                for name, program_id in self._programs.items()
                if (week := week_from_program(programs[program_id]))
            ],
        }

    async def async_save_program(
        self, program_id: int, week: Week, expected_week: Week | None = None
    ) -> None:
        """Save the schedule of a program and apply it again if it is running."""
        client = self.coordinator.client
        if program_id not in self._programs.values():
            raise ServiceValidationError("Program not found for this season")
        program = await client.get_program(program_id)
        self.coordinator.resume()
        if program.get("flProgrammaDefault"):
            raise ServiceValidationError("Default programs are read-only")
        if expected_week is not None and week_from_program(program) != expected_week:
            await self.coordinator.read_programs()
            raise ServiceValidationError(
                "The program has changed in the meantime: reload it before saving"
            )
        await client.save_program(program_with_week(program, week))
        await self.coordinator.read_programs()
        if self.hvac_mode == HVACMode.AUTO and (
            self._status.get("idProgramma") == program_id
        ):
            await self._send(client.set_program, program_id)

    async def async_create_program(self, name: str, week: Week) -> Json:
        """Create a program for the current season, without starting it."""
        if name in self._programs:
            raise ServiceValidationError(f"A program named {name} already exists")
        program = {
            "id": 0,
            "deDescrizione": name,
            "flSummer": bool(self._status.get("flSummerUser")),
            "flProgrammaDefault": False,
        }
        program_id = await self.coordinator.client.create_program(
            program_with_week(program, week)
        )
        self.coordinator.resume()
        await self.coordinator.read_programs()
        self.coordinator.async_update_listeners()
        return {"program_id": program_id}

    async def async_delete_program(self, program_id: int) -> None:
        """Delete a program of the season that no thermostat is using."""
        client = self.coordinator.client
        if program_id not in self._programs.values():
            raise ServiceValidationError("Program not found for this season")
        program = await client.get_program(program_id)
        if program.get("flProgrammaDefault"):
            raise ServiceValidationError("Default programs cannot be deleted")
        self.coordinator.resume()
        for device_id in self.coordinator.devices:
            status = await client.get_status(device_id)
            # The last program of the season starts again when going back to auto.
            if program_id in (
                status.get("idProgramma"),
                status.get("idUltimoProgrammaWinter"),
                status.get("idUltimoProgrammaSummer"),
            ):
                raise ServiceValidationError(
                    "The program is in use: start another one first"
                )
        await client.delete_program(program_id)
        await self.coordinator.read_programs()
        self.coordinator.async_update_listeners()

    async def async_set_temperatures(
        self, expected_temperatures: Json | None = None, **temperatures: float
    ) -> None:
        """Change T1-T3 of the season, which apply to all its programs.

        Vemer only saves all the settings together: read them again right before, and
        check afterwards that the others are unchanged.
        """
        if not temperatures:
            raise ServiceValidationError("Provide at least one temperature")
        client = self.coordinator.client
        before = await client.get_settings(self._device_id)
        self.coordinator.resume()
        self._store_settings(before)
        current = {
            level: before.get(self._temperature_field(level)) for level in LEVELS
        }
        if None in current.values():
            raise HomeAssistantError("Vemer did not return the current temperatures")
        if expected_temperatures is not None and current != expected_temperatures:
            raise ServiceValidationError(
                "The temperatures have changed in the meantime: reload the card"
            )
        wanted = before | {
            self._temperature_field(level.upper()): value
            for level, value in temperatures.items()
        }
        await client.save_settings(wanted)
        after = await client.get_settings(self._device_id)
        self._store_settings(after)
        altered = [
            field
            for field, value in wanted.items()
            if field not in READ_ONLY_SETTINGS | VOLATILE_SETTINGS
            and after.get(field) != value
        ]
        if altered:
            raise HomeAssistantError(
                "These settings do not match after saving, "
                f"check them in the Vemer app: {', '.join(altered)}"
            )
        await self.coordinator.async_refresh()

    def _temperature_field(self, level: str) -> str:
        season = "Summer" if self._status.get("flSummerUser") else "Winter"
        return f"vlT{season}{level}"

    def _store_settings(self, settings: Json) -> None:
        self.coordinator.settings = {
            **self.coordinator.settings,
            self._device_id: settings,
        }

    async def async_turn_on(self) -> None:
        """Turn on, following the program."""
        await self.async_set_hvac_mode(HVACMode.AUTO)

    async def async_turn_off(self) -> None:
        """Turn off."""
        await self.async_set_hvac_mode(HVACMode.OFF)

    def _last_program(self) -> int:
        season = "Summer" if self._status.get("flSummerUser") else "Winter"
        program = self._status.get(f"idUltimoProgramma{season}")
        if not program:
            raise HomeAssistantError(
                "No program for this season: choose one in the Vemer app first"
            )
        return int(program)
