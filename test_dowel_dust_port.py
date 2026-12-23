"""Tests for the dowel maker dust port, with its sizes in millimeters."""

from collections.abc import Callable
from pathlib import Path
from runpy import run_path

from cadquery import Face
from cadquery import Workplane
from cadquery.occ_impl.importers import importStep
from pytest import CaptureFixture
from pytest import FixtureRequest
from pytest import MonkeyPatch
from pytest import approx
from pytest import fixture
from pytest import mark
from pytest import raises

from dowel_dust_port import dust_port
from dowel_dust_port import main
from dowel_dust_port import socket_test_piece
from part_measurement import Point
from part_measurement import bounds
from part_measurement import material_along
from part_measurement import shape_of
from part_measurement import stl_vertices

PORT_LOW = (-59.9, -69.85, 0)
PORT_HIGH = (59.9, 0, 110)
PORT_VOLUME = 88485.75

SOCKET_LOW = (-22, -61.15, 0)
SOCKET_HIGH = (22, -17.15, 44)
SOCKET_VOLUME = 16489.996

TUBE_AXIS = -39.15
WIDEST = -42.05


@fixture(scope="module")
def port() -> Workplane:
    return dust_port()


@fixture(scope="module")
def socket() -> Workplane:
    return socket_test_piece()


@fixture(params=["port", "socket"])
def with_socket(request: FixtureRequest) -> Workplane:
    part = request.getfixturevalue(request.param)
    assert isinstance(part, Workplane)
    return part


def _for_hose(tmp_path: Path, diameter: float, function: str) -> Workplane:
    """Build a part from a copy of the script edited for another hose."""
    source = Path(__file__).with_name("dowel_dust_port.py")
    text = source.read_text(encoding="utf-8")
    assert text.count("HOSE_OD: float = 28.8 ") == 1
    script = tmp_path / source.name
    script.write_text(
        text.replace("HOSE_OD: float = 28.8 ", f"HOSE_OD: float = {diameter} "), encoding="utf-8"
    )
    build: Callable[[], Workplane] = run_path(str(script))[function]
    return build()


def _across(port: Workplane, y: float, z: float) -> list[float]:
    return material_along(port, (-100, y, z), (100, y, z))


def _top_to_bottom(port: Workplane, x: float, z: float) -> list[float]:
    return material_along(port, (x, -100, z), (x, 100, z))


def _bore(port: Workplane, z: float) -> float:
    _, left, right, _ = _across(port, TUBE_AXIS, z)
    assert left == approx(-right)
    return right - left


def _straight_line(port: Workplane, low: float, high: float, z: float) -> float:
    """Return the bore at a height, carried on from the bores at two others."""
    start = _bore(port, low)
    return start + (_bore(port, high) - start) * (z - low) / (high - low)


def _check_solid(part: Workplane, low: Point, high: Point, volume: float) -> None:
    shape = shape_of(part)
    assert shape.isValid()
    assert len(shape.Solids()) == 1
    assert shape.Volume() == approx(volume, abs=0.1)
    box = bounds(part)
    assert (box.xmin, box.ymin, box.zmin) == approx(low, abs=1e-4)
    assert (box.xmax, box.ymax, box.zmax) == approx(high, abs=1e-4)


def _check_socket(part: Workplane, entry: float, end: float, throat: float) -> None:
    """Check the taper, and the 45 degree step that reaches the throat at 40 deep."""
    assert _straight_line(part, 3, 37, 0) == approx(entry)
    assert _straight_line(part, 3, 37, 38) == approx(end)
    assert _straight_line(part, 38.5, 39.5, 38) == approx(end)
    assert _straight_line(part, 38.5, 39.5, 40) == approx(throat)


def test_port_is_one_valid_solid_of_the_right_size(port: Workplane) -> None:
    _check_solid(port, PORT_LOW, PORT_HIGH, PORT_VOLUME)


