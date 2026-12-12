# BIU1 geometry interchange

Any application can read or write a pair of local files. There is no service or account.
The UTF-8 JSON file contains a string "name" and an array of material names "slots".
The file with the same base name and a .bin suffix contains the geometry. Write JSON last.

All numbers are little endian. Integers are signed 32 bit. Floating point values are IEEE
754 binary32. The arrays follow the header consecutively without padding.

| Block | Record |
| --- | --- |
| Header | Four ASCII bytes BIU1 followed by vertex, polygon, corner and UV layer counts |
| Vertices | X, Y, Z floats in centimetres, Z up, Y reflected relative to Blender |
| Polygons | First corner index and material slot index, both zero based |
| Corners | Vertex index, three normal floats, linear RGBA, then one float pair per UV layer |

First polygon starts at zero. Each polygon ends before the next start or at the total
corner count. Minimum three corners per face. Maximum eight UV layers. Flip V as 1 - V.
Normals use the same Y reflection. When baking transforms with a negative determinant,
reverse each face's corner records. The exporter evaluates modifiers on the active mesh.
Import can recombine compatible triangle pairs into quads. It cannot infer original topology.

## Optional interactive host

The Windows host launches an independent, factory-startup process with auto-execution
disabled, choosing embedded_blender.py via the Python command line. Supply a fresh writable
session directory after the double dash, optionally followed by input.json or a trusted
scene file. The host writes session.json with a unique alphanumeric key and a mode
(blender or maya). The latter selects the AZERTY preset. A ready.json file signals readiness.
A host may write switch.json with a key and an absolute file path. The current draft is
saved per key before switching. Wait for opened.json with the matching key, or error.json.
Create a file named apply to request mesh.json, mesh.bin and source.blend. The JSON
includes the current key. Never apply to a different target. Process one request at
a time and remove acknowledgments when consumed. The optional apply-request.json
lets a keyboard action request the same export. Use cancel-start for an interrupted
startup. Keep this directory private to the current user. Use trusted local inputs only.
The background tool atelier_mesh.py also accepts separate input and output JSON paths.
Neither host protocol is required for File > Import or File > Export.
