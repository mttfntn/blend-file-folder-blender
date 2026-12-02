# Handover: Blend File Folder

## What it is
A Blender add-on (extension format) that puts a **Blend File Folder** button in the top bar. It opens the folder of the current `.blend` file in the system file browser (Explorer with the file selected on Windows, Finder on macOS, `xdg-open` on Linux). User-facing description: [README.md](README.md).

- Language: Python, one module, no dependencies.
- Supported: **Blender 5.3 and newer** (manifest `blender_version_min = 5.3.0`, no `blender_version_max`). Tested on 5.3.0, the newest release.
- Platforms: Windows, macOS, Linux, each with its own launcher (see "How it works"). Made and run on Windows 11; CI runs the tests on Linux. The macOS and Linux branches are tested with mocks only (see "Known limits").
- License: GPL-3.0-or-later. Not a fork. Written by hand from a written spec (no node-based generator).
- Repository: `github.com/mttfntn/blend-file-folder-blender` (public), branch `main`.

## What you need
- Blender 5.3. On this machine: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.
- Python 3 (any recent version) for `build.py`.
- `git` and the GitHub CLI `gh`, logged in, for releases.

## Files

| Path | What it is |
|---|---|
| `blend_file_folder/__init__.py` | The whole add-on: the launcher function, the operator, the top-bar button, registration |
| `blend_file_folder/blender_manifest.toml` | Extension manifest. **The only place the version number lives** |
| `tests/test_blender.py` | Blender-side tests (run headless, launchers mocked) |
| `tests/snapshot.py` | Behaviour snapshot: runs the operator over 57 cases (3 platforms × 3 file names × 3 folder states × 2 launcher outcomes, plus unsaved) and dumps poll, result, reports and launcher calls to JSON, to compare two versions of the code |
| `build.py` | Builds `dist/blend_file_folder-<version>.zip` (manifest + module + LICENSE) |
| `.github/workflows/tests.yml` | CI: tests on Blender 5.3.0, build and validate the package |
| `.github/workflows/release.yml` | Release: on a `vX.Y.Z` tag, test, build, publish a GitHub release, update the download-size badge on `main` |
| `.github/scripts/get-blender.sh` | Downloads Blender 5.3.0 for CI with retries, mirrors and a checksum |
| `.github/scripts/update-size-badge.sh` | Release step: writes the zip's size to `.github/badges/size.json` on `main` |
| `.github/badges/size.json` | The download-size badge's data, written by the release job |
| `.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md` | Bug report and feature request forms, pull request checklist |
| `CONTRIBUTING.md`, `SECURITY.md` | How to contribute; how to report security problems privately |
| `LICENSE` | GPL-3.0 text (also shipped in the zip) |
| `README.md`, `HANDOVER.md`, `AGENTS.md` | Docs. Not shipped in the zip |

## How it works
1. **Operator** `bff.open_blend_file_folder` (class `BFF_OT_open_blend_file_folder`, label "Open Blend File Folder", `bl_options = {'REGISTER'}`, not undoable because it changes nothing in the file).
   - `poll` is `bpy.data.is_saved`; when false it sets the poll message *File is not yet Saved* (shown when hovering the greyed-out button).
   - `execute` takes `folder = os.path.dirname(bpy.data.filepath)`. If that is not an existing folder it reports ERROR *Folder Not Found* and returns `CANCELLED`. Otherwise it calls `_open_in_file_browser` and reports INFO *Opened Folder*. If the launcher can't be started (`OSError`, e.g. no `xdg-open`), it reports ERROR *Could not open folder: <reason>* and returns `CANCELLED`.
2. **`_open_in_file_browser(folder, filepath)`** picks the launcher from `sys.platform`:
   - `win32`: `subprocess.Popen(["explorer", "/select,", filepath])`, so Explorer opens with the .blend selected; if the .blend itself no longer exists, `os.startfile(folder)`.
   - `darwin`: `subprocess.Popen(["open", folder])`.
   - anything else: `subprocess.Popen(["xdg-open", folder])`.
   The path is always a separate argument; no shell and no command string built from the path. Popen doesn't wait for the launcher.
3. **Top bar.** `draw_topbar_button` is appended to `TOPBAR_HT_upper_bar`. Blender draws that header in two regions, the main one (alignment `TOP`) and the `RIGHT` one; the button is added only when `context.region.alignment == 'TOP'`, so it shows once. Text "Blend File Folder", icon `FILE_FOLDER`.
4. **`register` / `unregister`** register the class and append the draw function, and do the reverse.

## How to make a change
1. Edit `blend_file_folder/__init__.py`.
2. Run the tests (below). Add a test for any behaviour you change or bug you fix.
3. If the change should not alter results, run the behaviour snapshot on the old and new code and compare (below).
4. To try it by hand, build the zip and install it in a **scratch profile**, never your everyday one (below).
5. Commit small, clear steps and push to `main`. CI must be green.

## How to run the tests
Always isolated: a scratch profile and `--factory-startup`, never a running Blender or your real profile. **Create the scratch folders first**: Blender only uses a `BLENDER_USER_*` folder that exists, and otherwise falls back to your real profile for some files.