def test_test_socket_is_one_valid_solid_of_the_right_size(socket: Workplane) -> None:
    _check_solid(socket, SOCKET_LOW, SOCKET_HIGH, SOCKET_VOLUME)


def test_left_and_right_sides_match(port: Workplane) -> None:
    mirrored = port.mirror("YZ")
    assert shape_of(port.intersect(mirrored)).Volume() == approx(PORT_VOLUME, abs=0.1)


def test_hose_socket_narrows_to_a_step(with_socket: Workplane) -> None:
    _check_socket(with_socket, 31.2, 28.2, 24.2)


def test_socket_entry_is_chamfered_at_45_degrees(with_socket: Workplane) -> None:
    assert _straight_line(with_socket, 0.2, 0.6, 0) == approx(32.8)
    assert _straight_line(with_socket, 0.2, 0.6, 0.8) == approx(31.2)


def test_test_socket_has_a_foot_and_a_length_of_throat(socket: Workplane) -> None:
    assert _across(socket, TUBE_AXIS, 1.9)[-1] == approx(22)
    assert _across(socket, TUBE_AXIS, 2.1)[-1] == approx(18)
    assert _across(socket, TUBE_AXIS, 40.1) == approx([-18, -12.1, 12.1, 18])
    assert _across(socket, TUBE_AXIS, 43.9) == approx([-18, -12.1, 12.1, 18])


@mark.parametrize("function", ["dust_port", "socket_test_piece"])
def test_socket_follows_the_hose_size(tmp_path: Path, function: str) -> None:
    part = _for_hose(tmp_path, 32, function)
    for z, bore in ((3, 34.4 - 3 * 3 / 38), (37, 34.4 - 3 * 37 / 38), (39, 29.4)):
        outer_left, left, right, outer_right = _across(part, -37.55, z)
        assert right - left == approx(bore)
    assert (outer_left, outer_right) == approx((-19.6, 19.6))


def test_widest_hose_that_clears_the_bolt_is_accepted(tmp_path: Path) -> None:
    assert shape_of(_for_hose(tmp_path, 35.6, "dust_port")).isValid()


def test_hose_that_would_hit_the_bolt_is_rejected(tmp_path: Path) -> None:
    with raises(ValueError, match=r"HOSE_OD 35\.7 is too big: .* mounting bolt"):
        _for_hose(tmp_path, 35.7, "dust_port")


def test_mouth_opening(port: Workplane) -> None:
    (rim,) = port.faces(">Z").vals()
    assert isinstance(rim, Face)
    (opening,) = rim.innerWires()
    box = opening.BoundingBox()
    assert (box.xlen, box.ylen) == approx((115, 38.1))
    radii = [edge.radius() for edge in opening.Edges() if edge.geomType() == "CIRCLE"]
    assert radii == approx([12.7] * 4)


@mark.parametrize(
    ("start", "end", "expected"),
    [
        ((-100, -3, 30), (100, -3, 30), [-50, -39.3, -30.7, -14, 14, 30.7, 39.3, 50]),
        ((35, -3, -10), (35, -3, 200), [0, 11, 49, 60]),
        ((47, -3, -10), (47, -3, 200), [0, 60]),
        ((47, -100, 30), (47, 100, 30), [-6, 0]),
    ],
    ids=["slot width and spacing", "slot height", "flange height", "flange thickness"],
)
def test_flanges_and_slots(
    port: Workplane, start: Point, end: Point, expected: list[float]
) -> None:
    assert material_along(port, start, end) == approx(expected, abs=1e-5)


def test_side_walls_and_their_fillets(port: Workplane) -> None:
    assert _across(port, -15, 20) == approx([-18, -14, 14, 18])
    assert _across(port, -7, 20) == approx([-20, -14, 14, 20])


def test_side_walls_are_swept_away_above_the_flange(port: Workplane) -> None:
    assert len(_across(port, -20, 64)) == 4
    assert _across(port, -20, 65) == []


