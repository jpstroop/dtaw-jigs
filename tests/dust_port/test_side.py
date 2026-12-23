"""Tests for the dust port's side walls and flanges, with their sizes in millimeters."""

from cadquery import Workplane
from pytest import approx
from pytest import fixture
from pytest import mark

from dtaw_jigs.dust_port.side import side
from tests.part_measurement import Point
from tests.part_measurement import check_solid
from tests.part_measurement import material_across
from tests.part_measurement import material_along


@fixture(scope="module")
def right() -> Workplane:
    return side()


def test_side_is_one_valid_solid_of_the_right_size(right: Workplane) -> None:
    check_solid(right, (14, -42.05, 0), (50, 0, 85.24199), 19834.55)


@mark.parametrize(
    ("start", "end", "expected"),
    [
        ((-100, -3, 30), (100, -3, 30), [14, 30.7, 39.3, 50]),
        ((35, -3, -10), (35, -3, 200), [0, 11, 49, 60]),
        ((47, -3, -10), (47, -3, 200), [0, 60]),
        ((47, -100, 30), (47, 100, 30), [-6, 0]),
    ],
    ids=["slot width and spacing", "slot height", "flange height", "flange thickness"],
)
def test_flange_and_slot(right: Workplane, start: Point, end: Point, expected: list[float]) -> None:
    assert material_along(right, start, end) == approx(expected, abs=1e-5)


def test_side_wall_and_its_fillet(right: Workplane) -> None:
    assert material_across(right, -15, 20) == approx([14, 18])
    assert material_across(right, -7, 20) == approx([14, 20])


def test_side_wall_is_swept_away_above_the_flange(right: Workplane) -> None:
    assert len(material_across(right, -20, 64)) == 2
    assert material_across(right, -20, 65) == []
