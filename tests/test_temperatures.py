import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from probatio import Invalid

from .conftest import SETTINGS
from .test_climate import ENTITY, setup
from .test_programs import get_programs


async def save(hass, **data):
    await hass.services.async_call(
        "vemer",
        "set_temperatures",
        {"entity_id": ENTITY, **data},
        blocking=True,
    )


async def test_changes_only_the_requested_temperature(hass, vemer, entry):
    await setup(hass, entry)
    await save(hass, t2=19)
    sent = vemer.sent("SaveAdvancedSettings")[0]
    unchanged = {
        key: value
        for key, value in SETTINGS.items()
        if key not in ("StatusCode", "flOnline", "vlTWinterT2")
    }
    assert sent == {
        **unchanged,
        "vlTWinterT2": 19,
        "idUtente": 42,
        "tokenGUID": vemer.token,
    }
    assert (await get_programs(hass))["temperatures"] == {
        "T1": 16.0,
        "T2": 19,
        "T3": 20.0,
    }


async def test_uses_the_current_season(hass, vemer, entry):
    vemer.statuses[1]["flSummerUser"] = True
    await setup(hass, entry)
    await save(hass, t3=26)
    sent = vemer.sent("SaveAdvancedSettings")[0]
    assert (sent["vlTSummerT3"], sent["vlTWinterT3"]) == (26, 20.0)
    assert sent["vlTSummerT1"] == 80.0


async def test_sends_settings_changed_in_app_meanwhile(hass, vemer, entry):
    """Le altre impostazioni vanno rilette, non prese dalla memoria."""
    await setup(hass, entry)
    vemer.settings["flAllarmeTMinEnabled"] = False
    await save(hass, t1=15)
    assert vemer.sent("SaveAdvancedSettings")[0]["flAllarmeTMinEnabled"] is False


async def test_refuses_temperatures_changed_in_app(hass, vemer, entry):
    await setup(hass, entry)
    vemer.settings["vlTWinterT1"] = 15.0
    with pytest.raises(ServiceValidationError):
        await save(
            hass, t2=19, expected_temperatures={"T1": 16.0, "T2": 18.5, "T3": 20.0}
        )
    assert not vemer.sent("SaveAdvancedSettings")
    assert (await get_programs(hass))["temperatures"]["T1"] == 15.0


async def test_refuses_incomplete_settings(hass, vemer, entry):
    """Un campo mancante verrebbe azzerato da Vemer."""
    await setup(hass, entry)
    del vemer.settings["vlTWinterT2"]
    with pytest.raises(HomeAssistantError):
        await save(hass, t2=19)
    assert not vemer.sent("SaveAdvancedSettings")


async def test_reports_other_settings_altered_by_the_save(hass, vemer, entry):
    vemer.altered_settings = {"flAllarmeTMinEnabled": False}
    await setup(hass, entry)
    with pytest.raises(HomeAssistantError, match="flAllarmeTMinEnabled"):
        await save(hass, t2=19)


async def test_reports_a_temperature_not_saved(hass, vemer, entry):
    vemer.altered_settings = {"vlTWinterT2": 18.5}
    await setup(hass, entry)
    with pytest.raises(HomeAssistantError, match="vlTWinterT2"):
        await save(hass, t2=19)


async def test_rejected_save_is_reported(hass, vemer, entry):
    vemer.errors["SaveAdvancedSettings"] = 5
    await setup(hass, entry)
    with pytest.raises(HomeAssistantError):
        await save(hass, t2=19)
    assert (await get_programs(hass))["temperatures"]["T2"] == 18.5


@pytest.mark.parametrize("data", [{}, {"t2": 4}, {"t2": 36}, {"t4": 20}])
async def test_refuses_invalid_values(hass, vemer, entry, data):
    await setup(hass, entry)
    with pytest.raises((Invalid, ServiceValidationError)):
        await save(hass, **data)
    assert not vemer.sent("SaveAdvancedSettings")
