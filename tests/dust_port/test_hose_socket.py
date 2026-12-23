"""Tests for the dust port's hose socket, with its sizes in millimeters."""

from collections.abc import Callable
from pathlib import Path

from cadquery import Workplane
from pytest import MonkeyPatch
from pytest import approx
from pytest import fixture

from dtaw_jigs.dust_port.hose_socket import hollow_socket
from dtaw_jigs.dust_port.hose_socket import socket_test_piece
from dtaw_jigs.dust_port.hose_socket import tube
from tests.dust_port.hose_change import module_for_hose
from tests.part_measurement import check_solid
from tests.part_measurement import material_across

TUBE_AXIS = -39.15


@fixture(scope="module")
def socket() -> Workplane:
    return socket_test_piece()


def _bore(part: Workplane, z: float) -> float:
    _, left, right, _ = material_across(part, TUBE_AXIS, z)
    assert left == approx(-right)
    return right - left


def _straight_line(part: Workplane, low: float, high: float, z: float) -> float:
    """Return the bore at a height, carried on from the bores at two others."""
    start = _bore(part, low)
    return start + (_bore(part, high) - start) * (z - low) / (high - low)


def test_test_socket_is_one_valid_solid_of_the_right_size(socket: Workplane) -> None:
    check_solid(socket, (-22, -61.15, 0), (22, -17.15, 44), 16489.996)


def test_hose_socket_narrows_to_a_45_degree_step(socket: Workplane) -> None:
    assert _straight_line(socket, 3, 37, 0) == approx(31.2)
    assert _straight_line(socket, 3, 37, 38) == approx(28.2)
    assert _straight_line(socket, 38.5, 39.5, 38) == approx(28.2)
    assert _straight_line(socket, 38.5, 39.5, 40) == approx(24.2)


def test_entry_is_chamfered_at_45_degrees(socket: Workplane) -> None:
    assert _straight_line(socket, 0.2, 0.6, 0) == approx(32.8)
    assert _straight_line(socket, 0.2, 0.6, 0.8) == approx(31.2)


def test_test_socket_has_a_foot_and_a_length_of_throat(socket: Workplane) -> None:
    assert material_across(socket, TUBE_AXIS, 1.9)[-1] == approx(22)
    assert material_across(socket, TUBE_AXIS, 2.1)[-1] == approx(18)
    assert material_across(socket, TUBE_AXIS, 40.1) == approx([-18, -12.1, 12.1, 18])
    assert material_across(socket, TUBE_AXIS, 43.9) == approx([-18, -12.1, 12.1, 18])


def test_socket_leaves_the_body_above_it_solid() -> None:
    body = hollow_socket(tube(50, 36))
    assert _bore(body, 39) == approx(26.2)
    assert material_across(body, TUBE_AXIS, 41) == approx([-18, 18])


def test_socket_follows_the_hose_size(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    module = module_for_hose(monkeypatch, tmp_path, 32, "dtaw_jigs.dust_port.hose_socket")
    build: Callable[[], Workplane] = module.socket_test_piece
    part = build()
    for z, bore in ((3, 34.4 - 3 * 3 / 38), (37, 34.4 - 3 * 37 / 38), (39, 29.4)):
        outer_left, left, right, outer_right = material_across(part, -37.55, z)
        assert right - left == approx(bore)
        assert (outer_left, outer_right) == approx((-19.6, 19.6))
