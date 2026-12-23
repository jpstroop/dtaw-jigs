"""Measuring parts and the files written from them, shared by the tests."""

from pathlib import Path
from struct import iter_unpack

from cadquery import BoundBox
from cadquery import Edge
from cadquery import Shape
from cadquery import Vector
from cadquery import Workplane
from pytest import approx

type Point = tuple[float, float, float]


def shape_of(part: Workplane) -> Shape:
    """Return the shape that a part holds."""
    shape = part.val()
    assert isinstance(shape, Shape)
    return shape


def bounds(part: Workplane) -> BoundBox:
    """Return the box around a part."""
    return shape_of(part).BoundingBox()


def check_solid(part: Workplane, low: Point, high: Point, volume: float) -> None:
    """Check that a part is one valid solid with a given volume, between two corners."""
    shape = shape_of(part)
    assert shape.isValid()
    assert len(shape.Solids()) == 1
    assert shape.Volume() == approx(volume, abs=0.1)
    box = bounds(part)
    assert (box.xmin, box.ymin, box.zmin) == approx(low, abs=1e-4)
    assert (box.xmax, box.ymax, box.zmax) == approx(high, abs=1e-4)


def material_along(part: Workplane, start: Point, end: Point) -> list[float]:
    """Return where a line parallel to an axis enters and leaves a part, in order.

    Args:
        part: The part to measure.
        start: One end of the line, outside the part.
        end: The other end, outside the part and further along the same axis.

    Returns:
        Positions along that axis, two for each stretch of material.
    """
    (axis,) = (i for i in range(3) if start[i] != end[i])
    inside = Edge.makeLine(Vector(*start), Vector(*end)).intersect(shape_of(part))
    return sorted(
        point.toTuple()[axis]
        for edge in inside.Edges()
        for point in (edge.startPoint(), edge.endPoint())
    )


def material_across(part: Workplane, y: float, z: float) -> list[float]:
    """Return where a line from left to right enters and leaves a part, in order."""
    return material_along(part, (-100, y, z), (100, y, z))


def stl_vertices(path: Path) -> list[Point]:
    """Return the corners of every triangle in a binary STL file."""
    return [
        corner
        for facet in iter_unpack("<12x9f2x", path.read_bytes()[84:])
        for corner in (facet[0:3], facet[3:6], facet[6:9])
    ]


__all__ = [
    "Point",
    "bounds",
    "check_solid",
    "material_across",
    "material_along",
    "shape_of",
    "stl_vertices",
]
