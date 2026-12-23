"""Tests for the dovetail marker."""

from importlib.metadata import entry_points
from itertools import combinations
from pathlib import Path

from cadquery import Shape
from cadquery import Workplane
from cadquery.occ_impl.importers import importStep
from pytest import MonkeyPatch
from pytest import approx
from pytest import mark
from pytest import raises
from typer.testing import CliRunner

from dtaw_jigs.dovetail_markers.dovetail_marker import HEIGHT
from dtaw_jigs.dovetail_markers.dovetail_marker import INCH
from dtaw_jigs.dovetail_markers.dovetail_marker import THICKNESS
from dtaw_jigs.dovetail_markers.dovetail_marker import WIDTH
from dtaw_jigs.dovetail_markers.dovetail_marker import app
from dtaw_jigs.dovetail_markers.dovetail_marker import dovetail_marker
from dtaw_jigs.dovetail_markers.dovetail_marker import dovetail_markers
from tests.part_measurement import bounds
from tests.part_measurement import shape_of
from tests.part_measurement import stl_vertices

SIZE = (1.25 * INCH, 1.5 * INCH, 2 * INCH)
SPACING = (SIZE[0] + 10.16, SIZE[1] + 10.16)


def _taper(top_width: float) -> float:
    return (HEIGHT - THICKNESS) * INCH / ((WIDTH * INCH - top_width) / 2)


def _engraving(slope: float) -> list[Shape]:
    removed = dovetail_marker(slope, label=False).cut(dovetail_marker(slope))
    shapes = [shape for shape in removed.solids().vals() if isinstance(shape, Shape)]
    return sorted(shapes, key=lambda shape: -shape.BoundingBox().center.x)


def _check_files(out: Path, slope: float) -> None:
    solid = importStep(str(out / f"dovetail_marker_1-{slope:g}.step"))
    box = bounds(solid)
    assert (box.xlen, box.ylen, box.zlen) == approx(SIZE)
    assert box.zmin == approx(0, abs=1e-6)
    assert _taper(bounds(solid.faces(">Z")).xlen) == approx(slope)

    vertices = stl_vertices(out / f"dovetail_marker_1-{slope:g}.stl")
    low = [min(axis) for axis in zip(*vertices, strict=True)]
    high = [max(axis) for axis in zip(*vertices, strict=True)]
    assert [b - a for a, b in zip(low, high, strict=True)] == approx(SIZE)
    assert low[2] == approx(0, abs=1e-6)
    top = [x for x, _, z in vertices if z == approx(high[2])]
    assert _taper(max(top) - min(top)) == approx(slope, rel=1e-4)


