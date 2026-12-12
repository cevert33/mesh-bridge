# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Standalone BIU1 file exchange. Registering the add-on does not modify the current workspace."""
import json
from pathlib import Path
import tempfile

import bpy
from bpy_extras.io_utils import ImportHelper, ExportHelper
from . import mesh_buffer


def export_pair(obj, manifest):
    """Write a new pair without replacing a pre-existing sidecar."""
    if obj is None or obj.type != "MESH":
        raise ValueError("Select an active mesh")
    manifest = Path(manifest)
    binary = manifest.with_suffix(".bin")
    if manifest.suffix.lower() != ".json":
        raise ValueError("Choose a .json file")
    obj.update_from_editmode()
    with tempfile.TemporaryDirectory(dir=manifest.parent) as tmp:
        path = Path(tmp) / "mesh.bin"
        meta = mesh_buffer.evaluated_mesh(obj, path)
        payload = json.dumps(meta, ensure_ascii=False, allow_nan=False).encode("utf-8")
        if binary.exists() or manifest.exists():
            raise FileExistsError("Choose an unused name for both .json and .bin")
        import shutil
        with path.open("rb") as src, binary.open("xb") as dst:
            try:
                shutil.copyfileobj(src, dst)
            except Exception:
                dst.close()
                binary.unlink(missing_ok=True)
                raise
        try:
            with manifest.open("xb") as dst:
                dst.write(payload)
        except Exception:
            binary.unlink(missing_ok=True)
            raise


class ATELIER_OT_import_mesh(bpy.types.Operator, ImportHelper):
    bl_idname = "import_mesh.atelier_biu"
    bl_label = "Import Atelier Mesh"
    bl_options = {"REGISTER", "UNDO"}
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context):
        try:
            mesh_buffer.import_asset(Path(self.filepath))
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}


class ATELIER_OT_export_mesh(bpy.types.Operator, ExportHelper):
    bl_idname = "export_mesh.atelier_biu"
    bl_label = "Export Active Mesh to a New File"
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context):
        try:
            export_pair(context.active_object, self.filepath)
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}


def menu_import(self, context):
    self.layout.operator(ATELIER_OT_import_mesh.bl_idname, text="Atelier Mesh (.json + .bin)")


def menu_export(self, context):
    self.layout.operator(ATELIER_OT_export_mesh.bl_idname, text="Atelier Mesh (.json + .bin)")


def register():
    bpy.utils.register_class(ATELIER_OT_import_mesh)
    bpy.utils.register_class(ATELIER_OT_export_mesh)
    bpy.types.TOPBAR_MT_file_import.append(menu_import)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    bpy.types.TOPBAR_MT_file_import.remove(menu_import)
    bpy.utils.unregister_class(ATELIER_OT_export_mesh)
    bpy.utils.unregister_class(ATELIER_OT_import_mesh)
