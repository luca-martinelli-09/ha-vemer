import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .test_climate import refresh, setup

LAST = {"dtLastCommunicationUTC": "2026-12-24 23:16:34"}

pytestmark = pytest.mark.freeze_time("2026-12-25 00:02:27+00:00")


def sensor(hass, key):
    entity_id = er.async_get(hass).async_get_entity_id("sensor", "vemer", f"1_{key}")
    return hass.states.get(entity_id)


async def test_diagnostic_data(hass, vemer, entry):
    vemer.statuses[1] |= LAST
    await setup(hass, entry)
    last = sensor(hass, "last_communication")
    assert last.state == "2026-12-24T23:16:34+00:00"
    wifi = sensor(hass, "wifi_signal")
    assert (wifi.state, wifi.attributes["unit_of_measurement"]) == ("-64", "dBm")
    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]
    assert device.sw_version == "1.0"


async def test_hourly_sync_is_not_offline(hass, vemer, entry):
    """Vemer segnala il ritardo già dopo 30 minuti."""
    vemer.statuses[1] |= {**LAST, "flRitardoComunicazione": True}
    await setup(hass, entry)
    assert hass.states.get("climate.casa_1").state == "auto"
    assert sensor(hass, "wifi_signal").state == "-64"


async def test_silent_thermostat_still_shows_last_communication(
    hass, vemer, entry, freezer
):
    freezer.move_to("2026-12-25 02:17:00+00:00")
    vemer.statuses[1] |= LAST
    await setup(hass, entry)
    assert hass.states.get("climate.casa_1").state == "unavailable"
    assert sensor(hass, "last_communication").state == "2026-12-24T23:16:34+00:00"
    assert sensor(hass, "wifi_signal").state == "unavailable"


async def test_wifi_read_only_after_a_new_communication(hass, vemer, entry):
    vemer.statuses[1] |= LAST
    await setup(hass, entry)
    await refresh(hass, entry)
    assert len(vemer.sent("GetMithosSettings")) == 1
    assert sensor(hass, "wifi_signal").state == "-64"
    vemer.statuses[1]["dtLastCommunicationUTC"] = "2026-12-24 23:31:34"
    await refresh(hass, entry)
    assert len(vemer.sent("GetMithosSettings")) == 2


async def test_unreadable_diagnostics_do_not_hide_the_thermostat(hass, vemer, entry):
    vemer.errors["GetMithosSettings", 1] = 5
    vemer.statuses[1]["dtLastCommunicationUTC"] = ""
    await setup(hass, entry)
    assert hass.states.get("climate.casa_1").state == "auto"
    assert sensor(hass, "wifi_signal").state == "unknown"
    assert sensor(hass, "last_communication").state == "unknown"
