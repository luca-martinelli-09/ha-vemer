# Vemer for Home Assistant: design and plan

**Goal:** read and control Vemer programmable thermostats from Home Assistant through the cloud API `https://ws.vemer.it`.

## Approaches
- **Cloud (chosen):** no changes to the home network; depends on the Vemer servers.
- **Local (`vemer-gw`):** independent of the cloud, but needs DNS, MQTT and a server; tested on two modules only.

## Behavior
- Setup from the user interface with email and password; one climate entity per thermostat.
- Modes: off, auto (last program of the season), manual (heat or cool, following the season of the thermostat).
- Changing the temperature switches to manual. Reads every 60 seconds.
- If another login closes the session, reads stop for 15 minutes so that the app is not signed
  out; a command reopens the session right away. `vemer.refresh`, also on the card, reloads
  everything at once.
- Menu with the programs of the current season; reloaded at startup and after each use of the app.
- Grid to edit the programs created by the user; default programs are read-only. The card uses
  data already read, so opening it does not sign the app out.
- The grid can only be edited after pressing Edit; while editing, the controls that would discard
  the work are locked. T1-T3 are not: they are typed fields inside a collapsed panel.
- T1-T3 of the current season are changed from the same card.
- A new program starts from the schedule on screen, belongs to the current season and is not
  started. The season is a `select` entity; the card asks for confirmation before changing it.
- The card uses native components and only registers after `home-assistant`, which replaces
  `customElements` at startup.
- Icon: `brand/` works in Home Assistant. HACS 2.0.5 looks for it on
  `brands.home-assistant.io` instead, which no longer accepts new custom integrations.
- Default programs, the one in use and the last one used in each season cannot be deleted: the
  latter is the one that starts again when going back to auto.
- Holidays: one calendar per thermostat, in whole days. After each change the dates are read
  again from Vemer; if they do not match, the user sees an error.
- Unavailable after 3 hours without communication: the thermostat syncs about once an hour, while
  `flRitardoComunicazione` is set after just 30 minutes.
- The Wi-Fi signal needs one more read, done only after a new communication.
- Out of scope: groups, alarms, probe correction, frost protection, keypad lock, display.

## API
- Every call is a JSON POST with `idUtente` and `tokenGUID`, obtained from `/User/Login`.
- `StatusCode` 0 = ok; 11 = invalid session (observed with a made-up token): commands log in
  again and retry once, reads pause.
- `...User` fields = requested by the cloud; `...Mithos` = reported by the thermostat.

## Verified on the real thermostat (firmware 3.3, 2026-12-25)
- `cdStato*`: 1 program, 2 manual, 3 off. Manual with no expiry: `vlMinutiManuale` is null.
- After a command `...User` changes right away, `...Mithos` at the next communication (waits of
  more than 6 minutes observed).
- After a change on the panel the `...User` and `...Mithos` fields match and
  `flFunzionamentoLocale*` is true.
- One session per account: each new login signs the other one out, app included.
- Commands from Home Assistant, including `Unlock` after a change on the panel.
- A program has a T1-T3 level for 7 days (1 = Monday) and 24 hours, with `vlOffset` 0.
- The T1-T3 temperatures are in the thermostat settings, separate for each season, not in the
  program. `SaveAdvancedSettings` saves them together with all the other settings: the
  integration reads everything again right before, compares it afterwards and reports the
  differences. `flToFlush` is sent back as it is: its meaning is not documented.
- `SaveUserProgram` and `SaveAdvancedSettings`, tested from the card. The running program is
  applied again after saving.
- Holidays: `Holidays/ViewYearHolidays` returns one day per item, `YYYY-MM-DD`, last day included,
  even while the thermostat is late.
- `dtLastCommunicationUTC` is `YYYY-MM-DD HH:MM:SS`; `WiFiFieldStrength` is in dBm (-64).
- Sync observed every hour (the app shows last 00:16, next 1:16).
- Tested by the user with 0.4.0: `CreateUserProgram` with `id` 0, `DeleteUserProgram`,
  `SetSeason`, `SetMode` with `vlMinutiManuale`, `SaveHolidayFlutter` and `DeleteHolidayFlutter`.

## Plan
1. `tools/read_status.py`: read-only, checks the assumptions.
2. `api.py`: login, session renewal, reads and commands.
3. `coordinator.py`, `config_flow.py`, `climate.py`.
4. Tests with a simulated API; then commands tested on the real thermostat.
