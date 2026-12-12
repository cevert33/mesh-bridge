# Mesh Bridge

A Blender add-on for exchanging static meshes with Unreal Engine.

**In development.** Version 1.2.1 supports importing and exporting meshes in Blender. Live editing in Unreal Engine requires the separate Atelier Mesh editor plugin.

[Download](https://github.com/cevert33/mesh-bridge/releases/latest) · [File format](atelier_mesh_bridge/FORMAT.md) · [Report an issue](https://github.com/cevert33/mesh-bridge/issues)

## Features

- Import and export polygon meshes with normals, material slots, vertex colors and up to eight UV maps.
- Rebuild quads from compatible triangle pairs while preserving seams and sharp edges.
- Switch between assets and resume local drafts with the companion editor plugin.
- Use Blender’s default controls or an optional AZERTY preset in the integrated workspace.

## Installation

1. Download `mesh-bridge-1.2.1.zip` under **Assets** on the [release page](https://github.com/cevert33/mesh-bridge/releases/tag/v1.2.1). Keep it zipped.
2. In Blender, open **Edit → Preferences → Get Extensions** and choose **Install from Disk** from the menu.
3. Select the ZIP and enable **Mesh Bridge**.

Tested with Blender 5.2.3 LTS and Unreal Engine 5.8 on Windows x64. This repository contains only the Blender add-on. For the 1.2.0 editor plugin, use the [matching connector](https://github.com/cevert33/mesh-bridge/releases/tag/v1.2.0).

## Usage

**File exchange** — Choose **File → Export → Mesh Bridge** to export the active mesh to a new file. Keep the `.json` and `.bin` files together. To import a mesh, choose **File → Import → Mesh Bridge** and select the JSON file. The Blender file tools run independently.

**Editor integration** — Select the same ZIP in the editor plugin's connector installer. Right-click a Static Mesh and choose **Modifier dans Blender**. Check the target before applying changes. The editor starts a separate Blender session, leaving your usual preferences intact.

Geometry stays on your computer. A saved scene can include objects other than the active mesh. Share only the files you intend to distribute.

## Development

Build the ZIP with `python build.py` using Python 3.11 or later. Run the tests from the repository root with Blender on your PATH.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python Tests/test_extension.py
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python Tests/test_mesh_buffer.py
```

## License

[GNU GPL v3 or later](LICENSE) · Copyright 2026 Martin Plumas. See [notices](atelier_mesh_bridge/NOTICE.txt).

This independent project is not affiliated with or endorsed by Epic Games, the Blender Foundation or Autodesk.
