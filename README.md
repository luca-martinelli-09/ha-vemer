<div align="center">

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/custom_components/vemer/brand/icon.png" alt="Vemer icon" width="112">

# Vemer for Home Assistant

🌡️ Vemer Wi-Fi programmable thermostats in Home Assistant, weekly programs included.

**English** · [Italiano](README.it.md)

[![Version](https://img.shields.io/github/v/release/luca-martinelli-09/ha-vemer?label=version)](https://github.com/luca-martinelli-09/ha-vemer/releases)
[![CI](https://github.com/luca-martinelli-09/ha-vemer/actions/workflows/ci.yml/badge.svg)](https://github.com/luca-martinelli-09/ha-vemer/actions/workflows/ci.yml)
[![HACS](https://img.shields.io/badge/HACS-custom-41BDF5)](https://hacs.xyz)
[![MIT license](https://img.shields.io/github/license/luca-martinelli-09/ha-vemer?label=license)](LICENSE)

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/en/program-card.png" alt="Card with the weekly grid: the time slots of each day, colored and with their temperature; the current hour is outlined" width="820">

</div>

**Unofficial** integration: it uses the Vemer cloud, with the same account as the app.

## ✨ What you can do

- 🔥 See the temperature and heating status, change the temperature, turn it on and off.
- 📋 Pick the weekly program from the thermostat dialog or from an automation.
- 🗓️ Create programs and edit their schedule by dragging over the grid, on your phone too.
- 🎚️ Change the T1, T2 and T3 temperatures of the current season.
- ☀️ Switch between winter and summer.
- 🌴 Plan holidays in the Home Assistant calendar.
- ⏱️ Hold a temperature for a limited time, for example 20 °C for 2 hours.
- 📶 Check the last communication, Wi-Fi signal and firmware.

> [!NOTE]
> Every feature has been verified on one real thermostat (firmware 3.3). The interface is
> available in English and Italian; some error messages are in Italian only.

## 📦 Installation

You need [HACS](https://hacs.xyz) and Home Assistant 2026.10 or later.

1. Add the repository to HACS and download **Vemer**:

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=luca-martinelli-09&repository=ha-vemer&category=integration)

2. Restart Home Assistant.
3. Add the integration and sign in with your Vemer app credentials:

   [![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=vemer)

If you add a thermostat to your account, reload the integration to see it.

## 🗓️ Program grid

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/en/program-card-mobile.png" alt="The same grid being edited on a phone, with the dark theme: days are columns, with Cancel and Save below" width="260" align="right">

The grid is a dashboard card: it does not appear in the thermostat dialog.

On a dashboard choose **Add card → Vemer: weekly program**, then your thermostat.

1. Pick the program and press **Edit**: until you do, scrolling with your finger changes nothing.
2. Pick a level and drag over the hours you want to change.
3. Press **Save**, or **Cancel** to go back to the previous schedule.

With a keyboard, use the arrows to move and, while editing, `1`, `2`, `3` to set the level.

- 🔄 The button at the top reloads everything from Vemer, for example after a change in the app.
- 📍 The outlined cell is the current hour. The program the thermostat is following is marked
  **(in use)**: in manual mode or when off, none is.
- ➕ **New** creates a program from the schedule on screen and opens it for editing. To run it,
  pick it under **Preset** in the thermostat dialog.
- 🗑️ **Delete**, while editing, removes the program from your Vemer account too. You cannot
  delete the one in use, nor the last one used in each season.
- 🔒 Vemer's default programs are read-only: use **Duplicate** to get a copy you can edit.
- 🌡️ T1, T2 and T3 belong to the thermostat: they apply to **every** program of the season.
- 🛟 If you changed something in the app in the meantime, saving stops instead of overwriting it.

If the card does not show up after an update, reload the page and clear the cache.

<br clear="right">

| Pick a program: **Preset** in the thermostat | Create a program: **New** in the grid |
|:---:|:---:|
| <img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/en/thermostat.png" alt="Thermostat dialog with the temperature, Auto mode and the current program under Preset" width="380"> | <img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/en/new-program.png" alt="New program dialog with the name field and the Cancel and Create buttons" width="380"> |

## 🌴 Holidays

Each thermostat has a **Holidays** calendar on the Home Assistant **Calendar** page.

- To add one, press **Add event** and turn on **All day**. The title is not kept: Vemer only
  stores the dates.
- To delete one, open it and press **Delete event**.
- Back-to-back periods become a single holiday.

## ⚙️ Actions for automations

| Action | What it does |
|---|---|
| `vemer.get_programs` | Returns the programs, schedules and temperatures of the season |
| `vemer.refresh` | Reloads status, programs and holidays right away |
| `vemer.create_program` | Creates a program in the current season, without starting it |
| `vemer.save_program` | Replaces the schedule of a program you created |
| `vemer.delete_program` | Deletes a program you created that is not in use |
| `vemer.set_manual` | Holds a temperature for the given time, from 1 minute to 24 hours |
| `vemer.set_temperatures` | Changes T1, T2 or T3 |

```yaml
action: vemer.set_temperatures
target:
  entity_id: climate.home
data:
  t3: 20.5
```

For a "20 °C for 2 hours" dashboard button, add a **Manual** card with:

```yaml
type: button
name: 20 °C for 2 hours
icon: mdi:timer-outline
tap_action:
  action: perform-action
  perform_action: vemer.set_manual
  target:
    entity_id: climate.home
  data:
    temperature: 20
    duration:
      hours: 2
```

To change season, use the thermostat's **Season** entity and the `select.select_option` action
(`winter` or `summer`).

## 📱 Using Home Assistant and the Vemer app together

Vemer allows **one session per account**: when Home Assistant signs in the app is signed out,
and vice versa. When you open the app, Home Assistant pauses its updates for 15 minutes and
shows the latest data. To avoid the wait, use the 🔄 button on the program card or
`vemer.refresh`. Like any command sent from Home Assistant, it signs the app out right away.

The thermostat does not receive commands instantly: it can take several minutes. It syncs on its
own about once an hour, so it only becomes unavailable after 3 hours of silence. The **Last
communication** sensor always stays visible.

## 🛠️ Development

```bash
uv sync
uv run pre-commit install
uv run ruff check && uv run ruff format --check && uv run mypy && uv run pytest
npx @biomejs/biome@2.6.12 check .
```

To read the real status without changing anything, run `python3 tools/read_status.py`, adding
`programs` for the programs or `details` for holidays and diagnostics. It asks for the password
in the terminal and prints no tokens, names or identifiers.

**New version:** update `manifest.json`, `pyproject.toml` and [CHANGELOG.md](CHANGELOG.md). Once
it reaches `main` and the CI is green, the release is created automatically.

## 📄 License and trademark

The code is under the [MIT](LICENSE) license. The Vemer name and icon belong to Vemer S.p.A. and
are not covered by it.
