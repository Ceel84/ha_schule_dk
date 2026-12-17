# ha_schule_dk

[Deutsche Version](README.md)

Home Assistant integration for the substitution plan of **schule.dk**.

The integration signs in with your schule.dk account, loads the timetable of your
children once per hour, and creates two sensors for each child: plan for the current
week and plan for the next week. A custom dashboard card shows the plan as a table.

> Unofficial project. It does not belong to schule.dk.

**Open directly in Home Assistant:**
[Open ha_schule_dk in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ceel84&repository=ha_schule_dk&category=integration)

The link opens the repository in HACS. If you have not added the repository yet,
Home Assistant offers to add it as a custom repository.

## Features

- Sign in with username and password in the HA dialog (no credentials in
  `secrets.yaml` or in the configuration).
- Select the school in the dialog. The list comes live from schule.dk.
- Select children from the account after login.
- Two sensors per child: plan for the current week and plan for the next week.
- Custom dashboard card `schule-dk-plan-card` with a table and settings.
  The integration loads the card automatically.
- Replace abbreviations in the plan: subjects (e.g. `MA` → `Mathe`) and teachers
  (e.g. `Fy` → `Frau Yilmaz`).
- Show and hide subjects in the card with a click.
- Set colors for substitutions (`!...!`) and normal subjects.
- Automatic update every hour.
- Renew the login (reauth) when the password changed or expired.
- Edit children later without setting up the integration again.

## Requirements

- Home Assistant (current version).
- A parent account at schule.dk with access to the substitution plan.
- No two-factor login. The integration cannot complete the two-factor sign-in.

## Installation

### Option 1: HACS (custom repository)

Requirement: HACS is installed in Home Assistant.

1. Open **HACS** and go to **Integrations**.
2. Click the **three dots** at the top right and select
   **Custom repositories**.
3. Enter this URL: `https://github.com/Ceel84/ha_schule_dk`
4. Select **Integration** as the category.
5. Click **Add**.
6. Search for **ha_schule_dk** in HACS and install the integration.
7. Restart Home Assistant.
8. Open **Settings → Devices & services → Add integration** and search for
   **ha_schule_dk**.

Alternatively you can use the link above: it opens the repository directly in
Home Assistant and offers to add it as a custom repository.

### Option 2: Zip file

1. Download `ha_schule_dk.zip` from this repository.
2. Extract the file. You get the folder `ha_schule_dk`.
3. Copy the folder to `/config/custom_components/`. The path must look like this
   afterwards: `/config/custom_components/ha_schule_dk/manifest.json`.
4. Restart Home Assistant.
5. Open **Settings → Devices & services → Add integration** and search for
   **ha_schule_dk**.

### Option 3: Files by hand

1. Create the folder `/config/custom_components/ha_schule_dk/`.
2. Copy all files from the root of this repository into it:
   `__init__.py`, `api.py`, `config_flow.py`, `const.py`, `coordinator.py`,
   `frontend.py`, `manifest.json`, `plan.py`, `sensor.py`, `strings.json`, the folder
   `frontend/` and the folder `translations/`.
3. Restart Home Assistant.
4. Add the integration as described above.

## Setup

### Step 1: School and access

![Dialog schule.dk access](docs/einrichtung-schule.png)

1. Select your **school** from the list.
2. Enter your **username** and **password**.
3. Click **OK**.

The integration checks the login and then loads the children from your account.

### Step 2: Select children

![Dialog children](docs/einrichtung-kinder.png)

Select the children to add and click **OK**.

Then the setup is done. For each selected child, two sensors are created (current and next week).

## Sensors

Each child gets two sensors:

- `Stundenplan <Name> (Aktuelle Woche)`, for example
  `Stundenplan Max Mustermann (Aktuelle Woche)`
- `Stundenplan <Name> (Nächste Woche)`, for example
  `Stundenplan Max Mustermann (Nächste Woche)`

