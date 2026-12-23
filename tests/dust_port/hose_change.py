"""Loading the dust port's modules as edited for another hose, shared by the tests."""

from importlib import import_module
from pathlib import Path
from shutil import copytree
from shutil import ignore_patterns
from sys import modules
from types import ModuleType

from pytest import MonkeyPatch

SOURCE: Path = Path(__file__).parents[2] / "src"
PACKAGE: str = "dtaw_jigs"
HOSE_LINE: str = "HOSE_OD: float = 28.8\n"


def module_for_hose(
    monkeypatch: MonkeyPatch, tmp_path: Path, diameter: float, name: str
) -> ModuleType:
    """Load a module from a copy of the source folder that is edited for another hose.

    Args:
        monkeypatch: Puts the unedited modules back after the test.
        tmp_path: Folder to copy the source folder to.
        diameter: The new HOSE_OD.
        name: The module to load, by its full path.

    Returns:
        The module, which uses the copies of the others.
    """
    copy = tmp_path / "src"
    copytree(SOURCE, copy, ignore=ignore_patterns("__pycache__"))
    socket = copy / PACKAGE / "dust_port" / "hose_socket.py"
    text = socket.read_text(encoding="utf-8")
    assert text.count(HOSE_LINE) == 1
    socket.write_text(text.replace(HOSE_LINE, f"HOSE_OD: float = {diameter}\n"), encoding="utf-8")
    for loaded in [key for key in modules if key.partition(".")[0] == PACKAGE]:
        monkeypatch.delitem(modules, loaded)
    monkeypatch.syspath_prepend(str(copy))
    return import_module(name)


__all__ = ["module_for_hose"]
