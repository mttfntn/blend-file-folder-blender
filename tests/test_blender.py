"""
Blender-side tests for the Blend File Folder add-on.

Run headless, from the repository root, in a scratch profile:
    blender --background --factory-startup --python tests/test_blender.py [-- <addon_parent_dir>]

<addon_parent_dir> is the folder that contains the `blend_file_folder` package
(default: the repository root). The add-on is enabled with addon_utils.
subprocess.Popen and os.startfile are always mocked while the operator runs,
so no file browser window ever opens. Tests that need a saved file save a
throwaway .blend in a temporary folder and delete the folder afterwards.
Prints PASS/FAIL per test and "N/N passed"; exits with code 1 on failure.
"""

import os
import shutil
import sys
import tempfile
import traceback
import types
from unittest import mock

import addon_utils
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.path.insert(0, os.path.abspath(ARGS[0] if ARGS else os.path.join(HERE, "..")))
MODULE = "blend_file_folder"
OP_IDNAME = "bff.open_blend_file_folder"
CLASS_NAME = "BFF_OT_open_blend_file_folder"


def mod():
    return sys.modules[MODULE]


def button_count():
    funcs = bpy.types.TOPBAR_HT_upper_bar._dyn_ui_initialize()
    return sum(1 for f in funcs if getattr(f, "__name__", "") == "draw_topbar_button")


class OpenSaved:
    """A throwaway .blend saved in a new temporary folder (``stem`` names the
    file, ``sub`` an optional subfolder) and made the open file of this
    headless instance; an empty file is loaded again and the folder removed
    on exit."""

    def __init__(self, stem="work", sub=""):
        self.stem = stem
        self.sub = sub

    def __enter__(self):
        self.root = tempfile.mkdtemp(prefix="bff_test_")
        self.folder = os.path.join(self.root, self.sub) if self.sub else self.root
        os.makedirs(self.folder, exist_ok=True)
        self.blend = os.path.join(self.folder, self.stem + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=self.blend)
        return self

    def __exit__(self, *exc):
        bpy.ops.wm.read_homefile(use_empty=True)
        shutil.rmtree(self.root, ignore_errors=True)


class Launchers:
    """Mock every way the add-on can start a file browser, and optionally
    pretend to be another platform. ``popen`` / ``startfile`` are the mocks."""

    def __init__(self, platform=None, popen_error=None):
        self.platform = platform
        self.popen_error = popen_error

    def __enter__(self):
        self._patches = [
            mock.patch.object(mod().subprocess, "Popen", side_effect=self.popen_error),
            mock.patch.object(mod().os, "startfile", create=True),
        ]
        if self.platform:
            self._patches.append(mock.patch.object(mod().sys, "platform", self.platform))
        self.popen, self.startfile = (p.start() for p in self._patches[:2])
        for p in self._patches[2:]:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in reversed(self._patches):
            p.stop()


def capture_output(fn):
    """Run fn and return (result, text Blender printed). Headless Blender prints
    operator reports as "Info: <message>" to the console (C level, so fd 1/2).
    An operator that reports an error raises RuntimeError; that is returned as
    the result instead of raised."""
    sys.stdout.flush()
    sys.stderr.flush()
    tmp = tempfile.TemporaryFile()
    saved = (os.dup(1), os.dup(2))
    os.dup2(tmp.fileno(), 1)
    os.dup2(tmp.fileno(), 2)
    try:
        try:
            result = fn()
        except RuntimeError as ex:
            result = ex
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os.dup2(saved[0], 1)
        os.dup2(saved[1], 2)
        os.close(saved[0])
        os.close(saved[1])
    tmp.seek(0)
    text = tmp.read().decode(errors="replace").replace("\r", "")
    tmp.close()
    return result, text


def run_operator():
    return capture_output(lambda: bpy.ops.bff.open_blend_file_folder())


# --- registration --------------------------------------------------------------

def test_registered():
    assert hasattr(bpy.types, CLASS_NAME)
    assert button_count() == 1, button_count()


def test_operator_texts():
    rna = bpy.ops.bff.open_blend_file_folder.get_rna_type()
    assert rna.name == "Open Blend File Folder", rna.name
    assert rna.description == "Open the Folder in Which the Current Opened Blend File Is Stored", rna.description
    assert mod().BFF_OT_open_blend_file_folder.bl_options == {'REGISTER'}


# --- top bar -------------------------------------------------------------------

def _draw(alignment):
    calls = []
    layout = types.SimpleNamespace(operator=lambda idname, **kw: calls.append((idname, kw)))
    header = types.SimpleNamespace(layout=layout)
    context = types.SimpleNamespace(region=types.SimpleNamespace(alignment=alignment))
    mod().draw_topbar_button(header, context)
    return calls


