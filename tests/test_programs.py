from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from probatio import Invalid

from .conftest import program
from .test_climate import ENTITY, setup

OLD = [["T1"] * 24 for _ in range(7)]
NEW = [["T1"] * 6 + ["T3"] * 18, *OLD[1:]]


async def get_programs(hass):
    response = await hass.services.async_call(
        "vemer",
        "get_programs",
        {"entity_id": ENTITY},
        blocking=True,
        return_response=True,
    )
    return response[ENTITY]


async def save(hass, **data):
    await hass.services.async_call(
        "vemer",
        "save_program",
        {"entity_id": ENTITY, "program_id": 5, "week": NEW, **data},
        blocking=True,
    )


async def test_get_programs_uses_cached_data(hass, vemer, entry):
    """Aprire la scheda non deve scollegare l'app."""
    await setup(hass, entry)
    calls = len(vemer.calls)
    result = await get_programs(hass)
    assert len(vemer.calls) == calls
    assert result["active_program_id"] == 5
    assert result["temperatures"] == {"T1": 16.0, "T2": 18.5, "T3": 20.0}
    assert result["programs"] == [
        {"id": 5, "name": "Lavoro", "editable": True, "week": OLD},
        {"id": 7, "name": "Vacanza", "editable": False, "week": OLD},
    ]


async def test_save_active_program_and_apply(hass, vemer, entry):
    await setup(hass, entry)
    await save(hass, expected_week=OLD)
    sent = vemer.sent("SaveUserProgram")[0]["Program"]
    assert sent["deDescrizione"] == "Lavoro"
    assert len(sent["Details"]) == 168
    assert sent["Details"][6] == {
        "cdGiorno": 1,
        "vlOra": 6,
        "vlOffset": 0,
        "cdTSetPoint": "T3",
    }
    assert vemer.sent("SetMode")[0]["idProgramma"] == 5
    assert (await get_programs(hass))["programs"][0]["week"] == NEW


async def test_saving_does_not_start_an_idle_program(hass, vemer, entry):
    vemer.statuses[1]["cdStatoUser"] = 3
    await setup(hass, entry)
    await save(hass)
    assert vemer.sent("SaveUserProgram")
    assert not vemer.sent("SetMode")


async def test_save_refuses_program_changed_in_app(hass, vemer, entry):
    await setup(hass, entry)
    vemer.programs[0]["Details"][0]["cdTSetPoint"] = "T2"
    with pytest.raises(ServiceValidationError):
        await save(hass, expected_week=OLD)
    assert not vemer.sent("SaveUserProgram")
    assert (await get_programs(hass))["programs"][0]["week"][0][0] == "T2"


@pytest.mark.parametrize("program_id", [7, 8, 99])
async def test_save_refuses_other_programs(hass, vemer, entry, program_id):
    """Predefinito, di un'altra stagione, inesistente."""
    await setup(hass, entry)
    with pytest.raises(ServiceValidationError):
        await save(hass, program_id=program_id)
    assert not vemer.sent("SaveUserProgram")


@pytest.mark.parametrize("week", [OLD[:6], [["T1"] * 23] * 7, [["T9"] * 24] * 7])
async def test_save_refuses_invalid_week(hass, vemer, entry, week):
    await setup(hass, entry)
    with pytest.raises(Invalid):
        await save(hass, week=week)
    assert not vemer.sent("SaveUserProgram")


@pytest.mark.parametrize(
    "change", [{"vlOffset": 30}, {"cdTSetPoint": "T0"}, {"vlOra": 1}]
)
async def test_program_the_grid_cannot_show(hass, vemer, entry, change):
    vemer.programs[0]["Details"][0].update(change)
    await setup(hass, entry)
    assert [p["id"] for p in (await get_programs(hass))["programs"]] == [7]
    assert "Lavoro" in hass.states.get(ENTITY).attributes["preset_modes"]


