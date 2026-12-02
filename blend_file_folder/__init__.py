# SPDX-FileCopyrightText: 2026 Matteo Fontana
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Blend File Folder: open the folder of the current .blend file."""

import os
import subprocess
import sys

import bpy


def _open_in_file_browser(folder, filepath):
    """Open ``folder`` in the system file browser.

    Paths are always passed as separate arguments, never through a shell.
    """
    if sys.platform == "win32":
        if os.path.isfile(filepath):
            # Open Explorer with the .blend file itself selected.
            subprocess.Popen(["explorer", "/select,", filepath])
        else:
            os.startfile(folder)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", folder])
    else:
        subprocess.Popen(["xdg-open", folder])


class BFF_OT_open_blend_file_folder(bpy.types.Operator):
    bl_idname = "bff.open_blend_file_folder"
    bl_label = "Open Blend File Folder"
    bl_description = "Open the Folder in Which the Current Opened Blend File Is Stored"
    bl_options = {'REGISTER'}

    @classmethod
    def poll(cls, context):
        if not bpy.data.is_saved:
            cls.poll_message_set("File is not yet Saved")
            return False
        return True

    def execute(self, context):
        filepath = bpy.data.filepath
        folder = os.path.dirname(filepath)
        if not folder or not os.path.isdir(folder):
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
    if context.region.alignment != 'TOP':
        return
    self.layout.operator(
        BFF_OT_open_blend_file_folder.bl_idname,
        text="Blend File Folder",
        icon='FILE_FOLDER',
    )


def _remove_topbar_button():
    # Header.remove() is a no-op if the function isn't present.
    bpy.types.TOPBAR_HT_upper_bar.remove(draw_topbar_button)


def register():
    bpy.utils.register_class(BFF_OT_open_blend_file_folder)
    # Guard against duplicates if register() runs twice without unregister().
    _remove_topbar_button()
    bpy.types.TOPBAR_HT_upper_bar.append(draw_topbar_button)


def unregister():
    _remove_topbar_button()
    bpy.utils.unregister_class(BFF_OT_open_blend_file_folder)
