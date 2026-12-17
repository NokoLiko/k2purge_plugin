# k2purge_plugin

**English** · [Español](README.es.md)

An **OrcaSlicer** plugin that makes the **Creality K2 Pro with CFS** waste less filament on each
color change.

On the K2, the firmware decides how much to purge through the chute: at least about 150 mm per
change, even when the prime tower has already cleaned the nozzle. With this plugin the amount comes
from Orca's flushing table, subtracts what is purged in the tower and, when it can, cuts early so the
filament left in the hotend goes into infill or the tower.

> **Beta.** Tested on a K2 Pro with a complete print of 6 color changes, without errors. Early cuts,
> long chute purges and pause/resume are not tested yet. See [TESTING.md](TESTING.md) (in Spanish).

Based on [ChromaSave](https://github.com/deathstroke-co/ChromaSave) by Luis Miguel Lara
(deathstroke-co). The purge calculation and the macro are his. This project is not affiliated with
Creality, OrcaSlicer or ChromaSave.

## Changes from ChromaSave v1.2.3

- **The filament swap waits over the chute.** The original macro stays at the cutter, above the bed,
  while the CFS retracts and loads.
- **Purges with a plain extrusion**, not `BOX_MATERIAL_FLUSH`. That command only accepts integers:
  with decimals it shuts Klipper down mid-print.
- **Leaves the filament sensor as it was.** The original always turns it on, and the unload at the
  end of the print can be taken as a runout.
- **Wipes the nozzle** before going back to the part after an early cut.
- **Checks the result:** every change must end up as one cut and one purge, in the same order. If
  something does not match, Orca shows the error and does not export the file.
- **Only touches K2 G-code.** With another printer or a single filament it does nothing.
- K2 defaults (76.1 mm from the cutter to the nozzle).

## Installation

**1. Macro on the printer.** Copy [`klipper/SmartPurge_K2.cfg`](klipper/SmartPurge_K2.cfg) to the
config folder, add this line to `printer.cfg` and restart Klipper:

```ini
[include SmartPurge_K2.cfg]
```

Creality updates can delete the file. If that happens, Klipper won't start until you put it back or
remove the line. Use the macro from the **same release** as the plugin.

**2. Plugin in Orca** (2.5 or later). Download `k2purge_plugin-<version>-py3-none-any.whl` from
*Releases*. In Orca: **Plugins** → **Install local plugin**, and enable it.

**3. Process profile.** In **Others → Slicing Pipeline Plugin** add **K2 Purge** and save the
profile. The profile stores the plugin version, so after an update you may need to select it again.

## Usage

- **Slots are fixed:** filament 1 = slot A, 2 = B, 3 = C, 4 = D. The mapping on the printer screen
  is not used. When exporting, Orca tells you which slot it expects for each filament.
- **Prime tower** enabled.
- **Flushing multiplier** (Filament bar → *Flushing volumes*): 0.6 gave clean color from black to
  green in our test. With 0.3 almost everything stays in the tower and colors can mix.
- **Purge in prime tower** enabled (printer → Multimaterial): this way there are almost no poops.
- **Orca's preview does not show the changes.** They are applied when you export or send.

Without Orca, to check a file: `uv run python -m k2purge_plugin file.gcode`.

## Development

```sh
uv run pytest
uv build      # puts the .whl in dist/
```

| File | What it is |
|---|---|
| `src/k2purge_plugin/core_engine.py`, `colors.py` | ChromaSave engine, almost unchanged |
| `src/k2purge_plugin/process.py` | settings parsing and checks |
| `src/k2purge_plugin/plugin.py` | OrcaSlicer side |
| `src/k2purge_plugin/config_ui.html` | settings page |
| `klipper/SmartPurge_K2.cfg` | printer macro |
| `assets/` | Orca Cloud icon and description |

**Releasing:** bump the version in `pyproject.toml` and `_version.py`, and create a `vX.Y.Z` release.
The workflow runs the tests and attaches the wheel and the macro. With the repository variable
`ORCA_CLOUD_URL` it also publishes to Orca Cloud.

**Pulling ChromaSave changes:** the `upstream` branch holds its files unmodified.
`tools/update_upstream.sh <tag>` updates it; then review and `git merge upstream` into `main`.

## License

[AGPL-3.0-or-later](LICENSE), same as ChromaSave. Copyright (C) 2026 Luis Miguel Lara
(deathstroke-co) for the original code and Nicolas Stirnemann for the changes.
