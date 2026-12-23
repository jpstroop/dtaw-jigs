"""The funnel of the dowel maker dust port, from the hose socket to the mouth.

Sizes are in millimeters. Z runs up from the hose opening to the mouth as printed, and X
runs across, with the middle at X = 0. The board is at Y = 0 and the funnel is on its -Y
side. "Top" and "bottom" mean top and bottom in use, so the top is the lowest Y.
"""

from collections.abc import Iterable
from math import cos
from math import pi
from math import sqrt

from cadquery import Edge
from cadquery import Face
from cadquery import Vector
from cadquery import Wire
from cadquery import Workplane
from cadquery.func import loft
from cadquery.func import solid

from dtaw_jigs.dust_port.hose_socket import HOOD_TOP
from dtaw_jigs.dust_port.hose_socket import SOCKET_DEPTH
from dtaw_jigs.dust_port.hose_socket import TUBE_AXIS
from dtaw_jigs.dust_port.hose_socket import TUBE_RADIUS
from dtaw_jigs.dust_port.hose_socket import WALL

MOUTH_WIDTH: float = 115.0
"""Inside; the blade holders span about 108."""

MOUTH_HEIGHT: float = 25.4
"""Inside, before the flare, 1″."""

FUNNEL_LENGTH: float = 70.0
"""Mouth to the end of the hose socket."""

FLARE_UP: float = 12.7
"""How much the top rises to the mouth, 1⁄2″."""

FLARE_LENGTH: float = 30.0
"""The top rises over this length, easing in and out."""

FLARE_STEPS: int = 12

SEWING_TOLERANCE: float = 1e-4

HEIGHT: float = SOCKET_DEPTH + FUNNEL_LENGTH
"""Hose opening to the mouth, as printed."""

FLARE_START: float = HEIGHT - FLARE_LENGTH

CORNER_RADIUS: float = MOUTH_HEIGHT / 2 + WALL
"""Outside; before the flare, the sides of the mouth are half round."""

FUNNEL_AXIS: float = CORNER_RADIUS - HOOD_TOP
"""Y of the centers of the corners before the flare."""


def funnel(inset: float, tube_radius: float) -> Workplane:
    """Build the funnel above the tube as a solid: its outside, or the hollow inside it.

    It is sewn together from its faces. The section goes from a circle, to two half
    circles joined by straight lines, to a rounded rectangle. Some of the straight
    sides start from a single point, which a plain loft can't do.

    Args:
        inset: Distance in from the outside: 0, or WALL for the hollow.
        tube_radius: Radius of the circle that the funnel starts from.

    Returns:
        The solid, from the end of the hose socket to the mouth.
    """
    corners = [_corner(HEIGHT, inset, side, end) for side in (-1, 1) for end in (-1, 1)]
    left_top, left_bottom, right_top, right_bottom = corners
    return Workplane(
        solid(
            _flat(_tube_arc(tube_radius, side, end) for side in (-1, 1) for end in (-1, 1)),
            *_funnel_side(inset, tube_radius, -1),
            *_funnel_side(inset, tube_radius, 1),
            *_funnel_top_or_bottom(inset, tube_radius, -1),
            *_funnel_top_or_bottom(inset, tube_radius, 1),
            _flat(
                [
                    *corners,
                    Edge.makeLine(left_top.startPoint(), left_bottom.startPoint()),
                    Edge.makeLine(right_top.startPoint(), right_bottom.startPoint()),
                    _across(HEIGHT, inset, -1),
                    _across(HEIGHT, inset, 1),
                ]
            ),
            tol=SEWING_TOLERANCE,
        )
    )


def half_width(z: float) -> float:
    """Return half the outside width at a height: the tube, then straight out to the mouth.

    Args:
        z: Height as printed.

    Returns:
        Distance from the middle to the outside.
    """
    mouth = MOUTH_WIDTH / 2 + WALL
    along = max(z - SOCKET_DEPTH, 0) / (HEIGHT - SOCKET_DEPTH)
    return TUBE_RADIUS + (mouth - TUBE_RADIUS) * along


def _rise(z: float) -> float:
    """Return how far the top has flared up at a height from FLARE_START up."""
    return FLARE_UP * (1 - cos(pi * (z - FLARE_START) / (HEIGHT - FLARE_START))) / 2


