"""Dust collection port for the Veritas dowel maker.

    pdm run dust-port                # dowel_dust_port.step and .stl
    pdm run dust-port --test-socket  # just the hose socket, to try first
    pdm run dust-port --out DIR      # writes to DIR, not the current folder

Sizes are in millimeters, here and in the output files. To fit another hose, change
HOSE_OD in hose_socket.py and print the test socket first.

In use, the port is bolted to the board that the dowel maker sits on. The mouth faces
the cutter and the hose runs out the back. The funnel is level along the top, then
flares up to the mouth. Below it is an open tunnel between two side walls, with their
front corners swept away, so the cutter's cast foot sits inside.

The files come out ready to print: standing on the hose end at Z = 0, with the mouth
up. They shouldn't need supports. The steepest overhang is 45 degrees, at the step
where the hose stops, apart from the small rounded ends of the slots.

So in the code Z runs from the hose opening to the mouth and X runs across, with the
middle at X = 0. The board is at Y = 0 and the port is on its -Y side.
"""

from typing import Annotated

from cadquery import Workplane
from typer import Option
from typer import Typer

from dtaw_jigs.dust_port.funnel import funnel
from dtaw_jigs.dust_port.hose_socket import HOOD_TOP
from dtaw_jigs.dust_port.hose_socket import HOSE_OD
from dtaw_jigs.dust_port.hose_socket import SOCKET_DEPTH
from dtaw_jigs.dust_port.hose_socket import THROAT
from dtaw_jigs.dust_port.hose_socket import TUBE_OD
from dtaw_jigs.dust_port.hose_socket import TUBE_RADIUS
from dtaw_jigs.dust_port.hose_socket import WALL
from dtaw_jigs.dust_port.hose_socket import hollow_socket
from dtaw_jigs.dust_port.hose_socket import socket_test_piece
from dtaw_jigs.dust_port.hose_socket import tube
from dtaw_jigs.dust_port.side import side
from dtaw_jigs.part_command import CURRENT_FOLDER
from dtaw_jigs.part_command import OutFolder
from dtaw_jigs.part_command import one_line_errors
from dtaw_jigs.part_command import part_app
from dtaw_jigs.part_command import write_parts

BOLT_HEAD: float = 14.3
"""Top of the dowel maker's mounting bolt above the board; only checked against."""

app: Typer = part_app()


def dust_port() -> Workplane:
    """Build the dust port.

    A tapered socket holds the hose. Above it, as printed, a funnel widens to the
    mouth, and a side wall on each side joins the funnel to a slotted flange.

    Returns:
        The port in millimeters, with the hose end at Z = 0 and the board at Y = 0.

    Raises:
        ValueError: If the tube is so wide that it would hit the mounting bolt.
    """
    _check_bolt_clearance(HOSE_OD, TUBE_OD)
    right = side()
    body = (
        tube(SOCKET_DEPTH, TUBE_OD)
        .union(funnel(0, TUBE_RADIUS))
        .union(right)
        .union(right.mirror("YZ"))
    )
    return hollow_socket(body).cut(funnel(WALL, THROAT / 2))


def _check_bolt_clearance(hose_od: float, tube_od: float) -> None:
    """Raise a ValueError if the tube for a hose would hit the mounting bolt."""
    if HOOD_TOP - tube_od < BOLT_HEAD:
        raise ValueError(
            f"HOSE_OD {hose_od:g} is too big: the tube would hit the dowel maker's mounting bolt"
        )


@app.command()
def main(
    test_socket: Annotated[
        bool, Option("--test-socket", help="Make only the hose socket, to try on a hose.")
    ] = False,
    out: OutFolder = CURRENT_FOLDER,
) -> None:
    """Export the dust port for the Veritas dowel maker, or its test socket."""
    with one_line_errors():
        if test_socket:
            write_parts([("dowel_dust_port_test_socket", socket_test_piece())], out)
        else:
            write_parts([("dowel_dust_port", dust_port())], out)


__all__ = ["BOLT_HEAD", "app", "dust_port", "main"]
