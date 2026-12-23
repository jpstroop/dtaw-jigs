"""The hose socket of the dowel maker dust port, and the tube around it.

Sizes are in millimeters. To fit another hose, change HOSE_OD and print the test socket
first. Z runs up from the hose opening as printed, the board is at Y = 0, and the tube is
on its -Y side.
"""

from cadquery import Solid
from cadquery import Vector
from cadquery import Workplane

HOSE_OD: float = 28.8
"""Outside of the vacuum hose cuff, about 1 1⁄8″."""

HOOD_TOP: float = 57.15
"""Board to the outside of the port's level top, 2 1⁄4″."""

WALL: float = 2.4
"""Wall of the tube and the funnel: 6 perimeters at 0.4."""

SOCKET_DEPTH: float = 40.0
"""Hose opening to the end of the step that stops the cuff."""

SOCKET_CLEAR: float = 2.4
"""How much bigger than the cuff the opening is, as on an earlier port."""

SOCKET_GRIP: float = 0.6
"""How much smaller than the cuff the far end is."""

HOSE_WALL: float = 2.0
"""Wall of the cuff, estimated; the cuff butts against a step this deep."""

ENTRY_CHAMFER: float = 0.8

TEST_FOOT_HEIGHT: float = 2.0

TEST_FOOT_EDGE: float = 4.0
"""How far the foot of the test socket sticks out all around."""

TEST_THROAT: float = 4.0
"""Length of throat on the test socket."""

SOCKET_ENTRY: float = HOSE_OD + SOCKET_CLEAR
"""Inside diameter at the opening."""

SOCKET_END: float = HOSE_OD - SOCKET_GRIP
"""Inside diameter at the step."""

THROAT: float = SOCKET_END - 2 * HOSE_WALL
"""Inside diameter past the step."""

TUBE_OD: float = SOCKET_ENTRY + 2 * WALL

TUBE_RADIUS: float = TUBE_OD / 2

TUBE_AXIS: float = TUBE_RADIUS - HOOD_TOP
"""Y of the middle of the tube, which puts it level with the top of the funnel."""


def socket_test_piece() -> Workplane:
    """Build just the hose socket, on a small foot, to try on a hose.

    Returns:
        The socket in millimeters, with the hose end at Z = 0.
    """
    height = SOCKET_DEPTH + TEST_THROAT
    foot = tube(TEST_FOOT_HEIGHT, TUBE_OD + 2 * TEST_FOOT_EDGE)
    return hollow_socket(tube(height, TUBE_OD).union(foot)).cut(tube(height, THROAT))


def hollow_socket(body: Workplane) -> Workplane:
    """Cut the hose socket into a body that stands on the hose end.

    The cuff pushes in and the taper, about 2 degrees a side, grips it. The step that
    stops it is at 45 degrees, so that it prints cleanly. The cone for the entry
    chamfer is carried on past the chamfer until it is inside the hollow of the socket.

    Args:
        body: The body to cut, at least SOCKET_DEPTH tall.

    Returns:
        The body with the socket in it, down to THROAT across at SOCKET_DEPTH.
    """
    step = SOCKET_DEPTH - HOSE_WALL
    entry = SOCKET_ENTRY + 2 * ENTRY_CHAMFER
    run = 2 * ENTRY_CHAMFER
    return (
        body.cut(_cone(SOCKET_ENTRY, SOCKET_END, 0, step))
        .cut(_cone(entry, entry - 2 * run, 0, run))
        .cut(_cone(SOCKET_END, THROAT, step, SOCKET_DEPTH))
    )


def tube(height: float, diameter: float) -> Workplane:
    """Build a solid cylinder on the axis of the tube, standing on the hose end.

    Args:
        height: Height as printed.
        diameter: Outside diameter.

    Returns:
        The cylinder, with its foot at Z = 0.
    """
    return Workplane("XY", origin=(0, TUBE_AXIS, 0)).circle(diameter / 2).extrude(height)


def _cone(bottom_diameter: float, top_diameter: float, bottom: float, top: float) -> Workplane:
    """Build a cone on the axis of the tube, between two heights as printed."""
    return Workplane(
        Solid.makeCone(
            bottom_diameter / 2, top_diameter / 2, top - bottom, pnt=Vector(0, TUBE_AXIS, bottom)
        )
    )


__all__ = [
    "ENTRY_CHAMFER",
    "HOOD_TOP",
    "HOSE_OD",
    "HOSE_WALL",
    "SOCKET_CLEAR",
    "SOCKET_DEPTH",
    "SOCKET_END",
    "SOCKET_ENTRY",
    "SOCKET_GRIP",
    "TEST_FOOT_EDGE",
    "TEST_FOOT_HEIGHT",
    "TEST_THROAT",
    "THROAT",
    "TUBE_AXIS",
    "TUBE_OD",
    "TUBE_RADIUS",
    "WALL",
    "hollow_socket",
    "socket_test_piece",
    "tube",
]
