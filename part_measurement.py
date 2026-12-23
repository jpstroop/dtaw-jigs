"""Measuring parts and the files written from them, shared by the tests."""

from pathlib import Path
from struct import iter_unpack
from typing import TypeAlias

from cadquery import BoundBox
from cadquery import Edge
from cadquery import Shape
from cadquery import Vector
from cadquery import Workplane

Point: TypeAlias = tuple[float, float, float]


def shape_of(part: Workplane) -> Shape:
    """Return the shape that a part holds."""
    shape = part.val()
    assert isinstance(shape, Shape)
    return shape


def bounds(part: Workplane) -> BoundBox:
    """Return the box around a part."""
    return shape_of(part).BoundingBox()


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


def stl_vertices(path: Path) -> list[Point]:
    """Return the corners of every triangle in a binary STL file."""
    return [
        corner
        for facet in iter_unpack("<12x9f2x", path.read_bytes()[84:])
        for corner in (facet[0:3], facet[3:6], facet[6:9])
    ]


__all__ = ["Point", "bounds", "material_along", "shape_of", "stl_vertices"]
