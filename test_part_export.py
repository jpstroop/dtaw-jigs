"""Tests for writing parts to files."""

from argparse import ArgumentParser
from pathlib import Path

from cadquery import Workplane
from cadquery.occ_impl.importers import importStep
from pytest import CaptureFixture
from pytest import mark
from pytest import raises

from part_export import exit_on_os_error
from part_export import export_part
from part_measurement import shape_of
from part_measurement import stl_vertices

BLOCK = Workplane("XY").box(10, 20, 30, centered=False)


def test_exported_files_hold_the_part(tmp_path: Path) -> None:
    step, stl = export_part(BLOCK, "block_1.5", tmp_path)
    assert (step, stl) == (tmp_path / "block_1.5.step", tmp_path / "block_1.5.stl")
    assert set(tmp_path.iterdir()) == {step, stl}

    solid = shape_of(importStep(str(step)))
    assert solid.isValid()
    corners = {(x, y, z) for x in (0, 10) for y in (0, 20) for z in (0, 30)}
    assert {tuple(round(v, 6) for v in vertex.toTuple()) for vertex in solid.Vertices()} == corners
    assert set(stl_vertices(stl)) == corners


def test_export_to_a_missing_folder_is_reported(tmp_path: Path) -> None:
    with raises(OSError, match=r"Could not write .*block\.step"):
        export_part(BLOCK, "block", tmp_path / "missing")


@mark.parametrize("kind", ["step", "stl"])
def test_an_old_file_that_cannot_be_replaced_is_reported(tmp_path: Path, kind: str) -> None:
    old = tmp_path / f"block.{kind}"
    old.write_text("old")
    old.chmod(0o444)
    with raises(OSError, match=rf"Could not write .*block\.{kind}"):
        export_part(BLOCK, "block", tmp_path)
    assert old.read_text() == "old"


def test_os_error_ends_the_program_with_one_line(capsys: CaptureFixture[str]) -> None:
    with raises(SystemExit) as stopped, exit_on_os_error(ArgumentParser(prog="maker")):
        raise FileNotFoundError("No such font")
    assert stopped.value.code == 1
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "maker: error: No such font\n")


def test_other_errors_are_not_caught() -> None:
    with raises(ValueError, match="bad slope"), exit_on_os_error(ArgumentParser()):
        raise ValueError("bad slope")
