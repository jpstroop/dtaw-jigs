"""Writing a part to STEP and STL files, shared by the scripts that make the parts."""

from argparse import ArgumentParser
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from cadquery import Workplane
from cadquery.func import compound


def export_part(part: Workplane, name: str, out: Path) -> tuple[Path, Path]:
    """Write a part as a STEP file and an STL file.

    The CAD library reports a failed write in what it returns instead of raising an
    error, so both results are checked.

    Args:
        part: The part to write.
        name: File name for both files, without an extension.
        out: Existing folder to write to.

    Returns:
        The paths of the STEP file and the STL file.

    Raises:
        OSError: If either file can't be written.
    """
    step = out / f"{name}.step"
    stl = out / f"{name}.stl"
    shape = compound(*part)
    if shape.exportStep(str(step)).name != "IFSelect_RetDone":
        raise OSError(f"Could not write {step}")
    if not shape.exportStl(str(stl), tolerance=0.01, angularTolerance=0.1):
        raise OSError(f"Could not write {stl}")
    return step, stl


@contextmanager
def exit_on_os_error(parser: ArgumentParser) -> Iterator[None]:
    """End the program with a one-line message and status 1 if a file can't be used.

    Args:
        parser: The program's command line parser, which names it in the message.

    Yields:
        Nothing; it only watches the code it wraps.

    Raises:
        SystemExit: If the wrapped code raises an OSError.
    """
    try:
        yield
    except OSError as error:
        parser.exit(1, f"{parser.prog}: error: {error}\n")


__all__ = ["exit_on_os_error", "export_part"]
