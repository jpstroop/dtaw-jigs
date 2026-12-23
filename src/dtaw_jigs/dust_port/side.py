"""The side walls of the dowel maker dust port, with the flanges that bolt to the board.

Sizes are in millimeters. Z runs up from the hose opening to the mouth as printed. The
board is at Y = 0, and the wall and flange are on its -Y side.
"""

from cadquery import Solid
from cadquery import Vector
from cadquery import Wire
from cadquery import Workplane

from dtaw_jigs.dust_port.funnel import FLARE_START
from dtaw_jigs.dust_port.funnel import FLARE_UP
from dtaw_jigs.dust_port.funnel import FUNNEL_AXIS
from dtaw_jigs.dust_port.funnel import HEIGHT
from dtaw_jigs.dust_port.funnel import MOUTH_WIDTH
from dtaw_jigs.dust_port.funnel import half_width
from dtaw_jigs.dust_port.hose_socket import SOCKET_DEPTH
from dtaw_jigs.dust_port.hose_socket import TUBE_AXIS
from dtaw_jigs.dust_port.hose_socket import TUBE_RADIUS

WEB: float = 4.0
"""Thickness of the side walls."""

ARCH: float = 50.0
"""The side walls sweep down to the board over this length behind the mouth."""

FLANGE_OUT: float = 32.0
"""Outer edge of the flange, measured out from the tube."""

FLANGE_THICKNESS: float = 6.0

FILLET: float = 3.0
"""Size of the 45 degree fillet between a side wall and its flange."""

FILLET_OVERLAP: float = 1.0
"""How far the fillet runs into the wall and the flange, for a clean join."""

SLOT_OUT: float = 17.0
"""Center of the slot, measured out from the tube."""

SLOT_WIDTH: float = 8.6
"""Clears a 5⁄16″ bolt."""

SLOT_LENGTH: float = 38.0
"""Overall; the slot is centered on the flange."""

FLANGE_TOP: float = HEIGHT - ARCH
"""Height of the flange as printed."""


def side() -> Workplane:
    """Build the right-hand side wall and its flange, with the slot.

    Returns:
        The side, from the hose end at Z = 0 to the mouth, with the board at Y = 0.
    """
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
                (half_width(FLANGE_TOP) - WEB, FLANGE_TOP),
                (inner, SOCKET_DEPTH),
            ]
        )
        .close()
        .extrude(FLANGE_THICKNESS)
    )


def _fillet() -> Workplane:
    """Build the fillet between the side wall and the flange."""

    def section(z: float) -> Wire:
        wall = half_width(z)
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
        outer = half_width(z)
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


__all__ = [
    "ARCH",
    "FILLET",
    "FILLET_OVERLAP",
    "FLANGE_OUT",
    "FLANGE_THICKNESS",
    "FLANGE_TOP",
    "SLOT_LENGTH",
    "SLOT_OUT",
    "SLOT_WIDTH",
    "WEB",
    "side",
]
