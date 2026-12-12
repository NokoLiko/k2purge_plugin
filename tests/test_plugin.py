"""The OrcaSlicer side, against a stand-in for the `orca` module (signatures from OrcaSlicer 2.5.3)."""

import importlib
import sys
from types import ModuleType, SimpleNamespace

import pytest

from test_process import SAMPLE


@pytest.fixture
def plugin(monkeypatch):
    orca = ModuleType("orca")
    orca.base = object
    orca.plugin = lambda cls: cls
    orca.registered = []
    orca.register_capability = orca.registered.append
    orca.PluginResult = SimpleNamespace(RecoverableError="error")
    orca.ExecutionResult = SimpleNamespace(
        success=lambda message="", data="": ("ok", message),
        skipped=lambda message="": ("skipped", message),
        failure=lambda status, message, data="": (status, message),
    )
    orca.slicing = SimpleNamespace(
        SlicingPipelineCapabilityBase=type("Base", (), {"get_config": lambda self: "{}"}),
        Step=SimpleNamespace(psGCodePostProcess=1, posSlice=2),
    )
    monkeypatch.setitem(sys.modules, "orca", orca)
    sys.modules.pop("k2purge_plugin.plugin", None)
    yield importlib.import_module("k2purge_plugin.plugin")
    sys.modules.pop("k2purge_plugin.plugin", None)


def execute(plugin, path, step=1):
    return plugin.K2Purge().execute(SimpleNamespace(step=step, gcode_path=str(path)))


def test_registers_one_capability(plugin):
    plugin.K2PurgePackage().register_capabilities()
    assert plugin.orca.registered == [plugin.K2Purge]


def test_edits_the_file(plugin, tmp_path):
    f = tmp_path / "a.gcode"
    f.write_text(SAMPLE)
    status, message = execute(plugin, f)
    assert status == "ok" and "20 changes" in message
    assert "SMARTPURGE_K2_FLUSH" in f.read_text()


def test_other_steps_and_printers_do_nothing(plugin, tmp_path):
    assert execute(plugin, "missing", step=2)[0] == "ok"
    f = tmp_path / "a.gcode"
    f.write_text("; printer_model = Anycubic Kobra X\nT0\nT1\n")
    assert execute(plugin, f)[0] == "skipped"


def test_errors_stop_the_export(plugin, tmp_path):
    assert execute(plugin, tmp_path / "missing.gcode")[0] == "error"
    f = tmp_path / "a.gcode"
    f.write_text(SAMPLE + "M8200 C\n")
    assert execute(plugin, f)[0] == "error"


def test_config_page(plugin):
    page = plugin.K2Purge().get_config_ui()
    assert "{{VERSION}}" not in page and "K2 Purge" in page and "len: 76.1" in page
