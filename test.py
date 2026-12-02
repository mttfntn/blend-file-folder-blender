"""Headless test for the Blend File Folder extension.

Run (with the built zip installed into an isolated user dir, see README note):
    blender --background --factory-startup --python test.py
"""

import os
import shutil
import sys
import tempfile
import traceback
from types import SimpleNamespace
from unittest import mock

import addon_utils
import bpy

MODULE = "bl_ext.user_default.blend_file_folder"
failures = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def topbar_button_count():
    funcs = bpy.types.TOPBAR_HT_upper_bar._dyn_ui_initialize()
    return sum(1 for f in funcs if getattr(f, "__name__", "") == "draw_topbar_button")


def run_op():
    try:
        return bpy.ops.bff.open_blend_file_folder()
    except RuntimeError as ex:  # errors reported in background mode raise
        return ("RuntimeError", str(ex))


def main():
    # Register / unregister twice.
    for i in range(2):
        addon_utils.enable(MODULE, default_set=True, handle_error=None)
        check(hasattr(bpy.types, "BFF_OT_open_blend_file_folder"), f"[{i}] operator registered")
        check(topbar_button_count() == 1, f"[{i}] exactly one topbar button")
        addon_utils.disable(MODULE, default_set=True, handle_error=None)
        check(not hasattr(bpy.types, "BFF_OT_open_blend_file_folder"), f"[{i}] operator unregistered")
        check(topbar_button_count() == 0, f"[{i}] topbar button removed")

    addon_utils.enable(MODULE, default_set=True, handle_error=None)
    mod = sys.modules[MODULE]

    # Draw function only draws in the TOP region.
    for align, expected in (("TOP", 1), ("RIGHT", 0)):
        layout = mock.MagicMock()
        mod.draw_topbar_button(SimpleNamespace(layout=layout), SimpleNamespace(region=SimpleNamespace(alignment=align)))
        check(layout.operator.call_count == expected, f"draw with alignment {align} -> {expected} button(s)")
    layout.reset_mock()
    mod.draw_topbar_button(SimpleNamespace(layout=layout), SimpleNamespace(region=SimpleNamespace(alignment="TOP")))
    args, kwargs = layout.operator.call_args
    check(args[0] == "bff.open_blend_file_folder" and kwargs == {"text": "Blend File Folder", "icon": "FILE_FOLDER"},
          "draw uses correct operator/text/icon")

    # Poll fails on unsaved file.
    check(not bpy.data.is_saved, "file starts unsaved")
    check(not bpy.ops.bff.open_blend_file_folder.poll(), "poll fails on unsaved file")

    tmp = tempfile.mkdtemp(prefix="bff test ")  # space in path on purpose
    try:
        blend = os.path.join(tmp, "sub dir", "scene.blend")
        os.makedirs(os.path.dirname(blend))
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        check(bpy.data.is_saved, "file saved")
        check(bpy.ops.bff.open_blend_file_folder.poll(), "poll passes on saved file")
        expected_folder = os.path.dirname(bpy.data.filepath)
        check(os.path.normcase(expected_folder) == os.path.normcase(os.path.dirname(blend)), "folder path correct")

        # Each platform branch, with all launchers mocked.
        cases = {
            "win32": (["explorer", "/select,", bpy.data.filepath], "Popen"),
            "darwin": (["open", expected_folder], "Popen"),
            "linux": (["xdg-open", expected_folder], "Popen"),
        }
        for plat, (argv, _) in cases.items():
            with mock.patch.object(mod.sys, "platform", plat), \
                 mock.patch.object(mod.subprocess, "Popen") as popen, \
                 mock.patch.object(mod.os, "startfile", create=True) as startfile:
                result = run_op()
                check(result == {"FINISHED"}, f"{plat}: operator FINISHED")
                check(popen.call_count == 1 and popen.call_args.args[0] == argv, f"{plat}: Popen called with {argv}")
                check("shell" not in popen.call_args.kwargs, f"{plat}: no shell=True")
                check(startfile.call_count == 0, f"{plat}: startfile not called")

        # Missing folder -> CANCELLED with error, nothing launched.
        shutil.rmtree(os.path.dirname(blend))
        with mock.patch.object(mod.subprocess, "Popen") as popen, \
             mock.patch.object(mod.os, "startfile", create=True) as startfile:
            result = run_op()
            check(isinstance(result, tuple) and "Folder Not Found" in result[1], f"missing folder reports error ({result})")
            check(popen.call_count == 0 and startfile.call_count == 0, "missing folder: nothing launched")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    addon_utils.disable(MODULE, default_set=True, handle_error=None)
    check(topbar_button_count() == 0, "final disable removes button")


try:
    main()
except Exception:
    traceback.print_exc()
    failures.append("exception")

print(f"\n{'ALL TESTS PASSED' if not failures else f'{len(failures)} FAILURE(S)'}")
sys.stdout.flush()
os._exit(1 if failures else 0)
