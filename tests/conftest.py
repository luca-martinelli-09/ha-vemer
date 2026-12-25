"""API Vemer simulata."""

import re
from datetime import date, timedelta

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)

# Va importato prima che la libreria di test aggiunga la sua cartella omonima.
import custom_components  # noqa: F401

USER = "test@example.com"
PASSWORD = "test-password"

STATUS = {
    "StatusCode": 0,
    "cdStatoMithos": 1,
    "cdStatoUser": 1,
    "defrmwVersion": "1.0",
    "flCaldaiaON": True,
    "flRefrigeratoreON": False,
    "flFunzionamentoLocaleMithos": False,
    "flRitardoComunicazione": False,
    "flSummerMithos": False,
    "flSummerUser": False,
    "idProgramma": 5,
    "idUltimoProgrammaSummer": 8,
    "idUltimoProgrammaWinter": 7,
    "vlTInterna": 19.4,
    "vlTManualeMithos": 18.0,
    "vlTManualeUser": 21.0,
    "vlTSetPointMithos": 20.0,
    "vlTSetPointUser": 20.0,
}


SETTINGS = {
    "StatusCode": 0,
    "flOnline": True,
    "deEmailAllarme": USER,
    "dtScadenzaManuale": "/Date(928142400000+0200)/",
    "flAllarmeTMinEnabled": True,
    "idMithos": 1,
    "vlTWinterOFF": 6.0,
    "vlTWinterT1": 16.0,
    "vlTWinterT2": 18.5,
    "vlTWinterT3": 20.0,
    "vlTSummerT1": 80.0,
    "vlTSummerT2": 23.0,
    "vlTSummerT3": 25.0,
}


def program(program_id, name, **fields):
    details = [
        {"cdGiorno": day, "vlOra": hour, "vlOffset": 0, "cdTSetPoint": "T1"}
        for day in range(1, 8)
        for hour in range(24)
    ]
    return {
        "id": program_id,
        "deDescrizione": name,
        "flSummer": False,
        "flProgrammaDefault": False,
        "Details": details,
        **fields,
    }


class FakeVemer:
    def __init__(self):
        self.calls = []
        self.logins = 0
        self.login_code = 0
        self.http_status = 200
        self.errors = {}
        self.altered_settings = {}
        self.statuses = {1: dict(STATUS)}
        self.settings = dict(SETTINGS)
        self.holidays = ["2027-01-13", "2027-01-14", "2027-01-15"]
        self.programs = [
            program(5, "Lavoro"),
            program(7, "Vacanza", flProgrammaDefault=True),
            program(8, "Estate", flSummer=True),
        ]

    @property
    def token(self):
        return f"token-{self.logins}"

    def expire(self):
        self.logins += 1

    def sent(self, name):
        return [data for call, data in self.calls if call == name]

    async def handle(self, method, url, data):
        name = url.path.rsplit("/", 1)[-1]
        self.calls.append((name, data))
        return AiohttpClientMockResponse(
            method, url, status=self.http_status, json=self.reply(name, data)
        )

    def reply(self, name, data):
        if name == "Login":
            if self.login_code or data["Password"] != PASSWORD:
                return {"StatusCode": self.login_code or 1, "tokenGUID": None}
            self.logins += 1
            return {"StatusCode": 0, "idUtente": 42, "tokenGUID": self.token}
        if data["tokenGUID"] != self.token:
            return {"StatusCode": 11}
        if name == "GetUserPrograms":
            code = self.errors.get(name, 0)
            summaries = [
                {key: value for key, value in program.items() if key != "Details"}
                for program in self.programs
            ]
            return {"StatusCode": code, "Programs": summaries}
        if name == "GetUserProgram":
            code = self.errors.get(name, 0)
            found = [p for p in self.programs if p["id"] == data["idProgramma"]]
            return {"StatusCode": code, "Program": found[0] if found else None}
        if name == "SaveUserProgram":
            saved = data["Program"]
            self.programs = [
                saved if program["id"] == saved["id"] else program
                for program in self.programs
            ]
            return {"StatusCode": 0}
        if name == "CreateUserProgram":
            if code := self.errors.get(name, 0):
                return {"StatusCode": code}
            self.programs = [*self.programs, {**data["Program"], "id": 9}]
            return {"StatusCode": 0, "idProgramma": 9}
        if name == "DeleteUserProgram":
            if code := self.errors.get(name, 0):
                return {"StatusCode": code}
            self.programs = [p for p in self.programs if p["id"] != data["idProgramma"]]
            return {"StatusCode": 0, "Devices": []}
        if name == "GetAdvancedSettings":
            return self.settings
        if name == "SaveAdvancedSettings":
            if code := self.errors.get(name, 0):
                return {"StatusCode": code}
            self.settings = {**self.settings, **data, **self.altered_settings}
            return {"StatusCode": 0}
        if name == "GetMithosListV3":
            devices = [{"Id": i, "deDescrizione": f"Casa {i}"} for i in self.statuses]
            return {"StatusCode": 0, "List": [{"Id": 0, "List": devices}]}
        if code := self.errors.get((name, data["idMithos"])):
            return {"StatusCode": code}
        if name == "GetStatus":
            return self.statuses[data["idMithos"]]
        if name == "GetMithosSettings":
            return {"StatusCode": 0, "WiFiFieldStrength": -64}
        if name == "ViewYearHolidays":
            return {"StatusCode": 0, "Dates": self.holidays}
        if name in ("SaveHolidayFlutter", "DeleteHolidayFlutter"):
            first = date.fromisoformat(data["dtVacanzaFrom"])
            last = date.fromisoformat(data["dtVacanzaTo"])
            days = {
                (first + timedelta(days=n)).isoformat()
                for n in range((last - first).days + 1)
            }
            current = set(self.holidays)
            kept = current | days if name.startswith("Save") else current - days
            self.holidays = sorted(kept)
            return {"StatusCode": 0}
        if name == "SetSeason":
            status = self.statuses[data["idMithos"]]
            self.statuses[data["idMithos"]] = {
                **status,
                "flSummerUser": data["flSummer"],
            }
        return {"StatusCode": 0}


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    """Carica custom_components."""


@pytest.fixture
def vemer(aioclient_mock):
    fake = FakeVemer()
    aioclient_mock.post(re.compile(r"^https://ws\.vemer\.it/"), side_effect=fake.handle)
    return fake


@pytest.fixture
def entry(hass):
    entry = MockConfigEntry(
        domain="vemer",
        unique_id="42",
        title=USER,
        data={"username": USER, "password": PASSWORD},
    )
    entry.add_to_hass(hass)
    return entry
