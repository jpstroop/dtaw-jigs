"""The command line that the part scripts share: the --out option, writing and errors."""

from collections.abc import Iterable
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

from cadquery import Workplane
from typer import Exit
from typer import Option
from typer import Typer
from typer import echo

from dtaw_jigs.part_export import export_part

CURRENT_FOLDER: Path = Path()

OutFolder = Annotated[Path, Option("--out", help="Folder to write to, made if it isn't there.")]


def part_app() -> Typer:
    """Create the command line app for a script, with help and errors in plain text.

    Returns:
        The app, without a command.
    """
    return Typer(add_completion=False, rich_markup_mode=None, pretty_exceptions_enable=False)


@contextmanager
def one_line_errors() -> Iterator[None]:
    """End the program with a one-line message if a part can't be made or written.

    Yields:
        Nothing; it only watches the code it wraps.

    Raises:
        Exit: With status 2 if the wrapped code raises a ValueError, for a size that
            doesn't work, or status 1 if it raises an OSError, for a file that can't be used.
    """
    try:
        yield
    except ValueError as error:
        raise _exit(error, 2) from error
    except OSError as error:
        raise _exit(error, 1) from error


def _exit(error: Exception, status: int) -> Exit:
    """Print an error on one line and return the exception that ends the program."""
    echo(f"Error: {error}", err=True)
    return Exit(status)


def write_parts(parts: Iterable[tuple[str, Workplane]], out: Path) -> None:
    """Write each part as a STEP file and an STL file, and print their paths.

    Args:
        parts: The parts, each with a file name that has no extension.
        out: Folder to write to, made if it isn't there.

    Raises:
        OSError: If the folder can't be made or a file can't be written.
    """
    out.mkdir(parents=True, exist_ok=True)
    for name, part in parts:
        for path in export_part(part, name, out):
            echo(path)


__all__ = ["CURRENT_FOLDER", "OutFolder", "one_line_errors", "part_app", "write_parts"]
