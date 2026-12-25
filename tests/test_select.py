from homeassistant.helpers import entity_registry as er

from .test_climate import ENTITY, setup


def season(hass):
    entity_id = er.async_get(hass).async_get_entity_id("select", "vemer", "1_season")
    return entity_id, hass.states.get(entity_id)


async def select(hass, option):
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": season(hass)[0], "option": option},
        blocking=True,
    )


async def test_change_season(hass, vemer, entry):
    await setup(hass, entry)
    assert season(hass)[1].state == "winter"
    await select(hass, "summer")
    sent = vemer.sent("SetSeason")[0]
    assert (sent["idMithos"], sent["flSummer"]) == (1, True)
    assert season(hass)[1].state == "summer"
    climate = hass.states.get(ENTITY).attributes
    assert climate["preset_modes"] == ["Estate"]
    assert "cool" in climate["hvac_modes"]
    await select(hass, "winter")
    assert season(hass)[1].state == "winter"


async def test_season_change_unlocks_the_panel(hass, vemer, entry):
    vemer.statuses[1]["flFunzionamentoLocaleUser"] = True
    await setup(hass, entry)
    await select(hass, "summer")
    assert vemer.sent("Unlock")


async def test_season_unavailable_with_thermostat(hass, vemer, entry):
    vemer.statuses[1]["flRitardoComunicazione"] = True
    await setup(hass, entry)
    assert season(hass)[1].state == "unavailable"
