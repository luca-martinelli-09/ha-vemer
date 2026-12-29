# Changelog

Versions follow [Semantic Versioning](https://semver.org/).

## 0.6.1

- 🌍 Error messages are now in English, and so are the names of holidays in the calendar.

## 0.6.0

- ✏️ The program card opens in view mode: hours only change after pressing **Edit**, so scrolling
  with a finger no longer changes them by mistake.

## 0.5.0

- 🔄 Button on the program card and `vemer.refresh` action to reload from Vemer right away,
  without waiting for the 15-minute pause after using the app.
- 📍 The current hour is outlined in the grid in manual mode, when off and in the other programs
  too.

## 0.4.0

- 🎨 Card redesigned with Home Assistant components, showing the time slots and their
  temperatures.
- 📍 Current hour and day highlighted, and the cell in use when the program is running.
- ➕ Create a program, also as a copy of a default one, and `vemer.create_program` action.
- ☀️ Change season from the card or with the new **Season** entity.
- 🗑️ Delete programs from the card or with `vemer.delete_program`.
- 🌴 **Holidays** calendar for each thermostat.
- ⏱️ `vemer.set_manual` action to hold a temperature for a limited time.
- 📶 **Last communication** and **Wi-Fi signal** sensors, and firmware on the device page.
- 🐛 The thermostat no longer becomes unavailable between one hourly sync and the next.
- 🐛 The card no longer fails when it loads before Home Assistant.

## 0.3.0

- 🗓️ **Vemer: weekly program** card to edit the schedule of the programs.
- 🌡️ Change the T1, T2 and T3 temperatures of the season from the card.
- ⚙️ `vemer.get_programs`, `vemer.save_program` and `vemer.set_temperatures` actions.
- 🖼️ Icon in the two sizes required by Home Assistant.

## 0.2.0

- 📋 Pick the program from the thermostat dialog.
- 🖼️ Vemer icon.

## 0.1.0

- 🎉 First version: temperature, on, off, auto and manual.
