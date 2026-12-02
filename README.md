# Blend File Folder for Blender

[![Blender](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmttfntn%2Fblend-file-folder-blender%2Fmain%2Fblend_file_folder%2Fblender_manifest.toml&query=%24.blender_version_min&label=Blender&suffix=%2B&color=E87D0D&logo=blender&logoColor=white)](https://www.blender.org/download/)
[![Release](https://img.shields.io/github/v/release/mttfntn/blend-file-folder-blender)](https://github.com/mttfntn/blend-file-folder-blender/releases/latest)
[![Download size](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmttfntn%2Fblend-file-folder-blender%2Fmain%2F.github%2Fbadges%2Fsize.json)](https://github.com/mttfntn/blend-file-folder-blender/releases/latest)
[![Tests](https://github.com/mttfntn/blend-file-folder-blender/actions/workflows/tests.yml/badge.svg)](https://github.com/mttfntn/blend-file-folder-blender/actions/workflows/tests.yml)
[![License](https://img.shields.io/github/license/mttfntn/blend-file-folder-blender)](LICENSE)
[![Language](https://img.shields.io/github/languages/top/mttfntn/blend-file-folder-blender)](https://github.com/mttfntn/blend-file-folder-blender)

A **Blend File Folder** button in Blender's top bar that opens the folder your current `.blend` file is saved in, in your system's file browser: Explorer on Windows, Finder on macOS, your default file manager on Linux.

**Requires Blender 5.3 or newer.**

## Installation
1. Download `blend_file_folder-<version>.zip` from the [latest release](https://github.com/mttfntn/blend-file-folder-blender/releases/latest).
2. In Blender, open **Edit › Preferences › Get Extensions**.
3. Open the **▾** menu at the top right, choose **Install from Disk…** and pick the zip.
4. The add-on is enabled automatically. If not, enable it under **Add-ons** (search "Blend File Folder").

To update, install the new zip the same way. It replaces the old version.

## How to use
Save your file, then click **Blend File Folder** (folder icon) in the top bar. The folder opens and the status bar says *Opened Folder*.

- **Windows:** Explorer opens with your `.blend` file already selected.
- **macOS:** Finder opens the folder.
- **Linux:** the folder opens with `xdg-open`, so in whatever file manager is your default.

The button is greyed out while the file has never been saved; hovering it says *File is not yet Saved*.

## Good to know
- If the folder was moved, renamed or deleted after you opened the file, the status bar says *Folder Not Found* and nothing opens.
- On Linux, `xdg-open` must be installed (it is on most desktops). If it isn't, the status bar says *Could not open folder* with the reason.
- The add-on asks Blender for **file access** permission, because opening the folder in your file browser is what it does. It reads, changes and deletes nothing.

## Contributing
Bug reports, ideas and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Security problems go through [SECURITY.md](SECURITY.md).

## For developers
- [HANDOVER.md](HANDOVER.md): how the project works and how to change, test and release it.
- [AGENTS.md](AGENTS.md): the same, compact, for AI coding assistants.

## License
[GPL-3.0-or-later](LICENSE). © Matteo Fontana.
