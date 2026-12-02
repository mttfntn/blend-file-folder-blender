# AGENTS.md: Blend File Folder (Blender add-on)

Top-bar button that opens the folder of the open .blend in the system file browser (Windows: Explorer with the file selected; macOS: `open`; Linux: `xdg-open`). Blender **5.3+** (`blender_version_min = 5.3.0`, no max). Extension format, one module, no dependencies. Python. GPL-3.0-or-later. Not a fork. Public repo `github.com/mttfntn/blend-file-folder-blender`, branch `main`. Human docs: `HANDOVER.md`.

## Commands
```
blender --background --factory-startup --python tests/test_blender.py [-- <addon_parent_dir>]   # 12 tests, exit 1 on failure
blender --background --factory-startup --python tests/snapshot.py -- <addon_parent_dir> out.json # 57-case behaviour dump
python build.py                                                                                  # -> dist/blend_file_folder-<ver>.zip (with LICENSE)
blender --factory-startup --command extension validate dist/blend_file_folder-<ver>.zip
```
`<addon_parent_dir>` = folder containing the `blend_file_folder` package (default: repo root). Windows Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.

**Isolation** (required): never test in the user's running Blender (it may be reachable through an MCP socket; don't use that for tests) or their real profile. Set `BLENDER_USER_CONFIG`, `BLENDER_USER_SCRIPTS`, `BLENDER_USER_EXTENSIONS` to scratch dirs **that already exist** (a missing dir is silently ignored for some files, which then land in the real profile), and use `--factory-startup`. **Never let the operator start a real file browser in tests**: mock `subprocess.Popen` and `os.startfile` (`create=True`; it doesn't exist off Windows), as `Launchers` in the tests does.

## Architecture (`blend_file_folder/__init__.py`)
- `_open_in_file_browser(folder, filepath)`: by `sys.platform`: `win32` → `Popen(["explorer", "/select,", filepath])` if `os.path.isfile(filepath)`, else `os.startfile(folder)`; `darwin` → `Popen(["open", folder])`; else `Popen(["xdg-open", folder])`. List args only, never `shell=True` or a string built from the path. May raise `OSError`.
- `BFF_OT_open_blend_file_folder`, `bl_idname = "bff.open_blend_file_folder"`, label "Open Blend File Folder", `bl_description` = tooltip, `{'REGISTER'}`. `poll` = `bpy.data.is_saved`, else `poll_message_set("File is not yet Saved")`. `execute`: `folder = dirname(bpy.data.filepath)`; not `isdir` → ERROR "Folder Not Found", `CANCELLED`; `OSError` from launcher → ERROR "Could not open folder: <ex>", `CANCELLED`; else INFO "Opened Folder", `FINISHED`.
- `draw_topbar_button` appended to `TOPBAR_HT_upper_bar`; draws only when `context.region.alignment == 'TOP'` (that header is drawn in TOP and RIGHT regions). Text "Blend File Folder", icon `FILE_FOLDER`.
- `register` / `unregister`: class + header append/remove.

## Rules and pitfalls
- No docstrings on Operator classes (tooltips): use `bl_description` and `#` comments.
- Keep `BFF_OT_open_blend_file_folder`, `bff.open_blend_file_folder`, `draw_topbar_button`, `_open_in_file_browser` names: tests and the snapshot use them. Changing the operator id breaks users' keymaps/quick favourites; changing the manifest `id` makes it a different extension.
- `Operator.report` can't be monkeypatched (C method). Tests capture fds 1/2: headless Blender prints `Info: <msg>` / `Error: <msg>`. An ERROR report makes `bpy.ops...()` raise `RuntimeError`.
- Operator label/tooltip: `bpy.ops.bff.open_blend_file_folder.get_rna_type()`; `bpy.types.X.bl_rna.name` is the class name.
- Manifest `tagline` and `[permissions]` values: max 64 chars, no trailing punctuation. Version lives only in `blender_manifest.toml`. No `bl_info`.
- No fallbacks for Blender < 5.3.

## How changes were verified (handover pass, Dec 2026)
- Baseline = commit `64f4689` (add-on as first written; never installed in the user's real 5.2/5.3 profiles). Original `test.py`: 30/30 checks on Blender 5.2.5 and 5.3.0 (scratch profiles). New `tests/test_blender.py`: 12/12 on baseline and final code, Blender 5.3.0, scratch profile, and in CI.
- `tests/snapshot.py`, 57 cases: baseline vs final byte-identical; two runs of the same code byte-identical.
- Unused-code pass with an AST script: no unused defs/imports/star imports/commented-out code. Removed (proven dead in Blender 5.3.0): the remove-before-append guard in `register()` (a second `register()` raises `ValueError` in `register_class` first) and `not folder or` in `execute` (`os.path.isdir("") is False`). Kept Blender callbacks (`register`, `unregister`, `poll`, `execute`) though unreferenced in code.
- Not verified: real Explorer/Finder/xdg-open windows (mocked only); Windows path with a comma and no space (see HANDOVER "Known limits").

## Release checklist
1. Bump `version` in `blend_file_folder/blender_manifest.toml` (README badges read it and the release; the release job writes `.github/badges/size.json`).
2. Run the tests locally. Commit and push to `main`. Confirm Tests is green (`gh run list`).
3. `git tag -a vX.Y.Z -m "<notes>"`, then `git push origin vX.Y.Z`.
4. Watch Release (`gh run watch`). Check `gh release view vX.Y.Z` has the zip, and the download-size badge updated. `git pull` (the release adds the badge commit).
5. New Blender version out: add it to `tests.yml` and `get-blender.sh` (version, series, SHA-256).

## Git and CI
- Single branch `main`, remote `origin`; no other branches. The release job commits `.github/badges/size.json` to `main` as `github-actions[bot]` (`.github/scripts/update-size-badge.sh`, rebase + retry), so `git pull` after a release. Don't hand-edit or delete that file. Small commits, messages say how the change was verified. `.gitattributes` forces LF.
- `tests.yml`: push to main, PRs, manual, and `workflow_call`. Blender 5.3.0 via `.github/scripts/get-blender.sh` (official server + 3 mirrors, curl retries, SHA-256 check); only the tarball is cached. Scratch profile dirs created first. Tests, then build + `extension validate`. **No workflow artifacts**.
- `release.yml`: on tag `v*.*.*` → reuses tests → fetches the tag object explicitly (checkout only gets the commit) → tag must equal the manifest version and be annotated → notes from the tag message → `gh release create --verify-tag` with the zip, title "Blend File Folder vX.Y.Z" → size to `.github/badges/size.json` on `main` (job-token pushes don't trigger Tests).
- `dist/` and `*.zip` are gitignored. Community files: `.github/ISSUE_TEMPLATE/` (bug, feature, config with blank issues off), `.github/pull_request_template.md`, `CONTRIBUTING.md`, `SECURITY.md` (private vulnerability reporting is on).
