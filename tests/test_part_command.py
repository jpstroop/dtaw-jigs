"""Tests for the command line that the scripts share."""

from pathlib import Path

from cadquery import Workplane
from pytest import CaptureFixture
from pytest import mark
from pytest import raises
from typer import Exit

from dtaw_jigs.part_command import one_line_errors
from dtaw_jigs.part_command import write_parts

BLOCK = Workplane("XY").box(10, 20, 30)


@mark.parametrize(
    ("error", "status"),
    [(ValueError("bad slope"), 2), (FileNotFoundError("no such font"), 1)],
    ids=["bad size", "bad file"],
)
def test_error_ends_the_program_with_one_line(
    capsys: CaptureFixture[str], error: Exception, status: int
) -> None:
    with raises(Exit) as stopped, one_line_errors():
        raise error
    assert stopped.value.exit_code == status
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", f"Error: {error}\n")


def test_other_errors_are_not_caught() -> None:
    with raises(RuntimeError, match="unexpected"), one_line_errors():
        raise RuntimeError("unexpected")


def test_parts_are_written_to_a_new_folder(capsys: CaptureFixture[str], tmp_path: Path) -> None:
    out = tmp_path / "new" / "folder"
    write_parts([("one", BLOCK), ("two", BLOCK)], out)
    paths = [out / name for name in ("one.step", "one.stl", "two.step", "two.stl")]
    assert capsys.readouterr().out.splitlines() == [str(path) for path in paths]
    assert sorted(out.iterdir()) == paths


def test_a_file_that_was_not_written_is_not_printed(
    capsys: CaptureFixture[str], tmp_path: Path
) -> None:
    (tmp_path / "two.stl").mkdir()
    with raises(OSError, match=r"Could not write .*two\.stl"):
        write_parts([("one", BLOCK), ("two", BLOCK)], tmp_path)
    paths = [str(tmp_path / "one.step"), str(tmp_path / "one.stl")]
    assert capsys.readouterr().out.splitlines() == paths


def test_out_that_is_a_file_is_reported(tmp_path: Path) -> None:
    out = tmp_path / "file"
    out.touch()
    with raises(FileExistsError, match="file"):
        write_parts([("one", BLOCK)], out)
