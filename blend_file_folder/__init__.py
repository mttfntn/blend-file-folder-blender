# SPDX-FileCopyrightText: 2026 Matteo Fontana
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Blend File Folder: a top-bar button that opens the current .blend's folder.

How the pieces fit together:
- `BFF_OT_open_blend_file_folder` (``bff.open_blend_file_folder``) is the
  operator. Its poll needs a saved file; execute checks that the folder still
  exists and hands it to `_open_in_file_browser`.
- `_open_in_file_browser` starts the platform's file browser (Explorer with the
  file selected, Finder, or xdg-open), always with the path as a separate
  argument and never through a shell.
- `draw_topbar_button` is appended to Blender's top bar header and draws the
  operator as the "Blend File Folder" button.
- `register` / `unregister` add and remove the operator and the button.
"""

import os
import subprocess
import sys

import bpy


def _open_in_file_browser(folder, filepath):
    """Open ``folder`` in the system file browser.

    On Windows, Explorer opens with ``filepath`` (the .blend) selected; if that
    file no longer exists, the folder is opened with ``os.startfile``. macOS
    uses ``open`` and other systems ``xdg-open``. Paths are always passed as
    separate arguments, never through a shell. Raises ``OSError`` if the
    launcher can't be started.
    """
    if sys.platform == "win32":
        if os.path.isfile(filepath):
            subprocess.Popen(["explorer", "/select,", filepath])
        else:
            os.startfile(folder)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", folder])
    else:
        subprocess.Popen(["xdg-open", folder])


# Operator: opens the folder of the open .blend. No docstring on purpose:
# Blender would show it as the tooltip; bl_description is the tooltip.
# Not undoable (it changes nothing in the file), hence only REGISTER.
class BFF_OT_open_blend_file_folder(bpy.types.Operator):
    bl_idname = "bff.open_blend_file_folder"
    bl_label = "Open Blend File Folder"
    bl_description = "Open the Folder in Which the Current Opened Blend File Is Stored"
    bl_options = {'REGISTER'}

    # Greyed out, with a hover message, until the file has been saved once.
    @classmethod
    def poll(cls, context):
        if not bpy.data.is_saved:
            cls.poll_message_set("File is not yet Saved")
            return False
        return True

    # The folder may have been moved or deleted since the file was opened:
    # report that instead of starting the file browser on a missing path.
    def execute(self, context):
        filepath = bpy.data.filepath
        folder = os.path.dirname(filepath)
        if not os.path.isdir(folder):
            self.report({'ERROR'}, "Folder Not Found")
            return {'CANCELLED'}
        try:
            _open_in_file_browser(folder, filepath)
        except OSError as ex:
            self.report({'ERROR'}, "Could not open folder: {}".format(ex))
            return {'CANCELLED'}
        self.report({'INFO'}, "Opened Folder")
        return {'FINISHED'}


def draw_topbar_button(self, context):
    """Draw the "Blend File Folder" button in the top bar.

    Blender draws ``TOPBAR_HT_upper_bar`` in two regions (alignment ``TOP``
    and ``RIGHT``); the button is drawn only in the ``TOP`` one so it shows once.
    """
    if context.region.alignment != 'TOP':
        return
    self.layout.operator(
        BFF_OT_open_blend_file_folder.bl_idname,
        text="Blend File Folder",
        icon='FILE_FOLDER',
    )


def register():
    """Register the operator and append the button to the top bar."""
    bpy.utils.register_class(BFF_OT_open_blend_file_folder)
    bpy.types.TOPBAR_HT_upper_bar.append(draw_topbar_button)


def unregister():
    """Remove the top-bar button and unregister the operator."""
    bpy.types.TOPBAR_HT_upper_bar.remove(draw_topbar_button)
    bpy.utils.unregister_class(BFF_OT_open_blend_file_folder)
