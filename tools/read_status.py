#!/usr/bin/env python3
"""Legge lo stato dei termostati Vemer. Non invia nessun comando.

Uso:
  python3 tools/read_status.py            stato, un passaggio alla volta
  python3 tools/read_status.py programs   programmi settimanali e temperature T1-T3
  python3 tools/read_status.py details    vacanze, manuale a tempo, comunicazione, Wi-Fi
"""

import datetime
import getpass
import json
import sys
import urllib.request

BASE_URL = "https://ws.vemer.it"
INVALID_SESSION = 11
# Solo questi campi vengono stampati: token, nomi e identificativi restano nascosti.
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
    "così com'è adesso",
    "in AUTOMATICO (programma), impostato dall'app",
    "in MANUALE senza scadenza, impostato dall'app",
    "SPENTO, impostato dall'app",
    "con la temperatura cambiata dal PANNELLO del termostato",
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
    """Sessione Vemer, ricreata quando un altro login la invalida."""

    def __init__(self, user, password):
        self._credentials = {"User": user, "Password": password}
        self._login()

    def _login(self):
        reply = post("User/Login", self._credentials)
        if reply.get("StatusCode") != 0 or not reply.get("tokenGUID"):
            raise SystemExit(f"Login rifiutato: codice {reply.get('StatusCode')}")
        self._auth = {key: reply[key] for key in ("idUtente", "tokenGUID")}

    def read(self, operation, service="Mithos", **params):
        path = f"{service}/{operation}"
        reply = post(path, {**self._auth, **params})
        if reply.get("StatusCode") == INVALID_SESSION:
            print("Sessione persa: rifaccio il login (l'app verrà scollegata).")
            self._login()
            reply = post(path, {**self._auth, **params})
        return reply


def show(session, devices):
    for number, device in enumerate(devices, 1):
        for operation in ("GetStatus", "GetMithosSettings"):
            reply = session.read(operation, idMithos=device["Id"])
            print(f"Termostato {number}, {operation}:")
            print(json.dumps(safe(reply), indent=2, sort_keys=True))


def show_programs(session, devices):
    for number, device in enumerate(devices, 1):
        settings = session.read("GetAdvancedSettings", idMithos=device["Id"])
        levels = {
            key: value
            for key, value in settings.items()
            if key.startswith(("vlTWinter", "vlTSummer"))
        }
        print(f"Temperature del termostato {number}:")
        print(json.dumps(levels, indent=2, sort_keys=True))
    programs = session.read("GetUserPrograms", service="Program").get("Programs") or []
    for number, summary in enumerate(programs, 1):
        reply = session.read(
            "GetUserProgram", service="Program", idProgramma=summary["id"]
        )
        program = reply.get("Program") or {}
        season = "estate" if program.get("flSummer") else "inverno"
        default = program.get("flProgrammaDefault")
        print(f"\nProgramma {number} ({season}, predefinito: {default})")
        days = {}
        for detail in program.get("Details") or []:
            slot = "{vlOra}+{vlOffset}={cdTSetPoint}".format(**detail)
            days.setdefault(detail["cdGiorno"], []).append(slot)
        for day, slots in days.items():
            print(f"  giorno {day}: {' '.join(slots)}")


def show_details(session, devices):
    today = datetime.date.today()
    for number, device in enumerate(devices, 1):
        print(f"Dettagli del termostato {number}:")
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
        print(f"  vacanze, anno: codice {code}, {dates}")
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
                print(f"  vacanze, {period}: codice {code}, {dates}")


def main(arguments=()):
    user = input("Email Vemer: ").strip()
    session = Session(user, getpass.getpass())
    groups = session.read("GetMithosListV3").get("List") or []
    devices = [device for group in groups for device in group.get("List") or []]
    print(f"Termostati trovati: {len(devices)}")
    for device in devices:
        print(json.dumps(safe(device), sort_keys=True))

    if "programs" in arguments:
        show_programs(session, devices)
        return
    if "details" in arguments:
        show_details(session, devices)
        print("\nFatto.")
        return

    for step in STEPS:
        answer = input(f"\nMetti il termostato {step}. Invio = leggi, s = salta: ")
        if answer.strip().lower() == "s":
            continue
        print(f"=== {step} ===")
        show(session, devices)
    print("\nFatto.")


if __name__ == "__main__":
    main(sys.argv[1:])
