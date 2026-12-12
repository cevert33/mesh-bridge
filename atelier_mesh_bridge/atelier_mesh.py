# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Blender background worker. All geometry crosses the process boundary in local space."""
import json
import re
import sys
import traceback
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


def vec(p):
    return Vector((p["x"], -p["y"], p["z"])) / 100


def xyz(v):
    return dict(x=v.x, y=-v.y, z=v.z)


def components(value):
    if isinstance(value, dict):
        return {k.lower(): v for k, v in value.items()}
    return {k.lower(): float(v) for k, v in re.findall(r"([XYZRGBA])=([-+.0-9eE]+)", value)}


def assemble(model, slots, recover=False):
    for f in model["faces"]:
        for c in f["corners"]:
            c["uv"] = [components(u) for u in c.get("uv", c.get("uV", []))]
            c["color"] = components(c["color"])
    model["verts"] = [components(p) for p in model["verts"]]
    bm = bmesh.new()
    verts = [bm.verts.new(vec(p)) for p in model["verts"]]
    colors = bm.loops.layers.float_color.new("Color")
    normals = bm.loops.layers.float_vector.new("atelier_source_normal") if recover else None
    channels = max((len(c.get("uv", [])) for f in model["faces"] for c in f["corners"]), default=0)
    uvs = [bm.loops.layers.uv.new(f"UV{i}") for i in range(channels)]
    for face in model["faces"]:
        corners = face["corners"]
        f = bm.faces.new([verts[c["v"]] for c in corners])
        f.material_index = face["material"]
        for loop, corner in zip(f.loops, corners):
            if normals is not None:
                n = components(corner["normal"])
                loop[normals] = (n["x"], -n["y"], n["z"])
            for layer, uv in zip(uvs, corner.get("uv", [])):
                loop[layer].uv = (uv["x"], 1 - uv["y"])
            col = corner["color"]
            loop[colors] = [col[k] for k in ("r", "g", "b", "a")]
    bm.normal_update()
    if recover:
        # Protect discontinuities across every UV set and both ends of each edge.
        for edge in bm.edges:
            if not edge.is_manifold:
                continue
            left, right = edge.link_faces
            for vertex in edge.verts:
                a = next(loop for loop in left.loops if loop.vert == vertex)
                b = next(loop for loop in right.loops if loop.vert == vertex)
                if ((a[normals] - b[normals]).length_squared > 1e-8
                    or any(abs(x-y)>1e-6 for x,y in zip(a[colors], b[colors]))
                    or any((a[layer].uv-b[layer].uv).length_squared > 1e-12 for layer in uvs)):
                    edge.smooth = False
                    break
        triangles = [face for face in bm.faces if len(face.verts) == 3]
        if len(triangles) > 1:
            bmesh.ops.join_triangles(bm, faces=triangles, cmp_sharp=True, cmp_seam=True,
                cmp_materials=True, cmp_uvs=True, angle_face_threshold=0.035, angle_shape_threshold=0.9)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    return bm, colors, uvs


def loop_cut(bm, start, fraction):
    # Propagate through opposite edges of quads. Keep their orientation consistent.
    direction = {start: start.verts[0]}
    pending = [start]
    splits = {}
    while pending:
        e = pending.pop()
        for f in e.link_faces:
            if f in splits or len(f.verts) != 4:
                continue
            loop = next(l for l in f.loops if l.edge == e)
            opposite = loop.link_loop_next.link_loop_next
            other = opposite.edge
            aligned = opposite.link_loop_next.vert if loop.vert == direction[e] else opposite.vert
            if other in direction and aligned != direction[other]:
                raise ValueError("Boucle non orientable.")
            splits[f] = (e, other)
            if other not in direction:
                direction[other] = aligned
                pending.append(other)
    if not splits:
        raise ValueError("Une boucle exige au moins une face quadrangulaire adjacente.")
    points = {e: bmesh.utils.edge_split(e, v, fraction)[1] for e, v in direction.items()}
    for f, (a, b) in splits.items():
        bmesh.utils.face_split(f, points[a], points[b])
    return list(points.values())


