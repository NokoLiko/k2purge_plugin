"""python -m k2purge_plugin file.gcode: same edit as in OrcaSlicer, written to file_k2purge.gcode."""

import sys
from pathlib import Path

from .process import NothingToDo, PurgeError, process

if len(sys.argv) != 2:
    sys.exit(__doc__)
src = Path(sys.argv[1])
try:
    out, report = process(str(src))
except (NothingToDo, PurgeError) as e:
    sys.exit(f"{type(e).__name__}: {e}")
dst = src.with_name(f"{src.stem}_k2purge.gcode")
dst.write_text("".join(out), encoding="utf-8")
print(f"{report}\n{dst}")
