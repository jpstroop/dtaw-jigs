"""Dovetail marking jig, one shape for any slope.

    python dovetail_jig.py 8              # 1:8, writes dovetail_jig_1-8.step and .stl
    python dovetail_jig.py 5 6 7 8
    python dovetail_jig.py 8 --out DIR    # writes to DIR instead of the current folder

Sizes in this file are in inches. Both output files are in millimeters.

The files come out ready to print: upside down from how the jig is used, with the
flat outer face of the base on the plate at Z = 0. They shouldn't need supports.

Needs Python 3.11 to 3.14 and CadQuery: pip install -r requirements.txt
"""

from argparse import ArgumentParser
from math import isfinite
from pathlib import Path

from cadquery import Compound
from cadquery import Plane
from cadquery import Workplane
from cadquery.func import compound

INCH: float = 25.4

WIDTH: float = 1.25
BASE_LENGTH: float = 1.5
HEIGHT: float = 2.0
THICKNESS: float = 5 / 16

LABEL_SIZE: float = 0.44
LABEL_DEPTH: float = 1 / 16
LABEL_CENTER_HEIGHT: float = 0.7
LABEL_MARGIN: float = 1 / 32
LABEL_FONT: Path = Path(__file__).parent / "font" / "LiberationSerif-Regular.ttf"


def dovetail_jig(slope: float, label: bool = True) -> Workplane:
    """Build the jig for a 1:slope dovetail.

    The jig is a base with a tapered plate standing on it, both THICKNESS thick.
    WIDTH, BASE_LENGTH and HEIGHT are overall sizes, each including the plate or
    base it runs through.

    The taper starts at the top of the base, where the end of the board sits.
    Starting it at the underside would make the slope steeper than its label.

    Args:
        slope: Rise for each unit of run; 8 means 1:8.
        label: Whether to engrave the slope in the plate. It reads the right way up
            with the base at the top, as the jig sits on a board.

    Returns:
        The jig in millimeters, with the underside of the base at Z = 0.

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
    jig = plate.union(base).clean()
    return jig.cut(_label(slope)) if label else jig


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


def export_jig(jig: Workplane, slope: float, out: Path) -> tuple[Path, Path]:
    """Write a jig as a STEP file and an STL file named for its slope.

    Args:
        jig: The jig, from dovetail_jig.
        slope: The slope the jig was built for; 8 means 1:8.
        out: Existing folder to write to.

    Returns:
        The paths of the STEP file and the STL file.

    Raises:
        OSError: If either file can't be written.
    """
    step = out / f"dovetail_jig_1-{slope:g}.step"
    stl = out / f"dovetail_jig_1-{slope:g}.stl"
    shape = compound(*jig)
    if shape.exportStep(str(step)).name != "IFSelect_RetDone":
        raise OSError(f"Could not write {step}")
    if not shape.exportStl(str(stl), tolerance=0.01, angularTolerance=0.1):
        raise OSError(f"Could not write {stl}")
    return step, stl


def main() -> None:
    """Export a jig for each slope named on the command line.

    Every jig is built before any file is written, so one bad slope writes nothing.
    """
    parser = ArgumentParser(description="Export dovetail marking jigs.")
    parser.add_argument("slopes", nargs="+", type=float, help="8 means 1:8")
    parser.add_argument("--out", type=Path, default=Path("."))
    args = parser.parse_args()
    slopes: list[float] = args.slopes
    out: Path = args.out
    try:
        jigs = [(dovetail_jig(slope), slope) for slope in slopes]
        out.mkdir(parents=True, exist_ok=True)
        for jig, slope in jigs:
            for path in export_jig(jig, slope, out):
                print(path)
    except ValueError as error:
        parser.error(str(error))
    except OSError as error:
        parser.exit(1, f"{parser.prog}: error: {error}\n")


__all__ = ["dovetail_jig", "export_jig", "main"]


if __name__ == "__main__":  # pragma: no cover
    main()