def test_top_bar_button_in_top_region():
    assert _draw('TOP') == [(OP_IDNAME, {"text": "Blend File Folder", "icon": 'FILE_FOLDER'})]


def test_top_bar_button_hidden_elsewhere():
    for alignment in ('RIGHT', 'LEFT', 'NONE', 'BOTTOM'):
        assert _draw(alignment) == [], alignment


# --- availability --------------------------------------------------------------

def test_poll_unsaved_file():
    bpy.ops.wm.read_homefile(use_empty=True)
    assert not bpy.data.is_saved
    assert not bpy.ops.bff.open_blend_file_folder.poll()
    with Launchers() as m:
        result, _ = run_operator()
    assert isinstance(result, RuntimeError), result
    assert "File is not yet Saved" in str(result), str(result)
    assert not m.popen.called and not m.startfile.called


def test_poll_saved_file():
    with OpenSaved():
        assert bpy.data.is_saved
        assert bpy.ops.bff.open_blend_file_folder.poll()


# --- opening, per platform -----------------------------------------------------

def test_windows_selects_the_blend_file():
    with OpenSaved(sub="sub dir") as t, Launchers("win32") as m:
        result, text = run_operator()
        assert result == {'FINISHED'}, result
        assert m.popen.call_count == 1
        assert m.popen.call_args.args == (["explorer", "/select,", bpy.data.filepath],), m.popen.call_args
        assert m.popen.call_args.kwargs == {}, m.popen.call_args    # no shell=True
        assert not m.startfile.called
        assert os.path.normcase(bpy.data.filepath) == os.path.normcase(t.blend)
        assert "Info: Opened Folder\n" in text, repr(text)


def test_windows_blend_deleted_opens_folder():
    with OpenSaved() as t:
        os.remove(t.blend)
        with Launchers("win32") as m:
            result, _ = run_operator()
        assert result == {'FINISHED'}, result
        assert not m.popen.called
        assert m.startfile.call_args.args == (os.path.dirname(bpy.data.filepath),), m.startfile.call_args
        assert os.path.normcase(m.startfile.call_args.args[0]) == os.path.normcase(t.folder)


def test_macos_and_linux_open_the_folder():
    for platform, tool in (("darwin", "open"), ("linux", "xdg-open")):
        with OpenSaved(stem="my scene.v2", sub="àccénts ünd spaces") as t, Launchers(platform) as m:
            result, text = run_operator()
            assert result == {'FINISHED'}, (platform, result)
            folder = os.path.dirname(bpy.data.filepath)
            assert os.path.normcase(folder) == os.path.normcase(t.folder), folder
            assert m.popen.call_args.args == ([tool, folder],), m.popen.call_args
            assert m.popen.call_args.kwargs == {}, m.popen.call_args
            assert not m.startfile.called
            assert "Info: Opened Folder\n" in text, repr(text)


# --- errors --------------------------------------------------------------------

def test_missing_folder_reports_error():
    with OpenSaved(sub="gone") as t:
        shutil.rmtree(t.folder)
        with Launchers() as m:
            result, text = run_operator()
        assert isinstance(result, RuntimeError), result
        assert "Folder Not Found" in str(result), str(result)
        assert not m.popen.called and not m.startfile.called


def test_launcher_failure_reports_error():
    # e.g. xdg-open not installed on a Linux machine.
    with OpenSaved(), Launchers("linux", popen_error=FileNotFoundError(2, "No such file", "xdg-open")):
        result, _ = run_operator()
    assert isinstance(result, RuntimeError), result
    assert "Could not open folder" in str(result), str(result)


# --- unregister (last) ---------------------------------------------------------

def test_enable_disable_twice():
    for _ in range(2):
        addon_utils.disable(MODULE, default_set=True)
        assert not hasattr(bpy.types, CLASS_NAME)
        assert button_count() == 0, button_count()
        addon_utils.enable(MODULE, default_set=True)
        assert hasattr(bpy.types, CLASS_NAME)
        assert button_count() == 1, button_count()


TESTS = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]


def main():
    addon_utils.enable(MODULE, default_set=True)
    assert MODULE in sys.modules, "add-on did not load"
    failed = 0
    for t in TESTS:
        try:
            t()
            print("PASS", t.__name__)
        except Exception:
            failed += 1
            print("FAIL", t.__name__)
            traceback.print_exc()
    print("%d/%d passed" % (len(TESTS) - failed, len(TESTS)))
    sys.stdout.flush()
    if failed:
        sys.exit(1)


try:
    main()
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    sys.exit(1)
