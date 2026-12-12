# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Regression test. Run with blender --background --factory-startup --python-exit-code 1 --python Tests/test_mesh_buffer.py"""
import json
from pathlib import Path
import runpy
import tempfile

import bpy
import numpy as np


def main():
    if not bpy.app.background:
        raise RuntimeError("Run as a background Blender test only.")
    api = runpy.run_path(str(Path(__file__).resolve().parents[1] / "atelier_mesh_bridge" / "mesh_buffer.py"))
    with tempfile.TemporaryDirectory(prefix="Atelier Mesh-") as directory:
        path = Path(directory) / "mesh.bin"
        manifest = path.with_suffix(".json")

        def export(obj):
            meta = api["evaluated_mesh"](obj, path)
            manifest.write_text(json.dumps(meta), encoding="utf-8")
            return api["read_buffer"](path)

        def restore():
            return api["import_asset"](manifest)

        bpy.ops.mesh.primitive_cube_add()
        obj = bpy.context.active_object
        obj.rotation_euler = (.35, .9, -.15)
        obj.scale = (-1, 2, .5)
        obj.location = (1, 2, -3)
        obj.data.materials.append(bpy.data.materials.new("A"))
        obj.data.materials.append(bpy.data.materials.new("B"))
        obj.data.polygons[0].material_index = 1
        for _ in range(7):
            obj.data.uv_layers.new()
        color = obj.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        for idx, item in enumerate(color.data):
            item.color = (.5, idx / 10, .25, 1)
        verts, faces, corners = export(obj)
        assert np.allclose(verts.mean(axis=0), [100, -200, -300], atol=.0001)
        assert list(corners["v"][:4]) == list(reversed(obj.data.polygons[0].vertices))
        assert np.allclose(np.linalg.norm(corners["n"], axis=1), 1)
        assert np.allclose(corners["rgba"][:, 1], corners["v"] / 10)
        other = restore()
        assert len(other.data.uv_layers) == 8
        xyz, groups, loops = export(other)
        assert np.allclose(xyz, verts, atol=.0001)
        assert np.array_equal(groups, faces)
        assert np.array_equal(corners["v"], loops["v"])
        for attr in ("rgba", "uv", "n"):
            assert np.allclose(corners[attr], loops[attr], atol=.0002), attr

        bpy.ops.mesh.primitive_plane_add()
        plane = bpy.context.active_object
        plane.modifiers.new("Triangles", "TRIANGULATE")
        export(plane)
        assert len(restore().data.polygons) == 1
        for test in ("uv", "color", "normal", "material"):
            xyz, groups, loops = export(plane)
            if test == "uv":
                loops["uv"][3:, :, 0] += .2
            elif test == "color":
                loops["rgba"][3:, 1] = 0
            elif test == "normal":
                loops["n"][3:, 0] = .25
            elif test == "material":
                groups[1, 1] = 1
                manifest.write_text(json.dumps({"name": "Plane", "slots": ["A", "B"]}), encoding="utf-8")
            with path.open("r+b") as output:
                output.seek(api["HEADER"].size)
                for part in (xyz, groups, loops):
                    part.tofile(output)
            assert len(restore().data.polygons) == 2, test
        valid = path.read_bytes()
        for malformed in (valid[:-1], b"BIU9" + valid[4:]):
            path.write_bytes(malformed)
            try:
                api["read_buffer"](path)
            except ValueError:
                continue
            raise AssertionError("Invalid buffer accepted")
    print("Atelier Mesh mesh transfer PASS")


if __name__ == "__main__":
    main()