- **State:** `aktualisiert`
- **Icon:** `mdi:calendar-clock`
- **Device:** one service device `schule.dk` per account

### Attributes

| Attribute | Meaning |
| --- | --- |
| `kind` | Display name of the child, e.g. `Max Mustermann` |
| `schule` | Name of the school from the portal |
| `rows` | List of the lessons of the week (current or next week) |
| `last_update` | Time of the last fetch, e.g. `2026-12-16 14:55:13.856200` |

### Structure of `rows`

Each row is one lesson (breaks are skipped):

| Field | Meaning |
| --- | --- |
| `time` | Lesson number, e.g. `1.` |
| `start` | Start time, e.g. `07:40` |
| `end` | End time, e.g. `08:25` |
| `cells` | List with five cells: Monday to Friday |
| `subject_changes` | Object for subject changes (currently always empty) |

A cell contains the text from the plan. Multiple lines are stacked and separated
by a line break. An empty cell means: no lesson.

Example sensor:

```yaml
kind: Max Mustermann
schule: Beispielschule
rows:
  - time: "1."
    start: "07:40"
    end: "08:25"
    cells:
      - "!---!"
      - ""
      - "Mathe\n204\nMü"
      - ""
      - ""
    subject_changes: {}
last_update: "2026-12-16 14:55:13.856200"
```

### Characters in the plan

- `!---!` means: the lesson is cancelled.
- Text between exclamation marks, e.g. `!Mathe 204 Mü!`, means: change.
- Holidays and events appear as text in the cell.

## Dashboard card

The integration brings its own card for the dashboard. You do not need to create
a file or add a resource in Home Assistant. The card loads automatically as soon
as the integration is set up.

### Add the card

1. Open your dashboard and click **Edit**.
2. Click **Add card**.
3. Search for **schule.dk Stundenplan** and select the card.
4. Select the **sensor** of a child, e.g.
   `sensor.stundenplan_max_mustermann_aktuelle_woche`.
5. Adjust the display as you like and click **Save**.

If the card does not appear in the list after installation or an update, restart
Home Assistant and reload the page in the browser (`Ctrl` + `F5`).

### YAML example

```yaml
type: custom:schule-dk-plan-card
entity: sensor.stundenplan_max_mustermann_aktuelle_woche
title: Stundenplan Max Mustermann
show_times: true
compact: false
hide_empty_days: false
change_color: red
normal_color: green
subjects:
  MA: Mathe
  D: Deutsch
  EN: Englisch
teachers:
  Fy: Frau Yilmaz
  Ru: Herr Rupp
```

### Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `entity` | (required) | Sensor of a child, e.g. `sensor.stundenplan_max_mustermann_aktuelle_woche` |
| `title` | Name of the child | Title of the card |
| `show_times` | `true` | Show column with lesson and time |
| `compact` | `false` | Small font and less spacing |
| `hide_empty_days` | `false` | Hide days without entries in this week |
| `change_color` | `red` | Color for entries with `!...!` (substitutions) |
| `normal_color` | `green` | Color for entries without `!...!` (normal subjects) |
| `subjects` | empty | Map abbreviation → subject name, e.g. `MA: Mathe` |
| `teachers` | empty | Map abbreviation → name, e.g. `Fy: Frau Yilmaz` |

The card shows columns from Monday to Friday and one row per lesson.
Each cell shows the text from the plan. On narrow screens you can scroll the
table sideways.

### Replace abbreviations

Use `subjects` to replace subject abbreviations and `teachers` to replace teacher
abbreviations. The map applies to the whole cell text:

- If the abbreviation is alone on a line, the card replaces the whole line.
- If the abbreviation is in a line with multiple words, the card replaces only the
  abbreviation. This also works for changes with exclamation marks, e.g. `!MA!`.
- Upper and lower case does not matter.
- If an abbreviation is in both lists, the map from `subjects` applies.

In the card editor you enter the map in the fields **Fächer** and **Lehrer**.
Write one abbreviation and the name per line, separated by `=` or `:`, for
example:

