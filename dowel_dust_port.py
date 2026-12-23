"""Dust collection port for the Veritas dowel maker.

    python dowel_dust_port.py                # writes dowel_dust_port.step and .stl
    python dowel_dust_port.py --test-socket  # just the hose socket, a short test print
    python dowel_dust_port.py --out DIR      # writes to DIR instead of the current folder

Sizes in this file and in the output files are in millimeters. To fit another hose,
change HOSE_OD and print the test socket first.

In use, the port is bolted to the board that the dowel maker sits on. The mouth faces
the cutter and the hose runs out the back. The funnel is level along the top, then
flares up to the mouth. Below it is an open tunnel between two side walls, with their
front corners swept away, so the cutter's cast foot sits inside.

The files come out ready to print: standing on the hose end at Z = 0, with the mouth
up. They shouldn't need supports. The steepest overhang is 45 degrees, at the step
where the hose stops, apart from the small rounded ends of the slots.

So in the code Z runs from the hose opening to the mouth and X runs across, with the
middle at X = 0. The board is at Y = 0 and the port is on its -Y side. "Top" and
"bottom" mean top and bottom in use, so the top is the lowest Y.

Needs Python 3.11 to 3.14 and CadQuery: pip install -r requirements.txt
"""

from argparse import ArgumentParser
from collections.abc import Iterable
from math import cos
from math import pi
from math import sqrt
from pathlib import Path

from cadquery import Edge
from cadquery import Face
from cadquery import Solid
from cadquery import Vector
from cadquery import Wire
from cadquery import Workplane
from cadquery.func import loft
from cadquery.func import solid

from part_export import exit_on_os_error
from part_export import export_part

HOOD_TOP: float = 57.15  # board to the outside of the level top, 2 1⁄4″
MOUTH_HEIGHT: float = 25.4  # inside, before the flare, 1″
BOLT_HEAD: float = 14.3  # top of the dowel maker's mounting bolt above the board; only checked
HOSE_OD: float = 28.8  # outside of the vacuum hose cuff, about 1 1⁄8″

SOCKET_DEPTH: float = 40.0  # including the step at the end
SOCKET_CLEAR: float = 2.4  # how much bigger than the cuff the opening is, as on an earlier port
SOCKET_GRIP: float = 0.6  # how much smaller than the cuff the far end is
HOSE_WALL: float = 2.0  # wall of the cuff, estimated; the cuff butts against a step this deep
ENTRY_CHAMFER: float = 0.8

MOUTH_WIDTH: float = 115.0  # inside; the blade holders span about 108
FUNNEL_LENGTH: float = 70.0  # mouth to the end of the hose socket
FLARE_UP: float = 12.7  # how much the top rises to the mouth, 1⁄2″
FLARE_LENGTH: float = 30.0  # the rise is over this length, easing in and out
FLARE_STEPS: int = 12
WALL: float = 2.4  # 6 perimeters at 0.4

WEB: float = 4.0  # thickness of the side walls
ARCH: float = 50.0  # the side walls sweep down to the board over this length behind the mouth
FLANGE_OUT: float = 32.0  # outer edge of the flange, measured out from the tube
FLANGE_THICKNESS: float = 6.0
FILLET: float = 3.0  # 45 degree fillet between a side wall and its flange
FILLET_OVERLAP: float = 1.0  # how far the fillet runs into both, for a clean join
SLOT_OUT: float = 17.0  # center of the slot, measured out from the tube
SLOT_WIDTH: float = 8.6  # clears a 5⁄16″ bolt
SLOT_LENGTH: float = 38.0  # centered on the flange

SOCKET_FOOT_HEIGHT: float = 2.0  # foot of the test socket
SOCKET_FOOT_EDGE: float = 4.0  # how far that foot sticks out all around
SOCKET_THROAT: float = 4.0  # length of throat on the test socket

