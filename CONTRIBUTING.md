# Contributing to Blend File Folder

Thanks for helping! Bug reports, ideas and pull requests are all welcome.

## Reporting a bug or suggesting a feature

Open an [issue](https://github.com/mttfntn/blend-file-folder-blender/issues/new/choose) and pick a form:

- **Bug report:** say which Blender version and Blend File Folder version you use, your operating system (and on Linux, your desktop and file manager), where the .blend is saved, and what happened when you clicked the button.
- **Feature request:** describe what you're trying to do, not only the solution you have in mind.

First, check whether someone has already opened an issue for the same thing. Security problems go through [SECURITY.md](SECURITY.md), not public issues.

## Changing the code

[HANDOVER.md](HANDOVER.md) explains how the extension is organised and the pitfalls already found. Read it before a larger change.

1. **Fork** the repository and create a branch for your change.
2. You need **Blender 5.3 or newer** and Python 3.
3. Run the tests from the repo root. They run in a separate, headless Blender with a throwaway profile, so your own add-ons and preferences stay out of it. The file browser launchers are mocked, so no window opens. Create the profile folders first: Blender ignores ones that don't exist.

   ```
   mkdir -p /tmp/bff/config /tmp/bff/scripts /tmp/bff/extensions
   export BLENDER_USER_CONFIG=/tmp/bff/config BLENDER_USER_SCRIPTS=/tmp/bff/scripts BLENDER_USER_EXTENSIONS=/tmp/bff/extensions
   blender --background --factory-startup --python tests/test_blender.py
   ```

   [HANDOVER.md](HANDOVER.md#how-to-run-the-tests) has the details and the expected result. Never run the tests inside the Blender session you work in.
4. **If you fix a bug,** add a test that fails without your fix.
5. **If you change behaviour on purpose,** compare with the previous version using `tests/snapshot.py` (HANDOVER.md explains how) and explain every difference in the pull request.
6. **Open a pull request.** The template has a short checklist, and CI runs the tests.

### Style

- Keep the names `BFF_OT_open_blend_file_folder`, `bff.open_blend_file_folder`, `draw_topbar_button` and `_open_in_file_browser`: the tests use them.
- Start processes with a list of arguments only. Never `shell=True`, and never a command string built from a path.
- No docstrings on Operator classes; Blender shows them as tooltips. Use `bl_description` and `#` comments.
- Comments must say what the code does; check them when you change the code.
- Keep commits small, with messages that explain what changed and how you checked it.

## License

Blend File Folder is GPL-3.0-or-later. By contributing, you agree that your contribution is released under the same license.
