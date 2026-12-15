from pathlib import Path

from conftest import add_mod

from modmanager.core import ini, proton
from modmanager.core.instance import Instance
from modmanager.core.manager import Manager

SETTINGS = [("bInvalidateOlderFiles", "1"), ("sResourceDataDirsFinal", "")]


def test_set_values_keeps_other_lines_and_crlf(tmp_path):
    f = tmp_path / "Fallout4Custom.ini"
    f.write_bytes(b"[Display]\r\niLocation X=0\r\n\r\n[archive]\r\nsResourceDataDirsFinal=STRINGS\\\r\n"
                  b"\r\n[General]\r\nsStartingConsoleCommand=\r\n")
    ini.set_values(f, "Archive", SETTINGS)
    assert f.read_bytes() == (b"[Display]\r\niLocation X=0\r\n\r\n[archive]\r\nsResourceDataDirsFinal=\r\n"
                              b"bInvalidateOlderFiles=1\r\n\r\n[General]\r\nsStartingConsoleCommand=\r\n")
    assert ini.read_section(f, "ARCHIVE") == {"sresourcedatadirsfinal": "", "binvalidateolderfiles": "1"}


def test_set_values_adds_section_and_creates_file(tmp_path):
    f = tmp_path / "Fallout4Custom.ini"
    f.write_text("[Display]\niLocation X=0\n")
    ini.set_values(f, "Archive", SETTINGS)
    assert f.read_text() == "[Display]\niLocation X=0\n\n[Archive]\nbInvalidateOlderFiles=1\nsResourceDataDirsFinal=\n"
    new = tmp_path / "sub" / "New.ini"
    ini.set_values(new, "Archive", SETTINGS)
    assert ini.read_section(new, "Archive") == {"binvalidateolderfiles": "1", "sresourcedatadirsfinal": ""}


def fallout4(tmp_path) -> Instance:
    game = tmp_path / "game"
    (game / "Data").mkdir(parents=True)
    (game / "Fallout4.exe").write_bytes(b"MZ")
    return Instance.create(tmp_path / "instance", "FO4", "fallout4", game)


def problem(mgr):
    return next((p for p in mgr.problems() if p.key == "ini:loose-files"), None)


def test_loose_files_need_archive_settings(env, tmp_path):
    inst = fallout4(tmp_path / "fo4")
    mgr = Manager(inst)
    add_mod(inst, "F4SE plugin", {"F4SE/Plugins/x.dll": "x"})
    mgr.reload()
    mgr.modlist.set_enabled(["F4SE plugin"], True)
    assert problem(mgr) is None  # Script extender plugins are not read through the archives.

    add_mod(inst, "Green", {"Textures/Landscape/Grass/a.dds": "x"})
    mgr.reload()
    mgr.modlist.set_enabled(["Green"], True)
    p = problem(mgr)
    assert p is not None and p.fix_label == "Update Fallout4Custom.ini"
    p.fix()
    custom = proton.my_games(Path(inst.proton["prefix"])) / "Fallout4" / "Fallout4Custom.ini"
    assert ini.read_section(custom, "Archive") == {"binvalidateolderfiles": "1", "sresourcedatadirsfinal": ""}
    assert problem(mgr) is None


def test_skyrim_has_no_loose_file_check(env):
    add_mod(env, "Tex", {"Textures/a.dds": "x"})
    mgr = Manager(env)
    mgr.modlist.set_enabled(["Tex"], True)
    assert problem(mgr) is None
