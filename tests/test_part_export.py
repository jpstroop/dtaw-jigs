"""Tests for writing parts to files."""

from pathlib import Path

from cadquery import Shape
from cadquery import Workplane
from cadquery.func import compound
from cadquery.occ_impl.importers import importStep
from pytest import MonkeyPatch
from pytest import approx
from pytest import mark
from pytest import raises

from dtaw_jigs.part_export import export_part
from tests.part_measurement import shape_of
from tests.part_measurement import stl_vertices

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


def test_exported_files_hold_every_solid_of_a_part(tmp_path: Path) -> None:
    solids = [shape_of(BLOCK), shape_of(BLOCK.translate((15, 0, 0)))]
    step, stl = export_part(Workplane(compound(solids)), "blocks", tmp_path)
    corners = {(x, y, z) for x in (0, 10, 15, 25) for y in (0, 20) for z in (0, 30)}
    read = shape_of(importStep(str(step))).Solids()
    assert [solid.Volume() for solid in read] == approx([6000, 6000])
    assert set(stl_vertices(stl)) == corners


def test_old_files_are_replaced(tmp_path: Path) -> None:
    old = [tmp_path / "block.step", tmp_path / "block.stl"]
    for path in old:
        path.write_text("old")
    assert list(export_part(BLOCK, "block", tmp_path)) == old
    assert all(path.stat().st_size > 100 for path in old)


def test_export_to_a_missing_folder_is_reported(tmp_path: Path) -> None:
    with raises(OSError, match=r"Could not write to .*missing: No such file or directory"):
        export_part(BLOCK, "block", tmp_path / "missing")


@mark.parametrize("kind", ["step", "stl"])
def test_an_old_file_that_is_read_only_is_kept(tmp_path: Path, kind: str) -> None:
    old = tmp_path / f"block.{kind}"
    old.write_text("old")
    old.chmod(0o444)
    with raises(OSError, match=rf"Could not write .*block\.{kind}"):
        export_part(BLOCK, "block", tmp_path)
    assert old.read_text() == "old"
    assert list(tmp_path.iterdir()) == [old]


@mark.parametrize("kind", ["step", "stl"])
def test_a_folder_in_the_way_is_reported(tmp_path: Path, kind: str) -> None:
    folder = tmp_path / f"block.{kind}"
    folder.mkdir()
    with raises(OSError, match=rf"Could not write .*block\.{kind}"):
        export_part(BLOCK, "block", tmp_path)
    assert list(tmp_path.iterdir()) == [folder]


@mark.parametrize("kind", ["step", "stl"])
def test_a_failed_write_keeps_the_old_files(
    monkeypatch: MonkeyPatch, tmp_path: Path, kind: str
) -> None:
    old = {tmp_path / "block.step", tmp_path / "block.stl"}
    for path in old:
        path.write_text("old")
    method = f"export{kind.capitalize()}"
    write = getattr(Shape, method)

    def write_to_a_missing_folder(shape: Shape, path: str, **options: float) -> object:
        written: object = write(shape, str(Path(path).parent / "missing" / "file"), **options)
        return written

    monkeypatch.setattr(Shape, method, write_to_a_missing_folder)
    with raises(OSError, match=rf"Could not write .*block\.{kind}"):
        export_part(BLOCK, "block", tmp_path)
    assert set(tmp_path.iterdir()) == old
    assert {path.read_text() for path in old} == {"old"}


@mark.parametrize(("kind", "kept"), [("step", -20), ("step", 0), ("stl", -1), ("stl", 50)])
def test_a_file_that_was_cut_short_keeps_the_old_files(
    monkeypatch: MonkeyPatch, tmp_path: Path, kind: str, kept: int
) -> None:
    old = {tmp_path / "block.step", tmp_path / "block.stl"}
    for path in old:
        path.write_text("old")
    method = f"export{kind.capitalize()}"
    write = getattr(Shape, method)

    def write_and_cut_short(shape: Shape, path: str, **options: float) -> object:
        written: object = write(shape, path, **options)
        file = Path(path)
        file.write_bytes(file.read_bytes()[:kept])
        return written

    monkeypatch.setattr(Shape, method, write_and_cut_short)
    with raises(OSError, match=rf"Could not write .*block\.{kind}"):
        export_part(BLOCK, "block", tmp_path)
    assert set(tmp_path.iterdir()) == old
    assert {path.read_text() for path in old} == {"old"}