async def test_unreadable_schedule_keeps_menu(hass, vemer, entry):
    vemer.errors["GetUserProgram"] = 5
    await setup(hass, entry)
    assert (await get_programs(hass))["programs"] == []
    assert hass.states.get(ENTITY).attributes["preset_modes"] == ["Lavoro", "Vacanza"]
    with pytest.raises(HomeAssistantError):
        await save(hass)


async def test_card_is_served(hass, vemer, entry, hass_client_no_auth):
    await setup(hass, entry)
    client = await hass_client_no_auth()
    with patch(
        "homeassistant.components.onboarding.async_is_onboarded", return_value=True
    ):
        page = await (await client.get("/")).text()
    assert "/vemer/vemer-program-card.js?v=" in page
    response = await client.get("/vemer/vemer-program-card.js")
    assert response.status == 200
    assert "vemer-program-card" in await response.text()


async def create(hass, **data):
    response = await hass.services.async_call(
        "vemer",
        "create_program",
        {"entity_id": ENTITY, "name": " Weekend ", "week": NEW, **data},
        blocking=True,
        return_response=True,
    )
    return response[ENTITY]


async def test_create_program(hass, vemer, entry):
    await setup(hass, entry)
    assert await create(hass) == {"program_id": 9}
    sent = vemer.sent("CreateUserProgram")[0]["Program"]
    assert (sent["deDescrizione"], sent["flSummer"]) == ("Weekend", False)
    assert sent["flProgrammaDefault"] is False
    assert len(sent["Details"]) == 168
    assert not vemer.sent("SetMode")
    assert (await get_programs(hass))["programs"][-1] == {
        "id": 9,
        "name": "Weekend",
        "editable": True,
        "week": NEW,
    }
    assert "Weekend" in hass.states.get(ENTITY).attributes["preset_modes"]


async def test_create_program_for_current_season(hass, vemer, entry):
    vemer.statuses[1]["flSummerUser"] = True
    await setup(hass, entry)
    await create(hass)
    assert vemer.sent("CreateUserProgram")[0]["Program"]["flSummer"] is True


@pytest.mark.parametrize("name", ["", "  ", "Lavoro"])
async def test_create_refuses_empty_or_used_name(hass, vemer, entry, name):
    await setup(hass, entry)
    with pytest.raises((Invalid, ServiceValidationError)):
        await create(hass, name=name)
    assert not vemer.sent("CreateUserProgram")


async def test_rejected_creation_is_reported(hass, vemer, entry):
    vemer.errors["CreateUserProgram"] = 5
    await setup(hass, entry)
    with pytest.raises(HomeAssistantError):
        await create(hass)


async def delete(hass, program_id):
    await hass.services.async_call(
        "vemer",
        "delete_program",
        {"entity_id": ENTITY, "program_id": program_id},
        blocking=True,
    )


async def test_delete_program(hass, vemer, entry):
    vemer.programs.append(program(6, "Vecchio"))
    await setup(hass, entry)
    await delete(hass, 6)
    assert vemer.sent("DeleteUserProgram")[0]["idProgramma"] == 6
    assert hass.states.get(ENTITY).attributes["preset_modes"] == ["Lavoro", "Vacanza"]


@pytest.mark.parametrize("program_id", [7, 8, 99])
async def test_delete_refuses_default_and_other_programs(
    hass, vemer, entry, program_id
):
    await setup(hass, entry)
    with pytest.raises(ServiceValidationError):
        await delete(hass, program_id)
    assert not vemer.sent("DeleteUserProgram")


@pytest.mark.parametrize("field", ["idProgramma", "idUltimoProgrammaWinter"])
async def test_delete_refuses_program_used_by_any_thermostat(hass, vemer, entry, field):
    """I programmi sono dell'account; lo stato si rilegge, l'app può averlo cambiato."""
    vemer.programs.append(program(6, "Vecchio"))
    vemer.statuses[2] = dict(vemer.statuses[1])
    await setup(hass, entry)
    vemer.statuses[2] |= {field: 6}
    with pytest.raises(ServiceValidationError, match="in uso"):
        await delete(hass, 6)
    assert not vemer.sent("DeleteUserProgram")
