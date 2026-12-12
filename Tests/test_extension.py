# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Run with Blender 5.2 --background --factory-startup --disable-autoexec --python-exit-code 1."""
from pathlib import Path
import sys
import tempfile
import bpy
import json

if not bpy.app.background:
    raise RuntimeError("Run as a background test only")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atelier_mesh_bridge as ext

folder = Path(ext.__file__).parent
before = bpy.context.workspace.name
ext.register()
try:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "portable.json"
        bpy.ops.mesh.primitive_cube_add()
        obj = bpy.context.active_object
        obj.name = "Vérification"
        assert bpy.ops.export_mesh.atelier_biu(filepath=str(path)) == {"FINISHED"}
        assert json.loads(path.read_bytes())["name"] == obj.name
        original = path.with_suffix(".bin").read_bytes()
        try:
            ext.export_pair(obj, path)
        except FileExistsError:
            pass
        else:
            raise AssertionError("Overwrote a pair")
        assert bpy.ops.import_mesh.atelier_biu(filepath=str(path)) == {"FINISHED"}
        assert bpy.context.active_object is not obj
        assert len(bpy.context.active_object.data.polygons) == 6
        assert path.with_suffix(".bin").read_bytes() == original
    assert bpy.context.workspace.name == before
finally:
    ext.unregister()

for template in ("Empty.blend", "Workspace.blend"):
    assert bpy.ops.wm.open_mainfile(filepath=str(folder / template), load_ui=True, use_scripts=False) == {"FINISHED"}
    assert not list(bpy.data.texts) and not list(bpy.data.libraries)
    assert not [img for img in bpy.data.images if img.packed_file]
    if template == "Workspace.blend":
        assert "Mesh Modeling" in bpy.data.workspaces
    print(template, "objects", len(bpy.data.objects), "texts", len(bpy.data.texts), "linked", len(bpy.data.libraries))
print("Standalone extension and templates PASS")