SOCKET_ENTRY: float = HOSE_OD + SOCKET_CLEAR  # inside diameter at the opening
SOCKET_END: float = HOSE_OD - SOCKET_GRIP  # inside diameter at the step
THROAT: float = SOCKET_END - 2 * HOSE_WALL  # inside diameter past the step
TUBE_OD: float = SOCKET_ENTRY + 2 * WALL
TUBE_RADIUS: float = TUBE_OD / 2
HEIGHT: float = SOCKET_DEPTH + FUNNEL_LENGTH  # as printed
FLARE_START: float = HEIGHT - FLARE_LENGTH
FLANGE_TOP: float = HEIGHT - ARCH  # as printed
CORNER_RADIUS: float = MOUTH_HEIGHT / 2 + WALL  # outside; the sides of the mouth are half round
TUBE_AXIS: float = TUBE_RADIUS - HOOD_TOP  # puts the tube level with the top of the funnel
FUNNEL_AXIS: float = CORNER_RADIUS - HOOD_TOP  # centers of the corners before the flare

SEWING_TOLERANCE: float = 1e-4


def dust_port() -> Workplane:
    """Build the dust port.

    A tapered socket holds the hose. Above it, as printed, a funnel widens to the
    mouth, and a side wall on each side joins the funnel to a slotted flange.

    Returns:
        The port in millimeters, with the hose end at Z = 0 and the board at Y = 0.

    Raises:
        ValueError: If the tube is so wide that it would hit the mounting bolt.
    """
    if HOOD_TOP - TUBE_OD < BOLT_HEAD:
        raise ValueError(
            f"HOSE_OD {HOSE_OD:g} is too big: the tube would hit the dowel maker's mounting bolt"
        )
    right = _side()
    body = (
        _tube(SOCKET_DEPTH, TUBE_OD)
        .union(_funnel(0, TUBE_RADIUS))
        .union(right)
        .union(right.mirror("YZ"))
    )
    return _hollow_socket(body).cut(_funnel(WALL, THROAT / 2))


def socket_test_piece() -> Workplane:
    """Build just the hose socket, on a small foot, to try on a hose.

    Returns:
        The socket in millimeters, with the hose end at Z = 0.
    """
    height = SOCKET_DEPTH + SOCKET_THROAT
    foot = _tube(SOCKET_FOOT_HEIGHT, TUBE_OD + 2 * SOCKET_FOOT_EDGE)
    return _hollow_socket(_tube(height, TUBE_OD).union(foot)).cut(_tube(height, THROAT))


def _hollow_socket(body: Workplane) -> Workplane:
    """Cut the hose socket into a body that stands on the hose end.

    The cuff pushes in and the taper, about 2 degrees a side, grips it. The step that
    stops it is at 45 degrees, so that it prints cleanly. The cone for the entry
    chamfer is carried on past the chamfer until it is inside the hollow of the socket.
    """
    step = SOCKET_DEPTH - HOSE_WALL
    entry = SOCKET_ENTRY + 2 * ENTRY_CHAMFER
    run = 2 * ENTRY_CHAMFER
    return (
        body.cut(_cone(SOCKET_ENTRY, SOCKET_END, 0, step))
        .cut(_cone(entry, entry - 2 * run, 0, run))
        .cut(_cone(SOCKET_END, THROAT, step, SOCKET_DEPTH))
    )


def _tube(height: float, diameter: float) -> Workplane:
    """Build a solid cylinder on the axis of the tube, standing on the hose end."""
    return Workplane("XY", origin=(0, TUBE_AXIS, 0)).circle(diameter / 2).extrude(height)


def _cone(bottom_diameter: float, top_diameter: float, bottom: float, top: float) -> Workplane:
    """Build a cone on the axis of the tube, between two heights as printed."""
    return Workplane(
        Solid.makeCone(
            bottom_diameter / 2, top_diameter / 2, top - bottom, pnt=Vector(0, TUBE_AXIS, bottom)
        )
    )


def _half_width(z: float) -> float:
    """Return half the outside width at a height: the tube, then straight out to the mouth."""
    mouth = MOUTH_WIDTH / 2 + WALL
    along = max(z - SOCKET_DEPTH, 0) / (HEIGHT - SOCKET_DEPTH)
    return TUBE_RADIUS + (mouth - TUBE_RADIUS) * along


def _rise(z: float) -> float:
    """Return how far the top has flared up at a height from FLARE_START up."""
    return FLARE_UP * (1 - cos(pi * (z - FLARE_START) / (HEIGHT - FLARE_START))) / 2


