"""Tests for the dowel maker dust port, with its sizes in millimeters."""

from collections.abc import Callable
from importlib.metadata import entry_points
from pathlib import Path

from cadquery import Face
from cadquery import Workplane
from cadquery.occ_impl.importers import importStep
from pytest import MonkeyPatch
from pytest import approx
from pytest import fixture
from pytest import mark
from pytest import raises
from typer import Typer
from typer.testing import CliRunner

from dtaw_jigs.dust_port.dowel_dust_port import _check_bolt_clearance
from dtaw_jigs.dust_port.dowel_dust_port import app
from dtaw_jigs.dust_port.dowel_dust_port import dust_port
from tests.dust_port.hose_change import module_for_hose
from tests.part_measurement import Point
from tests.part_measurement import check_solid
from tests.part_measurement import material_across
from tests.part_measurement import material_along
from tests.part_measurement import shape_of
from tests.part_measurement import stl_vertices

PORT_LOW = (-59.9, -69.85, 0)
PORT_HIGH = (59.9, 0, 110)
PORT_VOLUME = 88485.75

SOCKET_LOW = (-22, -61.15, 0)
SOCKET_HIGH = (22, -17.15, 44)
SOCKET_VOLUME = 16489.996

TUBE_AXIS = -39.15


@fixture(scope="module")
def port() -> Workplane:
    return dust_port()


def test_port_is_one_valid_solid_of_the_right_size(port: Workplane) -> None:
    check_solid(port, PORT_LOW, PORT_HIGH, PORT_VOLUME)


def test_left_and_right_sides_match(port: Workplane) -> None:
    mirrored = port.mirror("YZ")
    assert shape_of(port.intersect(mirrored)).Volume() == approx(PORT_VOLUME, abs=0.1)


@mark.parametrize(
    ("z", "bore"),
    [(0.2, 32.4), (3, 31.2 - 3 * 3 / 38), (37, 31.2 - 3 * 37 / 38), (39, 26.2)],
    ids=["chamfer", "opening", "far end", "step"],
)
def test_hose_socket_is_open(port: Workplane, z: float, bore: float) -> None:
    expected = [-18, -bore / 2, bore / 2, 18]
    assert material_across(port, TUBE_AXIS, z) == approx(expected)


def test_mouth_is_open(port: Workplane) -> None:
    (rim,) = port.faces(">Z").vals()
    assert isinstance(rim, Face)
    (opening,) = rim.innerWires()
    box = opening.BoundingBox()
    assert (box.xlen, box.ylen) == approx((115, 38.1))


@mark.parametrize(("z", "top"), [(80, -57.15), (87.5, -59.00987), (95, -63.5), (109.99, -69.85)])
def test_funnel_has_an_even_wall(port: Workplane, z: float, top: float) -> None:
    expected = [top, top + 2.4, -29.35, -26.95]
    assert material_along(port, (0, -100, z), (0, 100, z)) == approx(expected, abs=1e-3)


def test_flanges_and_slots_are_on_both_sides(port: Workplane) -> None:
    expected = [-50, -39.3, -30.7, -14, 14, 30.7, 39.3, 50]
    assert material_across(port, -3, 30) == approx(expected, abs=1e-5)


def test_port_follows_the_hose_size(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    build: Callable[[], Workplane] = module_for_hose(
        monkeypatch, tmp_path, 32, "dtaw_jigs.dust_port.dowel_dust_port"
    ).dust_port
    bore = 34.4 - 3 * 3 / 38
    expected = [-19.6, -bore / 2, bore / 2, 19.6]
    assert material_across(build(), -37.55, 3) == approx(expected)


def test_tube_that_would_hit_the_bolt_is_rejected() -> None:
    with raises(ValueError, match=r"HOSE_OD 35\.7 is too big: .* mounting bolt"):
        _check_bolt_clearance(35.7, 42.9)


def test_widest_hose_that_clears_the_bolt_is_accepted(
    monkeypatch: MonkeyPatch, tmp_path: Path
) -> None:
    build: Callable[[], Workplane] = module_for_hose(
        monkeypatch, tmp_path, 35.6, "dtaw_jigs.dust_port.dowel_dust_port"
    ).dust_port
    assert shape_of(build()).isValid()


def test_command_runs_the_app() -> None:
    (command,) = entry_points(group="console_scripts", name="dust-port")
    assert command.load() is app


def test_main_writes_nothing_when_the_tube_would_hit_the_bolt(
    monkeypatch: MonkeyPatch, tmp_path: Path
) -> None:
    edited: Typer = module_for_hose(
        monkeypatch, tmp_path, 35.7, "dtaw_jigs.dust_port.dowel_dust_port"
    ).app
    out = tmp_path / "out"
    result = CliRunner().invoke(edited, ["--out", str(out)])
    assert result.exit_code == 2
    assert result.output == (
        "Error: HOSE_OD 35.7 is too big: the tube would hit the dowel maker's mounting bolt\n"
    )
    assert not out.exists()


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
    tmp_path: Path, options: list[str], name: str, low: Point, high: Point, volume: float
) -> None:
    out = tmp_path / "new" / "folder"
    result = CliRunner().invoke(app, [*options, "--out", str(out)])
    assert result.exit_code == 0
    step = out / f"{name}.step"
    stl = out / f"{name}.stl"
    assert result.output.splitlines() == [str(step), str(stl)]
    assert set(out.iterdir()) == {step, stl}

    check_solid(importStep(str(step)), low, high, volume)
    axes = list(zip(*stl_vertices(stl), strict=True))
    assert [min(axis) for axis in axes] == approx(low, abs=0.01)
    assert [max(axis) for axis in axes] == approx(high, abs=0.01)


def test_main_writes_to_the_current_folder(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(app, ["--test-socket"])
    names = ["dowel_dust_port_test_socket.step", "dowel_dust_port_test_socket.stl"]
    assert result.output.splitlines() == names
    assert sorted(path.name for path in tmp_path.iterdir()) == names


@mark.parametrize("kind", ["step", "stl"])
def test_main_reports_an_old_file_it_cannot_replace(tmp_path: Path, kind: str) -> None:
    old = tmp_path / f"dowel_dust_port.{kind}"
    old.write_text("old")
    old.chmod(0o444)
    result = CliRunner().invoke(app, ["--out", str(tmp_path)])
    assert result.exit_code == 1
    assert result.output == f"Error: Could not write {old}\n"
    assert old.read_text() == "old"
