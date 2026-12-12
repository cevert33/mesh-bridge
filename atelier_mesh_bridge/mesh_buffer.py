# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""BIU1 file exchange. See FORMAT.md for the layout."""
import json
import struct
from pathlib import Path
import bpy
import bmesh
import numpy as np

HEADER = struct.Struct("<4s4i")


def loop_dtype(count):
    return np.dtype([("v", "<i4"), ("n", "<f4", 3), ("rgba", "<f4", 4), ("uv", "<f4", (count, 2))])


def read_array(collection, prop, width=1, dtype=np.float32):
    data = np.empty(len(collection) * width, dtype=dtype)
    collection.foreach_get(prop, data)
    return data.reshape(-1, width) if width > 1 else data


def write_array(collection, prop, values):
    collection.foreach_set(prop, np.ascontiguousarray(values).ravel())


def evaluated_mesh(obj, path):
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    evaluated = obj.evaluated_get(deps)
    mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=deps)
    try:
        nv, nf, nl = len(mesh.vertices), len(mesh.polygons), len(mesh.loops)
        if not nf:
            raise ValueError("Le maillage ne contient aucune face.")
        layers = list(mesh.uv_layers)[:8]
        matrix = evaluated.matrix_world.copy()
        local = read_array(mesh.vertices, "co", 3)
        world = np.asarray(matrix, dtype=np.float32)
        verts = (local @ world[:3, :3].T + world[:3, 3]) * np.array([100, -100, 100], np.float32)
        faces = np.empty((nf, 2), dtype=np.int32)
        faces[:, 0] = read_array(mesh.polygons, "loop_start", dtype=np.int32)
        faces[:, 1] = read_array(mesh.polygons, "material_index", dtype=np.int32)
        loops = np.empty(nl, dtype=loop_dtype(len(layers)))
        loops["v"] = read_array(mesh.loops, "vertex_index", dtype=np.int32)
        normal_matrix = np.asarray(matrix.to_3x3().inverted_safe(), dtype=np.float32)
        normals = read_array(mesh.corner_normals, "vector", 3) @ normal_matrix
        lengths = np.linalg.norm(normals, axis=1)
        normals /= np.where(lengths > 1e-20, lengths, 1)[:, None]
        normals[:, 1] *= -1
        loops["n"] = normals
        colors = mesh.color_attributes.active_color
        if colors and colors.domain in {"POINT", "CORNER"}:
            values = read_array(colors.data, "color", 4)
            loops["rgba"] = values[loops["v"]] if colors.domain == "POINT" else values
        else:
            loops["rgba"] = 1.0
        for channel, layer in enumerate(layers):
            uv = read_array(layer.uv, "vector", 2)
            uv[:, 1] = 1 - uv[:, 1]
            loops["uv"][:, channel] = uv
        if matrix.to_3x3().determinant() < 0:
            starts = faces[:, 0]
            sizes = np.diff(np.append(starts, nl))
            order = np.repeat(starts * 2 + sizes - 1, sizes) - np.arange(nl)
            loops = loops[order]
        with Path(path).open("wb") as stream:
            stream.write(HEADER.pack(b"BIU1", nv, nf, nl, len(layers)))
            verts.tofile(stream)
            faces.tofile(stream)
            loops.tofile(stream)
        return dict(name=obj.name, slots=[m.name if m else "Material" for m in mesh.materials])
    finally:
        evaluated.to_mesh_clear()


def read_buffer(path):
    path = Path(path)
    with path.open("rb") as stream:
        magic, nv, nf, nl, nu = HEADER.unpack(stream.read(HEADER.size))
        if (magic != b"BIU1" or not 0 <= nu <= 8 or nv < 3 or nf < 1 or nl < nf * 3 or
            path.stat().st_size != HEADER.size + nv * 12 + nf * 8 + nl * (32 + 8 * nu)):
            raise ValueError("Taille ou version du maillage invalide.")
        verts = np.fromfile(stream, "<f4", nv * 3).reshape(-1, 3)
        faces = np.fromfile(stream, "<i4", nf * 2).reshape(-1, 2)
        loops = np.fromfile(stream, loop_dtype(nu), nl)
    if (faces[0, 0] or np.any(np.diff(np.append(faces[:, 0], nl)) < 3) or
        faces[:, 1].min() < 0 or faces[:, 1].max() > 32767 or
        loops["v"].min() < 0 or loops["v"].max() >= nv or
        not all(np.isfinite(a).all() for a in (verts, loops["n"], loops["rgba"], loops["uv"]))):
        raise ValueError("Indices ou coordonnées invalides dans la géométrie source.")
    return verts, faces, loops


