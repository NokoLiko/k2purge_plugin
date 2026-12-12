# K2 Purge - OrcaSlicer plugin for the Creality K2 series with CFS, based on ChromaSave.
# Copyright (C) 2026 Nicolas Stirnemann
# SPDX-License-Identifier: AGPL-3.0-or-later
"""OrcaSlicer side. The `orca` module only exists inside OrcaSlicer."""

import json
from pathlib import Path

import orca

from ._version import __version__
from .process import DEFAULTS, NothingToDo, PurgeError, process_file


class K2Purge(orca.slicing.SlicingPipelineCapabilityBase):
    def get_name(self):
        return "K2 Purge"

    def has_config_ui(self):
        return True

    def get_config_ui(self):
        page = (Path(__file__).parent / "config_ui.html").read_text(encoding="utf-8")
        return page.replace("{{VERSION}}", __version__)

    def get_default_config(self):
        return DEFAULTS

    def execute(self, ctx):
        if ctx.step != orca.slicing.Step.psGCodePostProcess:
            return orca.ExecutionResult.success()
        try:
            saved = self.get_config()
            if isinstance(saved, str):
                saved = json.loads(saved) if saved.strip() else {}
            report = process_file(ctx.gcode_path, saved)
        except NothingToDo as e:
            return orca.ExecutionResult.skipped(f"K2 Purge: {e}")
        except PurgeError as e:
            return orca.ExecutionResult.failure(orca.PluginResult.RecoverableError, f"K2 Purge: {e}")
        except Exception as e:  # any bug must stop the export, not hand over a half-edited file
            return orca.ExecutionResult.failure(orca.PluginResult.RecoverableError, f"K2 Purge: {type(e).__name__}: {e}")
        try:
            orca.host.ui.push_notification(orca.host.ui.NotificationLevel.RegularNotificationLevel, f"K2 Purge: {report}")
        except Exception:
            pass  # the G-code is fine; the same report goes to the log
        return orca.ExecutionResult.success(report)


@orca.plugin
class K2PurgePackage(orca.base):
    def register_capabilities(self):
        orca.register_capability(K2Purge)
