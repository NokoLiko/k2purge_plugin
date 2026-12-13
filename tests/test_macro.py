"""Renders klipper/SmartPurge_K2.cfg with Klipper's Jinja delimiters."""

import ast
import re
from pathlib import Path

import jinja2

from k2purge_plugin.process import SLOTS

CFG = (Path(__file__).parent.parent / "klipper/SmartPurge_K2.cfg").read_text()


class Obj(dict):
    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(key) from None


MACROS = {}
for block in re.split(r"(?m)^\[gcode_macro ", CFG)[1:]:
    name, rest = block.split("]", 1)
    variables = {
        m[1]: ast.literal_eval(m[2].split("  #")[0].strip())
        for m in re.finditer(r"(?m)^variable_(\w+): *(.*)$", rest)
    }
    MACROS[name] = (variables, rest.split("gcode:\n", 1)[1])


def render(name, in_chute=0, sensor_on=False, **params):
    printer = Obj({
        "gcode_macro SMARTPURGE_K2_CONFIG": Obj(MACROS["SMARTPURGE_K2_CONFIG"][0], in_chute=in_chute),
        "output_pin fan0": Obj(value=0.5),
        "output_pin fan2": Obj(value=0.0),
        "filament_switch_sensor filament_sensor": Obj(enabled=sensor_on, filament_detected=True),
        "extruder": Obj(target=220.0),
    })  # fmt: skip
    out = jinja2.Environment(variable_start_string="{", variable_end_string="}").from_string(MACROS[name][1])
    text = out.render(printer=printer, params=Obj({k: str(v) for k, v in params.items()}), action_respond_info=lambda m: "")
    return [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]


def in_order(lines, *wanted):
    at = -1
    for w in wanted:
        at = lines.index(w, at + 1)
    return True


def test_slots_match_the_plugin():
    assert MACROS["SMARTPURGE_K2_CONFIG"][0]["tnn_map"] == SLOTS


def test_swap_waits_over_the_chute():
    out = render("SMARTPURGE_K2_CUT", NEXT_EXTRUDER=1)
    assert in_order(
        out, "BOX_CUT_MATERIAL", "BOX_GO_TO_EXTRUDE_POS", "BOX_MODE_WAIT", "BOX_RETRUDE_MATERIAL", "BOX_MODE_WAIT",
        "BOX_EXTRUDE_MATERIAL TNN=T1B", "BOX_EXTRUDER_EXTRUDE TNN=T1B", "BOX_NOZZLE_CLEAN", "BOX_MOVE_TO_SAFE_POS",
        "RESTORE_GCODE_STATE NAME=k2_cut_state MOVE=1 MOVE_SPEED=250.0",
    )  # fmt: skip


def test_flush_after_waiting_in_the_chute_returns_to_the_cut_point():
    cut = render("SMARTPURGE_K2_CUT", NEXT_EXTRUDER=0, STAY_IN_CHUTE=1)
    assert not any(line.startswith("RESTORE_GCODE_STATE") for line in cut)
    flush = render("SMARTPURGE_K2_FLUSH", in_chute=1, QUANTITY=100, TEMP=220)
    assert flush.count("G1 E33.33 F360") == 3  # 45 mm at most each
    assert "RESTORE_GCODE_STATE NAME=k2_cut_state MOVE=1 MOVE_SPEED=250.0" in flush


def test_nothing_is_purged_below_the_threshold():
    out = render("SMARTPURGE_K2_FLUSH", QUANTITY=0, TEMP=220, SKIP_THRESHOLD=2.0)
    assert not any(line.startswith(("BOX_", "G1")) for line in out)


def test_filament_sensor_is_left_as_it_was():
    on, off = (f"SET_FILAMENT_SENSOR SENSOR=filament_sensor ENABLE={n}" for n in (1, 0))
    out = render("SMARTPURGE_K2_CUT", NEXT_EXTRUDER=1)
    assert off in out and on not in out
    assert in_order(render("SMARTPURGE_K2_CUT", sensor_on=True, NEXT_EXTRUDER=1), off, on)


def test_small_purge_is_exact_and_box_commands_get_no_decimals():
    """BOX_MATERIAL_FLUSH LEN=2.67 TEMP=220.0 shut Klipper down in the first print (2026-12-12)."""
    out = render("SMARTPURGE_K2_FLUSH", in_chute=1, QUANTITY=2.6723, TEMP=220, SKIP_THRESHOLD=2.0)
    assert in_order(out, "M83", "BOX_GO_TO_EXTRUDE_POS", "G91", "G1 E2.67 F360", "G90", "BOX_NOZZLE_CLEAN")
    assert not any(line.startswith("M109") for line in out)
    assert "M109 S240" in render("SMARTPURGE_K2_FLUSH", QUANTITY=50, TEMP=240)
    for line in out + render("SMARTPURGE_K2_CUT", NEXT_EXTRUDER=0, STAY_IN_CHUTE=1):
        assert not (line.startswith("BOX_") and re.search(r"=\d+\.", line)), line