def protect_edges(mesh, faces, loops):
    # Compare both ends of each oppositely wound manifold edge before joining.
    edges = read_array(mesh.loops, "edge_index", dtype=np.int32)
    order = np.argsort(edges, kind="stable")
    pairs = np.flatnonzero(edges[order[:-1]] == edges[order[1:]])
    left, right = order[pairs], order[pairs + 1]
    after = np.arange(1, len(loops) + 1)
    after[np.roll(faces[:, 0], -1) - 1] = faces[:, 0]
    v = loops["v"]
    sharp = (v[left] != v[after[right]]) | (v[right] != v[after[left]])
    seam = np.zeros(len(left), dtype=bool)
    for a, b in ((left, after[right]), (after[left], right)):
        sharp |= np.sum((loops["n"][a] - loops["n"][b]) ** 2, axis=1) > 1e-8
        seam |= np.any(np.abs(loops["rgba"][a] - loops["rgba"][b]) > 1e-6, axis=1)
        for channel in range(loops["uv"].shape[1]):
            uvs = loops["uv"][:, channel]
            seam |= np.sum((uvs[a] - uvs[b]) ** 2, axis=1) > 1e-12
    for attr, mask in (("use_edge_sharp", sharp), ("use_seam", seam)):
        if mask.any():
            marks = np.zeros(len(mesh.edges), dtype=bool)
            marks[edges[left[mask]]] = True
            write_array(mesh.edges, attr, marks)


def import_asset(manifest):
    meta = json.loads(manifest.read_text(encoding="utf-8-sig"))
    verts, faces, loops = read_buffer(manifest.with_suffix(".bin"))
    mesh = bpy.data.meshes.new(meta["name"])
    for slot in meta["slots"]:
        mesh.materials.append(bpy.data.materials.new(slot or "Material"))
    mesh.vertices.add(len(verts))
    mesh.loops.add(len(loops))
    mesh.polygons.add(len(faces))
    verts *= np.array([.01, -.01, .01], dtype=np.float32)
    write_array(mesh.vertices, "co", verts)
    write_array(mesh.loops, "vertex_index", loops["v"])
    write_array(mesh.polygons, "loop_start", faces[:, 0])
    write_array(mesh.polygons, "material_index", faces[:, 1])
    mesh.update(calc_edges=True)
    if mesh.validate(verbose=False):
        raise ValueError("Faces dégénérées dans le LOD 0. Corrige le maillage avant l’ouverture.")
    color = mesh.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
    write_array(color.data, "color", loops["rgba"])
    for channel in range(loops["uv"].shape[1]):
        uv = mesh.uv_layers.new(name=f"UV{channel}", do_init=False)
        coords = loops["uv"][:, channel]
        coords[:, 1] = 1 - coords[:, 1]
        write_array(uv.uv, "vector", coords)
    loops["n"][:, 1] *= -1
    has_normals = np.any(loops["n"])
    if has_normals:
        attr = mesh.attributes.new("atelier_source_normal", "FLOAT_VECTOR", "CORNER")
        write_array(attr.data, "vector", loops["n"])
    if np.count_nonzero(np.diff(np.append(faces[:, 0], len(loops))) == 3) > 1:
        protect_edges(mesh, faces, loops)
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            triangles = [face for face in bm.faces if len(face.verts) == 3]
            bmesh.ops.join_triangles(bm, faces=triangles, cmp_sharp=True, cmp_seam=True,
                cmp_materials=True, cmp_uvs=True, angle_face_threshold=.035, angle_shape_threshold=.9)
            bm.to_mesh(mesh)
        finally:
            bm.free()
    if has_normals:
        attr = mesh.attributes["atelier_source_normal"]
        directions = read_array(attr.data, "vector", 3)
        mesh.attributes.remove(attr)
        write_array(mesh.polygons, "use_smooth", np.ones(len(mesh.polygons), dtype=bool))
        mesh.normals_split_custom_set(directions)
    obj = bpy.data.objects.new(meta["name"], mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj
