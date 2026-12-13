# K2 Purge - OrcaSlicer plugin for the Creality K2 series with CFS, based on ChromaSave.
# Copyright (C) 2026 Nicolas Stirnemann
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Checks around ChromaSave's engine: what goes in, and that what comes out is printable."""

import re
from types import SimpleNamespace

from .core_engine import filament_change_optimizer

ZONES_ON = ("Prime tower", "Wipe tower", "Support", "Support interface", "Sparse infill", "Dense infill", "Solid infill")
ZONES_OFF = (
    "Internal solid infill", "Skirt", "Brim", "Gap fill", "Outer wall", "Inner wall", "Overhang wall",
    "Top surface", "Bottom surface", "Internal bridge", "Bridge", "Custom",
)  # fmt: skip

DEFAULTS = {
    "len": 76.1,  # cutter to nozzle tip on the K2 series
    "sm": 10.0,
    "min_saving": 3.0,
    "skip_purge": 2.0,
    "purge_target": "hybrid",
    "pre_cut_retract": False,
    "max_pre_cut_retract": 18.0,
    "sre": True,
    "rem": 5.0,
    "aipc": True,
    "SAFETY_ZONES": {**dict.fromkeys(ZONES_ON, True), **dict.fromkeys(ZONES_OFF, False)},
}

TOOL = re.compile(r"^T(\d+)\b")
CUT = re.compile(r"^SMARTPURGE_K2_CUT NEXT_EXTRUDER=(\d+)")
FLUSH = re.compile(r"^SMARTPURGE_K2_FLUSH QUANTITY=([\d.]+)")
SLOTS = [f"T{box}{slot}" for box in range(1, 5) for slot in "ABCD"]  # tnn_map in SmartPurge_K2.cfg


class PurgeError(Exception):
    """The G-code must not be printed. OrcaSlicer shows the message and exports nothing."""


class NothingToDo(Exception):
    """The G-code is left as it was."""


def merged_config(saved: dict | None) -> dict:
    saved = saved or {}
    zones = {**DEFAULTS["SAFETY_ZONES"], **(saved.get("SAFETY_ZONES") or {})}
    return {**DEFAULTS, **saved, "SAFETY_ZONES": zones}


def gcode_settings(lines: list[str]) -> dict[str, str]:
    """The settings OrcaSlicer writes as `; key = value`."""
    found = {}
    for line in lines:
        if line.startswith("; ") and " = " in line:
            key, value = line[2:].split(" = ", 1)
            found[key.strip()] = value.strip()
    return found


def tool_changes(lines: list[str]) -> tuple[int | None, list[int]]:
    """First tool, and the tools it changes to. Repeating the loaded tool is not a change."""
    first = current = None
    changes = []
    for line in lines:
        if m := TOOL.match(line):
            tool = int(m[1])
            if current is None:
                first = tool
            elif tool != current:
                changes.append(tool)
            current = tool
    return first, changes


def _floats(text: str, sep: str = ",") -> list[float]:
    return [float(v) for v in text.split(sep) if v.strip()]


def check_input(lines: list[str], settings: dict[str, str]) -> list[int]:
    model = settings.get("printer_model", "")
    if not model.startswith("Creality K2"):
        raise NothingToDo(f"not a Creality K2 G-code (printer: {model or 'unknown'})")
    _, changes = tool_changes(lines)
    if not changes:
        raise NothingToDo("no filament changes")
    if any(line.startswith("M8200 ") for line in lines):
        raise PurgeError("the filament change G-code uses M8200; only profiles that change with T<n> are supported")
    if any(tool >= len(SLOTS) for tool in changes):
        raise PurgeError("more than 16 filaments")
    count = len(settings.get("filament_colour", "").split(";"))
    if len(_floats(settings.get("flush_volumes_matrix", ""))) != count * count:
        raise PurgeError("the flushing volumes table does not match the number of filaments")
    return changes


def check_output(lines: list[str], first: int | None, changes: list[int]) -> None:
    """Every change became one CUT followed by one FLUSH, in the original order."""
    cuts, flushes = [], 0
    for line in lines:
        if m := CUT.match(line):
            if len(cuts) != flushes:
                raise PurgeError("two cuts without a flush in between")
            cuts.append(int(m[1]))
        elif FLUSH.match(line):
            flushes += 1
            if flushes != len(cuts):
                raise PurgeError("a flush without its cut")
        elif (m := TOOL.match(line)) and (cuts or int(m[1]) != first):
            raise PurgeError(f"a stock T{m[1]} change was left in the file")
    if cuts != changes or flushes != len(changes):
        raise PurgeError(f"expected the changes {changes}, the result has {cuts} and {flushes} flushes")


def process(path: str, saved: dict | None = None) -> tuple[list[str], str]:
    """Returns the new lines and a short report. Raises NothingToDo or PurgeError."""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    settings = gcode_settings(lines)
    changes = check_input(lines, settings)
    first, _ = tool_changes(lines)
    cfg = merged_config(saved)
    colors = settings["filament_colour"].split(";")
    n = len(colors)
    engine_cfg = SimpleNamespace(
        **{k: v for k, v in cfg.items() if k != "SAFETY_ZONES"},
        filepath=path,
        console=False,
        dia=1.75,
        den=1.24,
        dzones=[zone for zone, on in cfg["SAFETY_ZONES"].items() if not on],
        # OrcaSlicer already multiplied the table when it wrote it to the file.
        flush_matrix=_floats(settings["flush_volumes_matrix"]),
        flush_multiplier=1.0,
        # Without the alpha of #RRGGBBAA: the engine would write the code as is, and Klipper cuts a line at "#".
        colors=[c.strip()[:7] for c in colors],
        types=settings.get("filament_type", ";".join(["PLA"] * n)).split(";"),
        diams=_floats(settings.get("filament_diameter", "")) or [1.75] * n,
        densities=_floats(settings.get("filament_density", "")) or [1.24] * n,
        min_purge=_floats(settings.get("filament_minimal_purge_on_wipe_tower", "")) or [10.0] * n,
        prime_volume=float(settings.get("prime_volume", 25)),
    )
    out = "".join(filament_change_optimizer(engine_cfg)["new_lines"]).splitlines(keepends=True)
    check_output(out, first, changes)

    chute = [float(m[1]) for line in out if (m := FLUSH.match(line))]
    slots = ", ".join(f"filament {t + 1} = {SLOTS[t]}" for t in sorted({first, *changes}))
    report = f"{len(changes)} changes, {sum(chute):.0f} mm purged through the chute. CFS slots: {slots}"
    return out, report


def process_file(path: str, saved: dict | None = None) -> str:
    out, report = process(path, saved)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(out)
    return report