```text
MA = Mathe
D = Deutsch
```

Empty lines and lines starting with `#` are ignored.

### Hide subjects

Above the table the card shows all subjects of the week as buttons. Click a
subject to hide it. A hidden subject is struck through and shown fainter. Click
it again to show it again.

The selection is saved in the browser and applies only to this card on this
device. The card detects the subject from the first line of a cell, e.g.
`Mathe` in `Mathe / 204 / Mü` or `Mathe` in `!Mathe 204 Mü!`.

### Colors

The card fills each cell with a color:

- Entries with `!...!` (substitutions and cancellations) get `change_color`.
  Default is `red`.
- Entries without `!...!` (normal subjects) get `normal_color`.
  Default is `green`.

Enter a CSS color, e.g. `red`, `green`, `#ff0000` or `rgb(255, 0, 0)`.
The font color adjusts automatically so the text stays readable.

If the sensor is not available or has no entries, the card shows a short message.

## Edit children

1. Open **Settings → Devices & services**.
2. Click **Configure** at **ha_schule_dk**.
3. Select the children again and click **OK**.

The integration reloads. Sensors of children that are already set up keep
their ID.

## Renew login

When the password is no longer correct, Home Assistant shows a message to sign in
again. Click it and enter username and password again.

## Update

The integration requests schule.dk once per hour. This matches the schedule
`cron(0 * * * *)` of the original script. Each fetch loads the current week
(`offset=0`) and the next week (`offset=1`).

If the plan for a child cannot be loaded, the sensor keeps the data from the last
successful fetch. If no child can be loaded, the sensor shows the error in
Home Assistant.

## Troubleshooting

| Message | Cause and solution |
| --- | --- |
| Login failed | Username or password is wrong. Check both entries. |
| Connection to schule.dk failed | Check the school and your network. |
| The school list could not be loaded | Check your network and try again. |
| No children found in this account | Use a parent account. |
| Two-factor login active | Turn off two-factor login or use an account without it. |
| Select at least one child | Set at least one check mark. |

### Rename from `schule_dk`

Earlier versions were named `schule_dk`. If you had this version installed:

1. Remove the old folder `/config/custom_components/schule_dk/`.
2. Delete the old entry in Home Assistant under **Devices & services**.
3. Install `ha_schule_dk` as described above and set it up again.

## Files in the repository

| File | Content |
| --- | --- |
| `__init__.py` | Setup and reload of the integration |
| `api.py` | Access to schule.dk (login, children, lesson times, plan) |
| `config_flow.py` | Dialogs for setup, children and login |
| `const.py` | Keys, addresses and update interval |
| `coordinator.py` | Hourly fetch for current and next week, error handling |
| `frontend.py` | Loads the dashboard card into Home Assistant |
| `frontend/schule-dk-plan-card.js` | Dashboard card for the table view |
| `plan.py` | Converts the plan into the format of `rows` |
| `sensor.py` | Sensors and attributes |
| `manifest.json` | Integration metadata |
| `hacs.json` | Metadata for HACS |
| `strings.json`, `translations/` | Texts for the dialogs (German and English) |
| `ha_schule_dk.zip` | Ready archive for the installation |
| `docs/` | Screenshots for this guide |
| `README.md`, `README.en.md` | Guide in German and English |

## Notes and limits

- The integration uses the same interfaces as the web site of schule.dk.
  Changes at schule.dk can break the integration.
- `subject_changes` is currently always empty.
- Two-factor login is not supported.
- Only the current and next week and only the substitution plan are loaded.

## Version

Current version: **1.4.0**

The version follows the scheme `MAJOR.MINOR.PATCH`:

- `PATCH` (e.g. 1.0.0 → 1.0.1): bug fixes and small changes.
- `MINOR` (e.g. 1.0.0 → 1.1.0): new features, still compatible.
- `MAJOR` (e.g. 1.0.0 → 2.0.0): big changes that are not compatible.