def run(req):
    bm, colors, uvs = assemble(req["model"], req["slots"], req.get("recoverQuads", False))
    op = req["operation"]
    selected = []
    kind = "vertex"
    if op == "save":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mesh = bpy.data.meshes.new(req["name"])
        bm.to_mesh(mesh)
        normals = mesh.attributes.get("atelier_source_normal")
        if normals is not None:
            directions = [tuple(item.vector) for item in normals.data]
            mesh.attributes.remove(normals)
            if any(any(n) for n in directions):
                for polygon in mesh.polygons:
                    polygon.use_smooth = True
                mesh.normals_split_custom_set(directions)
        obj = bpy.data.objects.new(req["name"], mesh)
        bpy.context.scene.collection.objects.link(obj)
        for slot in req["slots"]:
            mesh.materials.append(bpy.data.materials.new(slot or "Material"))
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.context.preferences.filepaths.save_version = 0
        if bpy.ops.wm.save_as_mainfile(filepath=req["output"]) != {"FINISHED"}:
            raise OSError("Écriture Blender impossible.")
        bm.free()
        return {"ok": True}
    if op == "extrude":
        faces = [bm.faces[i] for i in req["faces"]]
        if not faces:
            raise ValueError("Sélectionne une face.")
        axis = sum((f.normal * f.calc_area() for f in faces), Vector((0, 0, 0)))
        if axis.length < 1e-12:
            raise ValueError("La sélection ne possède pas de normale commune.")
        region = set(faces) | {edge for f in faces for edge in f.edges} | {v for f in faces for v in f.verts}
        geom = bmesh.ops.extrude_face_region(bm, geom=list(region))["geom"]
        vertices = [v for v in geom if isinstance(v, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=vertices, vec=axis.normalized() * req["amount"] / 100)
        selected = [f for f in geom if isinstance(f, bmesh.types.BMFace)]
        kind = "face"
    elif op == "quads":
        faces = [bm.faces[i] for i in req["faces"] if len(bm.faces[i].verts) == 3]
        if len(faces) < 2:
            raise ValueError("Sélectionne au moins deux triangles voisins.")
        result = bmesh.ops.join_triangles(bm, faces=faces, angle_face_threshold=0.035,
                                          angle_shape_threshold=0.9, cmp_materials=True,
                                          cmp_uvs=True, cmp_seam=True, cmp_sharp=True)
        selected = list(result["faces"])
        kind = "face"
        if not any(len(f.verts) == 4 for f in selected):
            raise ValueError("Aucune paire de triangles compatible.")
    elif op in ("bevel", "loop"):
        edges = [bm.edges.get((bm.verts[a], bm.verts[b])) for a, b in req["edges"]]
        if not edges or None in edges:
            raise ValueError("Sélectionne une arête.")
        if op == "bevel":
            if req["amount"] <= 0:
                raise ValueError("La largeur doit être positive.")
            result = bmesh.ops.bevel(bm, geom=edges, offset=req["amount"] / 100,
                                     segments=req["segments"], affect="EDGES", clamp_overlap=True)
            selected = list(result["faces"])
            if not selected:
                raise ValueError("Biseau impossible pour cette sélection.")
            kind = "face"
        else:
            if len(edges) != 1:
                raise ValueError("Sélectionne une seule arête pour insérer la boucle.")
            selected = loop_cut(bm, edges[0], req["fraction"])
    else:
        raise ValueError(op)
    bm.normal_update()
    bm.verts.index_update()
    bm.faces.index_update()
    faces_out = []
    for f in bm.faces:
        corners = []
        for l in f.loops:
            rgba = l[colors]
            corners.append(dict(v=l.vert.index, normal=xyz(f.normal),
                                color=dict(zip(("r", "g", "b", "a"), rgba)),
                                uv=[dict(x=l[layer].uv.x, y=1-l[layer].uv.y) for layer in uvs]))
        faces_out.append(dict(material=f.material_index, corners=corners))
    out = dict(ok=True, model=dict(verts=[xyz(v.co * 100) for v in bm.verts], faces=faces_out),
               kind=kind, selection=[elem.index for elem in selected if elem.is_valid])
    bm.free()
    return out


if __name__ == "__main__":
    src, dst = map(Path, sys.argv[sys.argv.index("--") + 1:])
    try:
        answer = run(json.loads(src.read_text(encoding="utf-8-sig")))
    except Exception as exc:
        traceback.print_exc()
        answer = dict(ok=False, error=str(exc))
    dst.write_text(json.dumps(answer, allow_nan=False), encoding="utf-8")
