import gzip
from pathlib import Path

import pytest

from k2purge_plugin import __version__, process as p

ROOT = Path(__file__).parent.parent
# Two cubes, two PLA filaments, 20 changes. Sliced by OrcaSlicer 2.5.3 with a K2 Pro profile.
SAMPLE = gzip.decompress((ROOT / "tests/data/two_cubes_k2pro_orca253.gcode.gz").read_bytes()).decode()


@pytest.fixture
def run(tmp_path):
    def _run(text=SAMPLE, saved=None):
        f = tmp_path / "a.gcode"
        f.write_text(text)
        return p.process(str(f), saved)

    return _run


def purged(out):
    return sum(float(m[1]) for line in out if (m := p.FLUSH.match(line)))


def test_version_matches_pyproject():
    assert f'version = "{__version__}"' in (ROOT / "pyproject.toml").read_text()


def test_every_change_is_replaced_in_order(run):
    _, changes = p.tool_changes(SAMPLE.splitlines())
    out, report = run()
    assert len(changes) == 20
    assert [int(m[1]) for line in out if (m := p.CUT.match(line))] == changes
    assert "20 changes" in report and "filament 2 = T1B" in report


def test_only_the_changes_are_touched(run):
    def extrusion(lines):
        return [line for line in lines if line.startswith("G1") and "E" in line and "E-" not in line]

    out, _ = run()
    assert sorted(extrusion(out)) == sorted(extrusion(SAMPLE.splitlines(keepends=True)))


def test_flushing_table_is_used_as_written(run):
    # The file says multiplier 0.3 and a table already multiplied: it must not be applied again.
    bigger = SAMPLE.replace("flush_volumes_matrix = 0,172,76,0", "flush_volumes_matrix = 0,573,253,0")
    assert bigger != SAMPLE
    out, _ = run(bigger)
    assert "Matrix: 573.0 mm3" in "".join(out)
    assert purged(out) > purged(run()[0])


def test_bucket_only_purges_more_than_hybrid(run):
    assert purged(run(saved={"purge_target": "bucket_only"})[0]) > purged(run()[0])


def test_other_printers_are_left_alone(run):
    with pytest.raises(p.NothingToDo):
        run(SAMPLE.replace("printer_model = Creality K2 Pro", "printer_model = Anycubic Kobra X"))


def test_single_filament_is_left_alone(run):
    with pytest.raises(p.NothingToDo):
        run("".join(line for line in SAMPLE.splitlines(keepends=True) if not line.startswith("T1")))


def test_m8200_profiles_are_refused(run):
    with pytest.raises(p.PurgeError, match="M8200"):
        run(SAMPLE + "M8200 C\n")


def test_wrong_table_is_refused(run):
    with pytest.raises(p.PurgeError, match="table"):
        run(SAMPLE.replace("flush_volumes_matrix = 0,172,76,0", "flush_volumes_matrix = 0,172"))


CUT0, CUT1 = "SMARTPURGE_K2_CUT NEXT_EXTRUDER=0", "SMARTPURGE_K2_CUT NEXT_EXTRUDER=1"
FLUSH = "SMARTPURGE_K2_FLUSH QUANTITY=5.0"


@pytest.mark.parametrize(
    "lines",
    [
        ["T0", CUT1, FLUSH, "T0"],  # stock change left in
        ["T0", CUT1, CUT0, FLUSH, FLUSH],  # two cuts in a row
        ["T0", FLUSH, CUT1],  # flush before its cut
        ["T0", CUT1, FLUSH],  # a change is missing
        ["T0", CUT0, FLUSH, CUT1, FLUSH],  # wrong order
    ],
)
def test_bad_results_are_refused(lines):
    with pytest.raises(p.PurgeError):
        p.check_output(lines, 0, [1, 0])


def test_failed_file_is_not_written(tmp_path):
    f = tmp_path / "a.gcode"
    f.write_text(SAMPLE + "M8200 C\n")
    before = f.read_bytes()
    with pytest.raises(p.PurgeError):
        p.process_file(str(f))
    assert f.read_bytes() == before


def test_color_with_alpha_does_not_break_the_command(run):
    out, _ = run(SAMPLE.replace("filament_colour = #000000;#00AA00", "filament_colour = #000000FF;#00AA00FF"))
    assert not any("#" in line for line in out if p.FLUSH.match(line))