```bash
mkdir -p /tmp/bff/config /tmp/bff/scripts /tmp/bff/extensions
export BLENDER_USER_CONFIG=/tmp/bff/config BLENDER_USER_SCRIPTS=/tmp/bff/scripts BLENDER_USER_EXTENSIONS=/tmp/bff/extensions
blender --background --factory-startup --python tests/test_blender.py
```
This prints `PASS`/`FAIL` per test, then `N/N passed` (12 tests). The exit code is 1 on any failure. No file browser opens: `subprocess.Popen` and `os.startfile` are mocked whenever the operator runs. To test other code, pass the folder that contains a `blend_file_folder` package: `... --python tests/test_blender.py -- /path/to/parent`.

Behaviour comparison between two versions:
```bash
mkdir -p /tmp/old && git archive <old-commit> blend_file_folder | tar -x -C /tmp/old
blender --background --factory-startup --python tests/snapshot.py -- /tmp/old old.json
blender --background --factory-startup --python tests/snapshot.py -- .        new.json
```
Then compare the two files: identical means no change. The snapshot is deterministic (two runs of the same code are byte-identical).

Trying the built package by hand, in a throwaway profile:
```bash
python build.py
blender --factory-startup --command extension validate dist/blend_file_folder-<version>.zip
```
Then start Blender with the same `BLENDER_USER_*` variables and install the zip from **Preferences › Get Extensions › Install from Disk**. Save a throwaway .blend in a temporary folder and click the button.

`blender --command extension build`, run inside `blend_file_folder/`, also makes a valid package, but without the LICENSE. Use `build.py` for releases.

## How to make a release
1. Bump `version` in `blend_file_folder/blender_manifest.toml`.
2. Nothing to change in `README.md`: the badges read GitHub, the manifest and `.github/badges/size.json`.
3. Run the tests locally. Commit and push to `main`. Wait for the Tests workflow to pass (`gh run list`).
4. Create an **annotated** tag whose message is the release notes, and push it:
   ```bash
   git tag -a vX.Y.Z -m "What changed"
   git push origin vX.Y.Z
   ```
5. The Release workflow tests again, checks that the tag matches the manifest version, builds the zip, publishes the release "Blend File Folder vX.Y.Z" with the tag message as notes, and commits the zip's size to `.github/badges/size.json` on `main`. Pull afterwards (`git pull`), since that adds a commit. Check with `gh release view vX.Y.Z`.

When a new Blender version comes out, add it to CI: `.github/workflows/tests.yml` and `.github/scripts/get-blender.sh` (version, series and SHA-256 from `download.blender.org/release/BlenderX.Y/blender-X.Y.Z.sha256`).

## Bringing in updates from the original project
Not applicable: this project is not a fork.

## Things to know
- **`.github/badges/size.json` is written by the release job.** The README's download-size badge reads it (shields.io can't read release-download URLs). Don't edit or delete it by hand. After a release, `main` has one extra commit from `github-actions[bot]`, so pull before your next change.
- **Operator reports in tests.** `Operator.report` is a C method; patching it in Python captures nothing. Headless Blender prints reports as `Info: <message>` / `Error: <message>` to the console, so the tests capture file descriptors 1 and 2 (`capture_output`). An operator that reports an ERROR also raises `RuntimeError` when called from Python.
- **The operator's label and tooltip** are on `bpy.ops.bff.open_blend_file_folder.get_rna_type()`, not on `bpy.types.BFF_OT_open_blend_file_folder.bl_rna` (whose `name` is the class name).
- **Don't give Operator classes docstrings.** Blender shows them as tooltips. Use `bl_description` and `#` comments.
- **Never let a test start a real file browser.** Wrap every operator call in the `Launchers` mock (tests) or the patches in `snapshot.py`.
- **`register()` twice without `unregister()`** raises `ValueError` from `register_class`; that's Blender's normal behaviour and addon_utils never does it. Enabling and disabling repeatedly is tested.
- **Manifest text limits:** `tagline` and each `[permissions]` value are at most 64 characters, with no final punctuation. The original spec's permission text was 70 characters and failed validation, so it was shortened.
- **Isolation pitfall:** `BLENDER_USER_CONFIG` pointing at a folder that doesn't exist yet is ignored for some files, which then go to the real profile. Create the folders first.
- `bl_info` is not used: extensions read the manifest.

## Known limits
- The Windows, macOS and Linux launchers are only tested with mocks (no window may open in tests). Explorer with the file selected was not opened for real during the handover; macOS and Linux were not run on a real machine.
- On Windows, a path that contains a comma but no space is passed unquoted to Explorer, which splits its arguments on commas; Explorer may then open a different location. Not reproduced (it would need a real Explorer window). Untested suggestion: use `os.startfile(folder)` when the path contains a comma.
- On macOS and Linux, Popen isn't waited for; Python reaps the short-lived `open`/`xdg-open` process the next time a subprocess starts, so at most one finished process lingers briefly. Harmless.
- The top-bar button can't be drawn in CI (headless); its draw function is tested with a fake layout.
