"""Dovetail marker, one shape for any slope.

    pdm run python src/dovetail_marker.py 8                   # dovetail_marker_1-8.step and .stl
    pdm run python src/dovetail_marker.py 5 6 7 8
    pdm run python src/dovetail_marker.py 5 6 7 8 --together  # dovetail_markers.step and .stl
    pdm run python src/dovetail_marker.py 8 --out DIR         # to DIR, not the current folder

Sizes in this file are in inches. The output files are in millimeters.

The files come out ready to print: upside down from how the marker is used, with the
flat outer face of the base on the plate at Z = 0. They shouldn't need supports. With
--together, the markers are separate solids in one pair of files, in rows of two.
"""

from collections.abc import Iterable
from math import isfinite
from pathlib import Path
from typing import Annotated

from cadquery import Compound
from cadquery import Plane
from cadquery import Shape
from cadquery import Workplane
from cadquery.func import compound
from typer import Argument
from typer import Option
from typer import Typer

from part_command import CURRENT_FOLDER
from part_command import OutFolder
from part_command import one_line_errors
from part_command import part_app
from part_command import write_parts

INCH: float = 25.4

WIDTH: float = 1.25
BASE_LENGTH: float = 1.5
HEIGHT: float = 2.0
THICKNESS: float = 5 / 16

MARKERS_IN_A_ROW: int = 2
GAP: float = 0.4
"""Space between markers made together, wide enough for each to have its own brim."""

LABEL_SIZE: float = 0.44
LABEL_DEPTH: float = 1 / 16
LABEL_CENTER_HEIGHT: float = 0.7
LABEL_MARGIN: float = 1 / 32
LABEL_FONT: Path = Path(__file__).parents[1] / "font" / "LiberationSerif-Regular.ttf"

app: Typer = part_app()


def dovetail_marker(slope: float, label: bool = True) -> Workplane:
    """Build the marker for a 1:slope dovetail.

    The marker is a base with a tapered plate standing on it, both THICKNESS thick.
    WIDTH, BASE_LENGTH and HEIGHT are overall sizes, each including the plate or
    base it runs through.

    The taper starts at the top of the base, where the end of the board sits.
    Starting it at the underside would make the slope steeper than its label.

    Args:
        slope: Rise for each unit of run; 8 means 1:8.
        label: Whether to engrave the slope in the plate. It reads the right way up
            with the base at the top, as the marker sits on a board.

    Returns:
        The marker in millimeters, with the underside of the base at Z = 0.

    Raises:
        ValueError: If the slope is not a finite number above zero, is so steep that
            the two sides would meet, or has a label too wide for the plate.
        FileNotFoundError: If the label font is missing.
    """
    if not isfinite(slope) or slope <= 0:
        raise ValueError(f"1:{slope:g} is not a slope: use a finite number above zero")
    inset = (HEIGHT - THICKNESS) / slope
    if inset * 2 >= WIDTH:
        raise ValueError(f"1:{slope:g} is too steep: the two sides would meet")

    plate = (
        Workplane("XZ")
        .polyline(
            [
                (0, 0),
                (WIDTH * INCH, 0),
                (WIDTH * INCH, THICKNESS * INCH),
                ((WIDTH - inset) * INCH, HEIGHT * INCH),
                (inset * INCH, HEIGHT * INCH),
                (0, THICKNESS * INCH),
            ]
        )
        .close()
        .extrude(-THICKNESS * INCH)
    )
    base = Workplane("XY").box(WIDTH * INCH, BASE_LENGTH * INCH, THICKNESS * INCH, centered=False)
    marker = plate.union(base).clean()
    return marker.cut(_label(slope)) if label else marker


def dovetail_markers(slopes: Iterable[float]) -> Workplane:
    """Lay out a marker for each slope as one part, to print together.

    The markers go in rows of MARKERS_IN_A_ROW, left to right and then front to back,
    with GAP between them. Each stands as it does alone, and they stay separate solids.

    Args:
        slopes: The slopes, in order; 8 means 1:8.

    Returns:
        The markers in millimeters, with the underside of every base at Z = 0.

    Raises:
        ValueError: If a slope doesn't work, as for dovetail_marker.
        FileNotFoundError: If the label font is missing.
    """
    solids: list[Shape] = []
    for index, slope in enumerate(slopes):
        row, column = divmod(index, MARKERS_IN_A_ROW)
        place = (column * (WIDTH + GAP) * INCH, row * (BASE_LENGTH + GAP) * INCH, 0)
        solids.extend(dovetail_marker(slope).solids().translate(place))
    return Workplane(compound(solids))


def _label(slope: float) -> Workplane:
    """Build the label as a solid to cut from the plate.

    The size is fixed, so a long label can be too wide. It must clear both sides by
    LABEL_MARGIN where the plate beside it is narrowest, at the label's top as printed.
    """
    if not LABEL_FONT.exists():
        raise FileNotFoundError(
            f"Label font not found: put {LABEL_FONT.name} in {LABEL_FONT.parent}"
        )
    text = Compound.makeText(
        f"1:{slope:g}",
        LABEL_SIZE * INCH,
        -LABEL_DEPTH * INCH,
        fontPath=str(LABEL_FONT),
        position=Plane(
            origin=(WIDTH / 2 * INCH, 0, LABEL_CENTER_HEIGHT * INCH),
            xDir=(-1, 0, 0),
            normal=(0, -1, 0),
        ),
    )
    box = text.BoundingBox()
    side = (box.zmax - THICKNESS * INCH) / slope + LABEL_MARGIN * INCH
    if box.xmin < side or box.xmax > WIDTH * INCH - side:
        raise ValueError(f"1:{slope:g} does not fit: its label is too wide for the plate")
    return Workplane(text)


@app.command(context_settings={"ignore_unknown_options": True})
def main(
    slopes: Annotated[list[float], Argument(help="Slopes to make; 8 means 1:8.")],
    together: Annotated[
        bool, Option("--together", help="Write all the markers as one part, to print together.")
    ] = False,
    out: OutFolder = CURRENT_FOLDER,
) -> None:
    """Export a dovetail marker for each slope.

    Every marker is built before any file is written, so one bad slope writes nothing.
    """
    with one_line_errors():
        if together:
            write_parts([("dovetail_markers", dovetail_markers(slopes))], out)
        else:
            write_parts(
                [(f"dovetail_marker_1-{slope:g}", dovetail_marker(slope)) for slope in slopes], out
            )


__all__ = [
    "BASE_LENGTH",
    "GAP",
    "HEIGHT",
    "INCH",
    "LABEL_CENTER_HEIGHT",
    "LABEL_DEPTH",
    "LABEL_FONT",
    "LABEL_MARGIN",
    "LABEL_SIZE",
    "MARKERS_IN_A_ROW",
    "THICKNESS",
    "WIDTH",
    "app",
    "dovetail_marker",
    "dovetail_markers",
    "main",
]


if __name__ == "__main__":
    app()
