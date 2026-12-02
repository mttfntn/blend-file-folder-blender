"""
Behaviour snapshot used to prove that changes don't alter what Blend File Folder does.

For every combination of platform (win32, darwin, linux), file name (plain,
spaces and dots, accents), folder state (normal; .blend deleted but folder
still there; folder deleted) and launcher outcome (starts, or raises
FileNotFoundError), it saves a throwaway .blend in a fresh temporary folder,
runs the operator with subprocess.Popen and os.startfile mocked (nothing
opens) and records poll, result, the reports Blender printed and every
launcher call, with the temporary folder replaced by "<TMP>". It also records
the unsaved case. Writes JSON (sorted keys).

    blender --background --factory-startup --python tests/snapshot.py -- <addon_parent_dir> <out.json>

Run it on the old code and on the new code and compare the two files.
"""

import itertools
import json
import os
import shutil
import sys
import tempfile
from unittest import mock

import addon_utils
import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, os.path.abspath(ARGS[0]))
OUT = ARGS[1]
MODULE = "blend_file_folder"

PLATFORMS = ("win32", "darwin", "linux")
NAMES = {"plain": ("work", "work"), "spaces": ("my scene.v2", "a b.c"), "accents": ("scène", "dossier é")}
STATES = ("normal", "blend_deleted", "folder_deleted")
LAUNCH = ("ok", "fails")


def capture_output(fn):
    sys.stdout.flush()
    sys.stderr.flush()
    tmp = tempfile.TemporaryFile()
    saved = (os.dup(1), os.dup(2))
    os.dup2(tmp.fileno(), 1)
    os.dup2(tmp.fileno(), 2)
    try:
        try:
            result = sorted(fn())
        except RuntimeError as ex:
            result = "RuntimeError: " + str(ex).strip()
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


def reports(text):
    return [line for line in text.splitlines() if line.startswith(("Info:", "Warning:", "Error:"))]


def run(platform, popen_error):
    m = sys.modules[MODULE]
    with mock.patch.object(m.subprocess, "Popen", side_effect=popen_error) as popen, \
         mock.patch.object(m.os, "startfile", create=True) as startfile, \
         mock.patch.object(m.sys, "platform", platform):
        poll = bpy.ops.bff.open_blend_file_folder.poll()
        result, text = capture_output(lambda: bpy.ops.bff.open_blend_file_folder())
    calls = [("Popen", list(c.args), dict(c.kwargs)) for c in popen.call_args_list]
    calls += [("startfile", list(c.args), dict(c.kwargs)) for c in startfile.call_args_list]
    return {"poll": poll, "result": result, "reports": reports(text), "calls": calls}


def scrub(obj, root):
    """Replace the temporary root folder in every string with <TMP>."""
    text = json.dumps(obj, sort_keys=True, ensure_ascii=False)
    for variant in {root, root.replace("\\", "/")}:
        text = text.replace(json.dumps(variant)[1:-1], "<TMP>")
    return json.loads(text)


def saved_case(platform, name, state, launch):
    stem, sub = NAMES[name]
    root = tempfile.mkdtemp(prefix="bff_snap_")
    try:
        folder = os.path.join(root, sub)
        os.makedirs(folder)
        blend = os.path.join(folder, stem + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        if state == "blend_deleted":
            os.remove(blend)
        elif state == "folder_deleted":
            shutil.rmtree(folder)
        error = FileNotFoundError(2, "No such file or directory") if launch == "fails" else None
        return scrub(run(platform, error), root)
    finally:
        bpy.ops.wm.read_homefile(use_empty=True)
        shutil.rmtree(root, ignore_errors=True)


def main():
    addon_utils.enable(MODULE, default_set=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    out = {"unsaved|%s" % p: run(p, None) for p in PLATFORMS}
    for platform, name, state, launch in itertools.product(PLATFORMS, NAMES, STATES, LAUNCH):
        key = "%s|%s|%s|%s" % (platform, name, state, launch)
        out[key] = saved_case(platform, name, state, launch)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True, ensure_ascii=False)
    print("Wrote %d cases to %s" % (len(out), OUT))


main()
