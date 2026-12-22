"""Tests for the dovetail marking jig."""

from pathlib import Path
from struct import iter_unpack

from cadquery import BoundBox
from cadquery import Shape
from cadquery import Workplane
from cadquery.occ_impl.importers import importStep
from pytest import CaptureFixture
from pytest import MonkeyPatch
from pytest import approx
from pytest import mark
from pytest import raises

from dovetail_jig import HEIGHT
from dovetail_jig import INCH
from dovetail_jig import THICKNESS
from dovetail_jig import WIDTH
from dovetail_jig import dovetail_jig
from dovetail_jig import export_jig
from dovetail_jig import main

SIZE = (1.25 * INCH, 1.5 * INCH, 2 * INCH)


def _shape(part: Workplane) -> Shape:
    shape = part.val()
    assert isinstance(shape, Shape)
    return shape


def _bounds(part: Workplane) -> BoundBox:
    return _shape(part).BoundingBox()


def _taper(top_width: float) -> float:
    return (HEIGHT - THICKNESS) * INCH / ((WIDTH * INCH - top_width) / 2)


def _engraving(slope: float) -> list[Shape]:
    removed = dovetail_jig(slope, label=False).cut(dovetail_jig(slope))
    shapes = [shape for shape in removed.solids().vals() if isinstance(shape, Shape)]
    return sorted(shapes, key=lambda shape: -shape.BoundingBox().center.x)


def _stl_vertices(path: Path) -> list[tuple[float, float, float]]:
    return [
        corner
        for facet in iter_unpack("<12x9f2x", path.read_bytes()[84:])
        for corner in (facet[0:3], facet[3:6], facet[6:9])
    ]


def _check_files(out: Path, slope: float) -> None:
    solid = importStep(str(out / f"dovetail_jig_1-{slope:g}.step"))
    box = _bounds(solid)
    assert (box.xlen, box.ylen, box.zlen) == approx(SIZE)
    assert box.zmin == approx(0, abs=1e-6)
    assert _taper(_bounds(solid.faces(">Z")).xlen) == approx(slope)

    vertices = _stl_vertices(out / f"dovetail_jig_1-{slope:g}.stl")
    low = [min(axis) for axis in zip(*vertices, strict=True)]
    high = [max(axis) for axis in zip(*vertices, strict=True)]
    assert [b - a for a, b in zip(low, high, strict=True)] == approx(SIZE)
    assert low[2] == approx(0, abs=1e-6)
    top = [x for x, _, z in vertices if z == approx(high[2])]
    assert _taper(max(top) - min(top)) == approx(slope, rel=1e-4)


def test_jig_size_and_position() -> None:
    box = _bounds(dovetail_jig(8))
    assert (box.xlen, box.ylen, box.zlen) == approx(SIZE)
    assert box.zmin == approx(0, abs=1e-6)


@mark.parametrize("slope", [5, 6, 7, 8])
def test_taper_matches_slope(slope: float) -> None:
    top = _bounds(dovetail_jig(slope, label=False).faces(">Z"))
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
        dovetail_jig(slope)


@mark.parametrize("slope", [0, -8, float("inf"), float("-inf"), float("nan")])
def test_slope_must_be_finite_and_above_zero(slope: float) -> None:
    with raises(ValueError, match="use a finite number above zero"):
        dovetail_jig(slope)


def test_too_steep_slope_is_rejected() -> None:
    with raises(ValueError, match="1:2 is too steep"):
        dovetail_jig(2)


def test_missing_font_is_reported(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("dovetail_jig.LABEL_FONT", tmp_path / "missing.ttf")
    with raises(FileNotFoundError, match="put missing.ttf in"):
        dovetail_jig(8)


def test_exported_files_match_the_jig(tmp_path: Path) -> None:
    paths = export_jig(dovetail_jig(8), 8, tmp_path)
    assert [path.name for path in paths] == ["dovetail_jig_1-8.step", "dovetail_jig_1-8.stl"]
    assert set(tmp_path.iterdir()) == set(paths)
    _check_files(tmp_path, 8)


def test_export_to_a_missing_folder_is_reported(tmp_path: Path) -> None:
    with raises(OSError, match="Could not write .*dovetail_jig_1-8.step"):
        export_jig(dovetail_jig(8), 8, tmp_path / "missing")


@mark.parametrize("kind", ["step", "stl"])
def test_main_reports_an_old_file_it_cannot_replace(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str], tmp_path: Path, kind: str
) -> None:
    old = tmp_path / f"dovetail_jig_1-8.{kind}"
    old.write_text("old")
    old.chmod(0o444)
    monkeypatch.setattr("sys.argv", ["dovetail_jig.py", "8", "--out", str(tmp_path)])
    with raises(SystemExit, match="1"):
        main()
    captured = capsys.readouterr()
    assert f"error: Could not write {old}" in captured.err
    assert str(tmp_path) not in captured.out
    assert old.read_text() == "old"


def test_main_reports_an_out_that_is_a_file(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str], tmp_path: Path
) -> None:
    out = tmp_path / "file"
    out.touch()
    monkeypatch.setattr("sys.argv", ["dovetail_jig.py", "8", "--out", str(out)])
    with raises(SystemExit, match="1"):
        main()
    assert str(out) in capsys.readouterr().err


def test_main_reports_a_missing_font(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setattr("dovetail_jig.LABEL_FONT", tmp_path / "missing.ttf")
    monkeypatch.setattr("sys.argv", ["dovetail_jig.py", "8", "--out", str(tmp_path)])
    with raises(SystemExit, match="1"):
        main()
    assert "put missing.ttf in" in capsys.readouterr().err


def test_main_writes_every_slope(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str], tmp_path: Path
) -> None:
    out = tmp_path / "new" / "folder"
    monkeypatch.setattr("sys.argv", ["dovetail_jig.py", "5", "7.5", "--out", str(out)])
    main()
    names = [f"dovetail_jig_1-{slope}.{kind}" for slope in ("5", "7.5") for kind in ("step", "stl")]
    assert capsys.readouterr().out.splitlines() == [str(out / name) for name in names]
    assert sorted(path.name for path in out.iterdir()) == names
    _check_files(out, 5)
    _check_files(out, 7.5)


@mark.parametrize(
    ("bad", "message"),
    [("2", "too steep"), ("3.25", "does not fit"), ("0", "above zero"), ("nan", "above zero")],
)
def test_main_writes_nothing_when_a_slope_is_bad(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str], tmp_path: Path, bad: str, message: str
) -> None:
    out = tmp_path / "out"
    monkeypatch.setattr("sys.argv", ["dovetail_jig.py", "8", bad, "--out", str(out)])
    with raises(SystemExit, match="2"):
        main()
    assert message in capsys.readouterr().err
    assert not out.exists()