@mark.parametrize(("z", "outside"), [(75, 38.94583), (100, 53.91429)])
def test_funnel_sides_are_one_straight_line(port: Workplane, z: float, outside: float) -> None:
    left, *_, right = _across(port, WIDEST, z)
    assert (left, right) == approx((-outside, outside), abs=1e-4)


@mark.parametrize(("z", "top"), [(80, -57.15), (87.5, -59.00987), (95, -63.5), (109.99, -69.85)])
def test_funnel_top_flares_up(port: Workplane, z: float, top: float) -> None:
    expected = [top, top + 2.4, -29.35, -26.95]
    assert _top_to_bottom(port, 0, z) == approx(expected, abs=1e-3)


@mark.parametrize(
    ("options", "name", "low", "high", "volume"),
    [
        ([], "dowel_dust_port", PORT_LOW, PORT_HIGH, PORT_VOLUME),
        (
            ["--test-socket"],
            "dowel_dust_port_test_socket",
            SOCKET_LOW,
            SOCKET_HIGH,
            SOCKET_VOLUME,
        ),
    ],
    ids=["port", "test socket"],
)
def test_main_writes_both_files(
    monkeypatch: MonkeyPatch,
    capsys: CaptureFixture[str],
    tmp_path: Path,
    options: list[str],
    name: str,
    low: Point,
    high: Point,
    volume: float,
) -> None:
    out = tmp_path / "new" / "folder"
    monkeypatch.setattr("sys.argv", ["dowel_dust_port.py", *options, "--out", str(out)])
    main()
    step = out / f"{name}.step"
    stl = out / f"{name}.stl"
    assert capsys.readouterr().out.splitlines() == [str(step), str(stl)]
    assert set(out.iterdir()) == {step, stl}

    _check_solid(importStep(str(step)), low, high, volume)
    axes = list(zip(*stl_vertices(stl), strict=True))
    assert [min(axis) for axis in axes] == approx(low, abs=0.01)
    assert [max(axis) for axis in axes] == approx(high, abs=0.01)


def test_main_writes_nothing_when_the_tube_would_hit_the_bolt(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str], tmp_path: Path
) -> None:
    out = tmp_path / "out"
    monkeypatch.setattr("dowel_dust_port.TUBE_OD", 43.2)
    monkeypatch.setattr("sys.argv", ["dowel_dust_port.py", "--out", str(out)])
    with raises(SystemExit, match="2"):
        main()
    *_, message = capsys.readouterr().err.splitlines()
    assert message.startswith("dowel_dust_port.py: error: HOSE_OD ")
    assert message.endswith("the tube would hit the dowel maker's mounting bolt")
    assert not out.exists()


def test_main_writes_to_the_current_folder(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["dowel_dust_port.py"])
    main()
    names = {path.name for path in tmp_path.iterdir()}
    assert names == {"dowel_dust_port.step", "dowel_dust_port.stl"}


@mark.parametrize("kind", ["step", "stl"])
def test_main_reports_an_old_file_it_cannot_replace(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str], tmp_path: Path, kind: str
) -> None:
    old = tmp_path / f"dowel_dust_port.{kind}"
    old.write_text("old")
    old.chmod(0o444)
    monkeypatch.setattr("sys.argv", ["dowel_dust_port.py", "--out", str(tmp_path)])
    with raises(SystemExit, match="1"):
        main()
    captured = capsys.readouterr()
    assert captured.err == f"dowel_dust_port.py: error: Could not write {old}\n"
    assert captured.out == ""
    assert old.read_text() == "old"


def test_main_reports_an_out_that_is_a_file(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str], tmp_path: Path
) -> None:
    out = tmp_path / "file"
    out.touch()
    monkeypatch.setattr("sys.argv", ["dowel_dust_port.py", "--out", str(out)])
    with raises(SystemExit, match="1"):
        main()
    assert str(out) in capsys.readouterr().err