def _funnel_side(inset: float, tube_radius: float, side: int) -> list[Face]:
    """Build the two corners on one side of the funnel and the flat side between them.

    The top corner follows the flare, so its edge bounds the flat side too.
    """
    top = [_corner(z, inset, side, -1) for z in _flare_heights()]
    bottom_low = _corner(FLARE_START, inset, side, 1)
    bottom_high = _corner(HEIGHT, inset, side, 1)
    top_corner = loft(*top).Faces()[0]
    rising = [edge for edge in top_corner.Edges() if edge.BoundingBox().zlen > 1]
    return [
        Face.makeRuledSurface(_tube_arc(tube_radius, side, -1), top[0]),
        Face.makeRuledSurface(_tube_arc(tube_radius, side, 1), bottom_low),
        top_corner,
        Face.makeRuledSurface(bottom_low, bottom_high),
        _flat(
            [
                max(rising, key=lambda edge: side * edge.Center().x),
                Edge.makeLine(top[-1].startPoint(), bottom_high.startPoint()),
                Edge.makeLine(bottom_high.startPoint(), bottom_low.startPoint()),
            ]
        ),
    ]


def _funnel_top_or_bottom(inset: float, tube_radius: float, end: int) -> list[Face]:
    """Build the top (end=-1) or bottom (end=1) of the funnel, between its corners.

    It starts as a triangle from one point of the tube. From there to the mouth, the top
    follows the flare and the bottom is flat.
    """
    point = Vector(0, TUBE_AXIS + end * tube_radius, SOCKET_DEPTH)
    low = _across(FLARE_START, inset, end)
    left, right = low.startPoint(), low.endPoint()
    heights = _flare_heights() if end == -1 else [FLARE_START, HEIGHT]
    rows = [_across(z, inset, end) for z in heights]
    return [
        _flat([Edge.makeLine(point, left), low, Edge.makeLine(right, point)]),
        loft(*rows, ruled=end == 1).Faces()[0],
    ]


def _flare_heights() -> list[float]:
    """Return the heights of the sections that shape the flare."""
    step = (HEIGHT - FLARE_START) / FLARE_STEPS
    return [FLARE_START + step * i for i in range(FLARE_STEPS + 1)]


def _tube_arc(radius: float, side: int, end: int) -> Edge:
    """Build a quarter of the circle where the funnel meets the tube."""
    return _quarter_circle(Vector(0, TUBE_AXIS, SOCKET_DEPTH), radius, side, end)


def _corner(z: float, inset: float, side: int, end: int) -> Edge:
    """Build one rounded corner of the funnel's section, from FLARE_START up."""
    x = side * (half_width(z) - CORNER_RADIUS)
    y = FUNNEL_AXIS - (_rise(z) if end == -1 else 0)
    return _quarter_circle(Vector(x, y, z), CORNER_RADIUS - inset, side, end)


def _across(z: float, inset: float, end: int) -> Edge:
    """Build the straight line that joins the left and right corners of a section."""
    left, right = (_corner(z, inset, side, end) for side in (-1, 1))
    return Edge.makeLine(left.endPoint(), right.endPoint())


def _quarter_circle(center: Vector, radius: float, side: int, end: int) -> Edge:
    """Build a level arc from the left (side=-1) or right (1) to the top (end=-1) or bottom (1)."""
    diagonal = radius * sqrt(0.5)
    return Edge.makeThreePointArc(
        center + Vector(side * radius, 0, 0),
        center + Vector(side * diagonal, end * diagonal, 0),
        center + Vector(0, end * radius, 0),
    )


def _flat(edges: Iterable[Edge]) -> Face:
    """Build the flat face inside a closed loop of edges."""
    return Face.makeFromWires(Wire.assembleEdges(edges))


__all__ = [
    "CORNER_RADIUS",
    "FLARE_LENGTH",
    "FLARE_START",
    "FLARE_STEPS",
    "FLARE_UP",
    "FUNNEL_AXIS",
    "FUNNEL_LENGTH",
    "HEIGHT",
    "MOUTH_HEIGHT",
    "MOUTH_WIDTH",
    "SEWING_TOLERANCE",
    "funnel",
    "half_width",
]