def _check_layout(part: Workplane, slopes: list[float]) -> None:
    solids = shape_of(part).Solids()
    assert len(solids) == len(slopes)
    for index, (solid, slope) in enumerate(zip(solids, slopes, strict=True)):
        box = solid.BoundingBox()
        corner = (index % 2 * SPACING[0], index // 2 * SPACING[1], 0)
        assert (box.xmin, box.ymin, box.zmin) == approx(corner, abs=1e-4)
        assert (box.xlen, box.ylen, box.zlen) == approx(SIZE)
        _check_same_shape(solid.translate((-corner[0], -corner[1], 0)), slope)


def _check_same_shape(solid: Shape, slope: float) -> None:
    single = shape_of(dovetail_marker(slope))
    assert solid.isValid()
    assert solid.Volume() == approx(single.Volume(), rel=1e-6)
    assert len(solid.Faces()) == len(single.Faces())
    assert solid.cut(single).Volume() == approx(0, abs=1e-3)
    assert single.cut(solid).Volume() == approx(0, abs=1e-3)


def test_marker_size_and_position() -> None:
    box = bounds(dovetail_marker(8))
    assert (box.xlen, box.ylen, box.zlen) == approx(SIZE)
    assert box.zmin == approx(0, abs=1e-6)


@mark.parametrize("slope", [5, 6, 7, 8])
def test_taper_matches_slope(slope: float) -> None:
    top = bounds(dovetail_marker(slope, label=False).faces(">Z"))
    assert top.xmin == approx((WIDTH * INCH - top.xlen) / 2)
    assert _taper(top.xlen) == approx(slope)


def test_label_reads_with_the_base_at_the_top() -> None:
    one, *dots, seven = _engraving(7)
    assert len(dots) == 2
    assert max(dot.Volume() for dot in dots) < min(one.Volume(), seven.Volume())
    assert seven.BoundingBox().xlen > one.BoundingBox().xlen
    assert seven.Center().z < seven.BoundingBox().center.z


def test_label_is_a_sixteenth_deep() -> None:
    for shape in _engraving(8):
        box = shape.BoundingBox()
        assert (box.ymin, box.ymax) == approx((0, 1 / 16 * INCH), abs=1e-5)


def test_label_starts_with_one() -> None:
    first, _, _, *ones = _engraving(11)
    assert [one.Volume() for one in ones] == approx([first.Volume()] * 2)


def test_label_differs_by_slope() -> None:
    volumes = {
        round(sum(shape.Volume() for shape in _engraving(slope)), 2) for slope in (5, 6, 7, 8)
    }
    assert len(volumes) == 4
    assert min(volumes) > 0


@mark.parametrize("slope", [3, 5.5, 10.5, 12, 100])
def test_label_that_fits_is_accepted(slope: float) -> None:
    assert _engraving(slope)


@mark.parametrize("slope", [3.25, 6.25, 12.25, 100.5])
def test_label_too_wide_is_rejected(slope: float) -> None:
    with raises(ValueError, match=f"1:{slope:g} does not fit"):
        dovetail_marker(slope)


@mark.parametrize("slope", [0, -8, float("inf"), float("-inf"), float("nan")])
def test_slope_must_be_finite_and_above_zero(slope: float) -> None:
    with raises(ValueError, match="use a finite number above zero"):
        dovetail_marker(slope)


def test_too_steep_slope_is_rejected() -> None:
    with raises(ValueError, match="1:2 is too steep"):
        dovetail_marker(2)


def test_missing_font_is_reported(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        "dtaw_jigs.dovetail_markers.dovetail_marker.LABEL_FONT", tmp_path / "missing.ttf"
    )
    with raises(FileNotFoundError, match=r"put missing\.ttf in"):
        dovetail_marker(8)


@mark.parametrize("slopes", [[8], [5, 6, 7, 8], [8, 5, 7.5], [7, 7]])
def test_markers_together_are_the_single_ones_in_rows_of_two(slopes: list[float]) -> None:
    _check_layout(dovetail_markers(slopes), slopes)


def test_markers_together_fit_a_small_plate_with_gaps_for_brims() -> None:
    markers = dovetail_markers([5, 6, 7, 8])
    box = bounds(markers)
    assert (box.xlen, box.ylen, box.zlen) == approx((73.66, 86.36, 50.8))
    assert box.zmin == approx(0, abs=1e-6)
    solids = shape_of(markers).Solids()
    gaps = [one.distance(other) for one, other in combinations(solids, 2)]
    assert min(gaps) == approx(10.16)


def test_markers_together_reject_a_bad_slope() -> None:
    with raises(ValueError, match="1:2 is too steep"):
        dovetail_markers([5, 6, 7, 2])


def test_command_runs_the_app() -> None:
    (command,) = entry_points(group="console_scripts", name="dovetail-marker")
    assert command.load() is app


def test_main_writes_every_slope(tmp_path: Path) -> None:
    out = tmp_path / "new" / "folder"
    result = CliRunner().invoke(app, ["5", "7.5", "--out", str(out)])
    assert result.exit_code == 0
    names = [
        f"dovetail_marker_1-{slope}.{kind}" for slope in ("5", "7.5") for kind in ("step", "stl")
    ]
    assert result.output.splitlines() == [str(out / name) for name in names]
    assert sorted(path.name for path in out.iterdir()) == names
    _check_files(out, 5)
    _check_files(out, 7.5)


def test_main_writes_the_markers_together(tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ["7", "5", "6", "--together", "--out", str(tmp_path)])
    assert result.exit_code == 0
    step, stl = tmp_path / "dovetail_markers.step", tmp_path / "dovetail_markers.stl"
    assert result.output.splitlines() == [str(step), str(stl)]
    assert sorted(tmp_path.iterdir()) == [step, stl]
    _check_layout(importStep(str(step)), [7, 5, 6])

    vertices = stl_vertices(stl)
    for index, slope in enumerate((7, 5, 6)):
        left, front = index % 2 * SPACING[0], index // 2 * SPACING[1]
        marker = [
            (x - left, y - front, z)
            for x, y, z in vertices
            if -5 < x - left < SIZE[0] + 5 and -5 < y - front < SIZE[1] + 5
        ]
        assert [min(axis) for axis in zip(*marker, strict=True)] == approx([0, 0, 0], abs=1e-4)
        assert [max(axis) for axis in zip(*marker, strict=True)] == approx(SIZE, abs=1e-4)
        top = [x for x, _, z in marker if z == approx(SIZE[2])]
        assert _taper(max(top) - min(top)) == approx(slope, rel=1e-4)


def test_main_writes_to_the_current_folder(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(app, ["8"])
    names = ["dovetail_marker_1-8.step", "dovetail_marker_1-8.stl"]
    assert result.output.splitlines() == names
    assert sorted(path.name for path in tmp_path.iterdir()) == names


def test_main_reports_an_old_file_it_cannot_replace(tmp_path: Path) -> None:
    old = tmp_path / "dovetail_marker_1-8.step"
    old.write_text("old")
    old.chmod(0o444)
    result = CliRunner().invoke(app, ["8", "--out", str(tmp_path)])
    assert result.exit_code == 1
    assert result.output == f"Error: Could not write {old}\n"


def test_main_reports_a_missing_font(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        "dtaw_jigs.dovetail_markers.dovetail_marker.LABEL_FONT", tmp_path / "missing.ttf"
    )
    result = CliRunner().invoke(app, ["8", "--out", str(tmp_path)])
    assert result.exit_code == 1
    assert result.output == f"Error: Label font not found: put missing.ttf in {tmp_path}\n"


@mark.parametrize(
    ("bad", "message"),
    [
        ("2", "too steep"),
        ("3.25", "does not fit"),
        ("0", "above zero"),
        ("-8", "1:-8 is not a slope"),
        ("nan", "above zero"),
    ],
)
@mark.parametrize("options", [[], ["--together"]], ids=["single", "together"])
def test_main_writes_nothing_when_a_slope_is_bad(
    tmp_path: Path, bad: str, message: str, options: list[str]
) -> None:
    out = tmp_path / "out"
    result = CliRunner().invoke(app, ["8", bad, *options, "--out", str(out)])
    assert result.exit_code == 2
    (line,) = result.output.splitlines()
    assert line.startswith("Error: ")
    assert message in line
    assert not out.exists()


@mark.parametrize("arguments", [[], ["eight"], ["8", "--nout"]])
def test_main_rejects_a_command_it_cannot_read(
    monkeypatch: MonkeyPatch, tmp_path: Path, arguments: list[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(app, arguments)
    assert result.exit_code == 2
    assert result.output.splitlines()[-1].startswith("Error: ")
    assert not list(tmp_path.iterdir())
