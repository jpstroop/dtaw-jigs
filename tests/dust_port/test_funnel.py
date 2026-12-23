"""Tests for the dust port's funnel, with its sizes in millimeters."""

from cadquery import Workplane
from pytest import approx
from pytest import fixture
from pytest import mark

from dtaw_jigs.dust_port.funnel import funnel
from dtaw_jigs.dust_port.funnel import half_width
from tests.part_measurement import bounds
from tests.part_measurement import material_across
from tests.part_measurement import material_along
from tests.part_measurement import shape_of


@fixture(scope="module")
def outside() -> Workplane:
    return funnel(0, 18)


@fixture(scope="module")
def hollow() -> Workplane:
    return funnel(2.4, 12.1)


def _top_to_bottom(part: Workplane, z: float) -> list[float]:
    return material_along(part, (0, -100, z), (0, 100, z))


def test_outside_and_hollow_are_valid_solids(outside: Workplane, hollow: Workplane) -> None:
    for part in (outside, hollow):
        assert shape_of(part).isValid()
        assert len(shape_of(part).Solids()) == 1


def test_hollow_starts_at_the_throat(hollow: Workplane) -> None:
    start = bounds(hollow.faces("<Z"))
    assert (start.xlen, start.ylen, start.zmin) == approx((24.2, 24.2, 40))


def test_mouth_opening(hollow: Workplane) -> None:
    mouth = hollow.faces(">Z")
    box = bounds(mouth)
    assert (box.xlen, box.ylen, box.zmin) == approx((115, 38.1, 110))
    radii = [edge.radius() for edge in shape_of(mouth).Edges() if edge.geomType() == "CIRCLE"]
    assert radii == approx([12.7] * 4)


@mark.parametrize(("z", "expected"), [(0, 18), (40, 18), (75, 38.95), (100, 53.91429), (110, 59.9)])
def test_half_width_is_the_tube_then_one_straight_line(z: float, expected: float) -> None:
    assert half_width(z) == approx(expected, abs=1e-4)


@mark.parametrize(("z", "widest"), [(75, -41.6875), (100, -42.05)])
def test_sides_follow_the_half_width(outside: Workplane, z: float, widest: float) -> None:
    expected = [-half_width(z), half_width(z)]
    assert material_across(outside, widest, z) == approx(expected, abs=1e-4)


@mark.parametrize(("z", "top"), [(80, -57.15), (87.5, -59.00987), (95, -63.5), (109.99, -69.85)])
def test_top_flares_up_and_bottom_is_flat(
    outside: Workplane, hollow: Workplane, z: float, top: float
) -> None:
    assert _top_to_bottom(outside, z) == approx([top, -26.95], abs=1e-3)
    assert _top_to_bottom(hollow, z) == approx([top + 2.4, -29.35], abs=1e-3)
