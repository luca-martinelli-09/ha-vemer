#!/usr/bin/env python3
"""Read the status of the Vemer thermostats. It sends no commands.

Usage:
  python3 tools/read_status.py            status, one step at a time
  python3 tools/read_status.py programs   weekly programs and T1-T3 temperatures
  python3 tools/read_status.py details    holidays, timed manual, communication, Wi-Fi
"""

import datetime
import getpass
import json
import sys
import urllib.request

BASE_URL = "https://ws.vemer.it"
INVALID_SESSION = 11
# Only these fields are printed: tokens, names and identifiers stay hidden.
SAFE_FIELDS = {
    "StatusCode",
    "DeviceType",
    "appOnlyControl",
    "cdStatoMithos",
    "cdStatoMithosPrecedente",
    "cdStatoPrecedenteUser",
    "cdStatoUser",
    "defrmwVersion",
    "dtScadenzaManuale",
    "flCaldaiaON",
    "flFunzionamentoLocale",
    "flFunzionamentoLocaleMithos",
    "flFunzionamentoLocaleUser",
    "flOnline",
    "flRefrigeratoreON",
    "flRitardoComunicazione",
    "flSummer",
    "flSummerMithos",
    "flSummerUser",
    "idProgramma",
    "idUltimoProgrammaSummer",
    "idUltimoProgrammaWinter",
    "isLocalMode",
    "vlMaxRitardoComunicazione",
    "vlMinScadenzaManuale",
    "vlMinutiManuale",
    "vlRitardoComunicazione",
    "vlTInterna",
    "vlTManualeMithos",
    "vlTManualeUser",
    "vlTSetPoint",
    "vlTSetPointMithos",
    "vlTSetPointUser",
    "vlUltimaTManuale",
}
DETAIL_FIELDS = (
    "StatusCode",
    "deVersioneFW",
    "defrmwVersion",
    "dtLastCommunicationLocal",
    "dtLastCommunicationUTC",
    "dtNow",
    "dtScadenzaManuale",
    "vlMinScadenzaManuale",
    "vlMinutiManuale",
    "vlErroriModem",
    "vlRestartModem",
    "WiFiFieldStrength",
    "flVacanza",
    "nearestHolidayDay",
    "nearestHolidayMonth",
    "nearestHolidayYear",
    "nearestHolidayDuration",
    "currentHolidayDuration",
    "strHoliday",
    "flFunzionamentoMithos",
    "flFunzionamentoUser",
)
STEPS = (
    "as it is now",
    "in AUTO (program), set from the app",
    "in MANUAL with no expiry, set from the app",
    "OFF, set from the app",
    "after changing the temperature on its PANEL",
)


def post(path, payload):
    request = urllib.request.Request(
        f"{BASE_URL}/{path}",
        json.dumps(payload).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def safe(reply):
    return {key: value for key, value in reply.items() if key in SAFE_FIELDS}


class Session:
    """Vemer session, recreated when another login invalidates it."""

    def __init__(self, user, password):
        self._credentials = {"User": user, "Password": password}
        self._login()

    def _login(self):
        reply = post("User/Login", self._credentials)
        if reply.get("StatusCode") != 0 or not reply.get("tokenGUID"):
            raise SystemExit(f"Login refused: code {reply.get('StatusCode')}")
        self._auth = {key: reply[key] for key in ("idUtente", "tokenGUID")}

    def read(self, operation, service="Mithos", **params):
        path = f"{service}/{operation}"
        reply = post(path, {**self._auth, **params})
        if reply.get("StatusCode") == INVALID_SESSION:
            print("Session lost: logging in again (the app will be signed out).")
            self._login()
            reply = post(path, {**self._auth, **params})
        return reply


def show(session, devices):
    for number, device in enumerate(devices, 1):
        for operation in ("GetStatus", "GetMithosSettings"):
            reply = session.read(operation, idMithos=device["Id"])
            print(f"Thermostat {number}, {operation}:")
            print(json.dumps(safe(reply), indent=2, sort_keys=True))


def show_programs(session, devices):
    for number, device in enumerate(devices, 1):
        settings = session.read("GetAdvancedSettings", idMithos=device["Id"])
        levels = {
            key: value
            for key, value in settings.items()
            if key.startswith(("vlTWinter", "vlTSummer"))
        }
        print(f"Temperatures of thermostat {number}:")
        print(json.dumps(levels, indent=2, sort_keys=True))
    programs = session.read("GetUserPrograms", service="Program").get("Programs") or []
    for number, summary in enumerate(programs, 1):
        reply = session.read(
            "GetUserProgram", service="Program", idProgramma=summary["id"]
        )
        program = reply.get("Program") or {}
        season = "summer" if program.get("flSummer") else "winter"
        default = program.get("flProgrammaDefault")
        print(f"\nProgram {number} ({season}, default: {default})")
        days = {}
        for detail in program.get("Details") or []:
            slot = "{vlOra}+{vlOffset}={cdTSetPoint}".format(**detail)
            days.setdefault(detail["cdGiorno"], []).append(slot)
        for day, slots in days.items():
            print(f"  day {day}: {' '.join(slots)}")


def show_details(session, devices):
    today = datetime.date.today()
    for number, device in enumerate(devices, 1):
        print(f"Details of thermostat {number}:")
        for operation in (
            "GetStatus",
            "GetMithosSettings",
            "GetAdvancedInfo",
            "GetOnVacation",
        ):
            reply = session.read(operation, idMithos=device["Id"])
            fields = {key: reply[key] for key in DETAIL_FIELDS if key in reply}
            print(f"  {operation}: {json.dumps(fields, sort_keys=True)}")
        reply = session.read(
            "ViewYearHolidays", service="Holidays", idMithos=device["Id"]
        )
        code, dates = reply.get("StatusCode"), reply.get("Dates")
        print(f"  holidays, year: code {code}, {dates}")
        for offset in range(12):
            years, month = divmod(today.month - 1 + offset, 12)
            period = {"Year": today.year + years, "Month": month + 1}
            reply = session.read(
                "ViewMonthHolidays",
                service="Holidays",
                idMithos=device["Id"],
                **period,
            )
            code, dates = reply.get("StatusCode"), reply.get("Dates")
            if code != 0 or dates:
                print(f"  holidays, {period}: code {code}, {dates}")


def main(arguments=()):
    user = input("Vemer email: ").strip()
    session = Session(user, getpass.getpass())
    groups = session.read("GetMithosListV3").get("List") or []
    devices = [device for group in groups for device in group.get("List") or []]
    print(f"Thermostats found: {len(devices)}")
    for device in devices:
        print(json.dumps(safe(device), sort_keys=True))

    if "programs" in arguments:
        show_programs(session, devices)
        return
    if "details" in arguments:
        show_details(session, devices)
        print("\nDone.")
        return

    for step in STEPS:
        answer = input(f"\nThermostat {step}. Enter = read, s = skip: ")
        if answer.strip().lower() == "s":
            continue
        print(f"=== {step} ===")
        show(session, devices)
    print("\nDone.")


if __name__ == "__main__":
    main(sys.argv[1:])