def _funnel(inset: float, tube_radius: float) -> Workplane:
    """Build the funnel above the tube as a solid: its outside, or the hollow inside it.

    It is sewn together from its faces. The section goes from a circle, to two half
    circles joined by straight lines, to a rounded rectangle. Some of the straight
    sides start from a single point, which a plain loft can't do.

    Args:
        inset: Distance in from the outside: 0, or WALL for the hollow.
        tube_radius: Radius of the circle that the funnel starts from.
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
    x = side * (_half_width(z) - CORNER_RADIUS)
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


def _side() -> Workplane:
    """Build the right-hand side wall and its flange, with the slot."""
    slot = (
        Workplane("XZ", origin=(TUBE_RADIUS + SLOT_OUT, 0, FLANGE_TOP / 2))
        .slot2D(SLOT_LENGTH, SLOT_WIDTH, 90)
        .extrude(FLANGE_THICKNESS)
    )
    return _flange().union(_fillet()).union(_side_wall()).cut(slot)


def _flange() -> Workplane:
    """Build the right-hand flange, with its inner edge following the side wall."""
    inner = TUBE_RADIUS - WEB
    outer = TUBE_RADIUS + FLANGE_OUT
    return (
        Workplane("XZ")
        .polyline(
            [
                (inner, 0),
                (outer, 0),
                (outer, FLANGE_TOP),
                (_half_width(FLANGE_TOP) - WEB, FLANGE_TOP),
                (inner, SOCKET_DEPTH),
            ]
        )
        .close()
        .extrude(FLANGE_THICKNESS)
    )


def _fillet() -> Workplane:
    """Build the fillet between the side wall and the flange."""

    def section(z: float) -> Wire:
        wall = _half_width(z)
        inner = wall - FILLET_OVERLAP
        base = FILLET_OVERLAP - FLANGE_THICKNESS
        tip = -FLANGE_THICKNESS - FILLET
        return Wire.makePolygon(
            [
                Vector(inner, tip, z),
                Vector(wall, tip, z),
                Vector(wall + FILLET, -FLANGE_THICKNESS, z),
                Vector(wall + FILLET, base, z),
                Vector(inner, base, z),
            ],
            close=True,
        )

    sections = [section(z) for z in (0, SOCKET_DEPTH, FLANGE_TOP)]
    return Workplane(Solid.makeLoft(sections, ruled=True))


def _side_wall() -> Workplane:
    """Build the side wall, from the board to the widest part of the funnel.

    It is flush with the outside of the funnel. A quarter ellipse, from the middle of
    the mouth down to the board, sweeps its front corner away.
    """

    def section(z: float, y: float) -> Wire:
        outer = _half_width(z)
        inner = outer - WEB
        return Wire.makePolygon(
            [Vector(inner, 0, z), Vector(outer, 0, z), Vector(outer, y, z), Vector(inner, y, z)],
            close=True,
        )

    sections = [
        section(0, TUBE_AXIS),
        section(SOCKET_DEPTH, TUBE_AXIS),
        section(FLARE_START, FUNNEL_AXIS),
        section(HEIGHT, FUNNEL_AXIS),
    ]
    arch = (
        Workplane("YZ", origin=(0, 0, HEIGHT))
        .ellipse(FLARE_UP / 2 - FUNNEL_AXIS, ARCH)
        .extrude(MOUTH_WIDTH)
    )
    return Workplane(Solid.makeLoft(sections, ruled=True)).cut(arch)


def main() -> None:
    """Export the dust port, or its test socket, to the folder named on the command line.

    The part is built before any file is written, so a hose that doesn't fit writes nothing.
    """
    parser = ArgumentParser(description="Export the dust port for the Veritas dowel maker.")
    parser.add_argument("--test-socket", action="store_true", help="only the hose socket")
    parser.add_argument("--out", type=Path, default=Path("."))
    args = parser.parse_args()
    test_socket: bool = args.test_socket
    out: Path = args.out
    try:
        if test_socket:
            name, part = "dowel_dust_port_test_socket", socket_test_piece()
        else:
            name, part = "dowel_dust_port", dust_port()
    except ValueError as error:
        parser.error(str(error))
    with exit_on_os_error(parser):
        out.mkdir(parents=True, exist_ok=True)
        for path in export_part(part, name, out):
            print(path)


__all__ = ["dust_port", "main", "socket_test_piece"]


if __name__ == "__main__":  # pragma: no cover
    main()
