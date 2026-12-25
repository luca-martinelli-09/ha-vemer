import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .test_climate import setup

pytestmark = pytest.mark.freeze_time("2026-12-25 12:00:00+00:00")


def calendar(hass):
    return er.async_get(hass).async_get_entity_id("calendar", "vemer", "1_holidays")


async def events(hass):
    entity_id = calendar(hass)
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": entity_id,
            "start_date_time": "2026-12-01 00:00:00",
            "end_date_time": "2027-12-01 00:00:00",
        },
        blocking=True,
        return_response=True,
    )
    return [(e["start"], e["end"]) for e in response[entity_id]["events"]]


async def create(hass, **data):
    await hass.services.async_call(
        "calendar",
        "create_event",
        {"entity_id": calendar(hass), "summary": "Mare", **data},
        blocking=True,
    )


async def delete(hass, hass_ws_client, uid):
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "calendar/event/delete", "entity_id": calendar(hass), "uid": uid}
    )
    return await client.receive_json()


async def test_consecutive_days_are_one_event(hass, vemer, entry):
    vemer.holidays += ["2027-02-28", "2027-03-01"]
    await setup(hass, entry)
    assert await events(hass) == [
        ("2027-01-13", "2027-01-16"),
        ("2027-02-28", "2027-03-02"),
    ]
    state = hass.states.get(calendar(hass))
    assert state.state == "off"
    assert state.attributes["start_time"] == "2027-01-13 00:00:00"


async def test_calendar_is_on_during_the_holiday(hass, vemer, entry):
    vemer.holidays = ["2026-12-20", "2026-12-24", "2026-12-25"]
    await setup(hass, entry)
    assert hass.states.get(calendar(hass)).state == "on"


async def test_create_with_thermostat_offline(hass, vemer, entry):
    """Vemer registra le vacanze anche se il termostato è scollegato."""
    vemer.statuses[1]["flRitardoComunicazione"] = True
    await setup(hass, entry)
    await create(hass, start_date="2027-02-01", end_date="2027-02-03")
    sent = vemer.sent("SaveHolidayFlutter")[0]
    assert sent["idMithos"] == 1
    # Per Home Assistant la fine è esclusa, per Vemer è compresa.
    assert (sent["dtVacanzaFrom"], sent["dtVacanzaTo"]) == ("2027-02-01", "2027-02-02")
    assert ("2027-02-01", "2027-02-03") in await events(hass)


async def test_create_refuses_hours(hass, vemer, entry):
    await setup(hass, entry)
    with pytest.raises(HomeAssistantError, match="giorni interi"):
        await create(
            hass,
            start_date_time="2027-02-01 10:00:00",
            end_date_time="2027-02-01 12:00:00",
        )
    assert not vemer.sent("SaveHolidayFlutter")


async def test_create_reports_missing_dates(hass, vemer, entry, monkeypatch):
    await setup(hass, entry)
    reply = vemer.reply
    monkeypatch.setattr(
        vemer,
        "reply",
        lambda name, data: (
            {"StatusCode": 0} if name == "SaveHolidayFlutter" else reply(name, data)
        ),
    )
    with pytest.raises(HomeAssistantError, match="non corrispondono"):
        await create(hass, start_date="2027-02-01", end_date="2027-02-03")


async def test_delete(hass, vemer, entry, hass_ws_client):
    vemer.holidays += ["2027-02-01"]
    await setup(hass, entry)
    reply = await delete(hass, hass_ws_client, "2027-01-13/2027-01-15")
    assert reply["success"]
    sent = vemer.sent("DeleteHolidayFlutter")[0]
    assert (sent["dtVacanzaFrom"], sent["dtVacanzaTo"]) == ("2027-01-13", "2027-01-15")
    assert await events(hass) == [("2027-02-01", "2027-02-02")]


async def test_delete_refuses_unknown_event(hass, vemer, entry, hass_ws_client):
    await setup(hass, entry)
    reply = await delete(hass, hass_ws_client, "2027-01-13/2027-01-20")
    assert not reply["success"]
    assert not vemer.sent("DeleteHolidayFlutter")


async def test_unreadable_holidays_do_not_hide_the_thermostat(hass, vemer, entry):
    vemer.errors["ViewYearHolidays", 1] = 5
    await setup(hass, entry)
    assert hass.states.get("climate.casa_1").state == "auto"
    assert await events(hass) == []
