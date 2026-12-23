"""Writing a part to STEP and STL files."""

from os import W_OK
from os import access
from pathlib import Path
from tempfile import TemporaryDirectory

from cadquery import Workplane
from cadquery.func import compound


def export_part(part: Workplane, name: str, out: Path) -> tuple[Path, Path]:
    """Write a part as a STEP file and an STL file.

    Both files are written to a temporary folder inside the output folder, then moved into
    place, so a failed write leaves any old files as they were. A move would replace an old
    file that is read-only, so that is checked first. The CAD library reports a failed write
    in what it returns instead of raising an error, and can miss one when the disk fills up,
    so both results are checked and both files are checked for their ends.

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
    for path in (step, stl):
        if path.exists() and not (path.is_file() and access(path, W_OK)):
            raise _write_error(path)
    shape = compound(*part)
    with _temporary_folder(name, out) as folder:
        new_step = Path(folder, step.name)
        new_stl = Path(folder, stl.name)
        if shape.exportStep(str(new_step)).name != "IFSelect_RetDone":
            raise _write_error(step)
        if not shape.exportStl(str(new_stl), tolerance=0.01, angularTolerance=0.1):
            raise _write_error(stl)
        if not _step_is_complete(new_step):
            raise _write_error(step)
        if not _stl_is_complete(new_stl):
            raise _write_error(stl)
        new_step.replace(step)
        new_stl.replace(stl)
    return step, stl


def _temporary_folder(name: str, out: Path) -> TemporaryDirectory[str]:
    """Make a temporary folder in the output folder, which any error names instead."""
    try:
        return TemporaryDirectory(prefix=f"{name}-", dir=out)
    except OSError as error:
        raise OSError(f"Could not write to {out}: {error.strerror}") from error


def _step_is_complete(path: Path) -> bool:
    """Return whether a STEP file has its closing line."""
    return path.read_bytes().rstrip().endswith(b"END-ISO-10303-21;")


def _stl_is_complete(path: Path) -> bool:
    """Return whether a binary STL file is as long as the triangle count in its header says."""
    with path.open("rb") as file:
        header = file.read(84)
    triangles = int.from_bytes(header[80:], "little")
    return len(header) == 84 and path.stat().st_size == 84 + 50 * triangles


def _write_error(path: Path) -> OSError:
    """Return the error for a file that can't be written."""
    return OSError(f"Could not write {path}")


__all__ = ["export_part"]
