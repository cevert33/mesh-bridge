# Atelier Mesh Bridge

Exchange meshes on disk using Blender 5.2 and the documented [BIU1 format](atelier_mesh_bridge/FORMAT.md).
The file tools work on their own. An optional Windows session offers a factory-startup
workspace, an AZERTY preset and switching between local assets.

## Download 1.2.0

Open [the extension ZIP](downloads/atelier-mesh-bridge-1.2.0.zip) and choose **Download raw file**.
The [SHA-256 checksum](downloads/atelier-mesh-bridge-1.2.0.zip.sha256) identifies this build.
GitHub's Code menu downloads the entire repository, which has a different layout.

- **Standalone Blender** — Open Preferences > Get Extensions, choose Install from Disk
  in the menu, select this ZIP and enable Atelier Mesh Bridge. File > Import and
  File > Export now contain Atelier Mesh. Pick a fresh name on export and keep the
  JSON and BIN files together. Only the active evaluated mesh is exported.
- **Optional Windows integration** — Choose the same ZIP in your host's connector installer.
  It runs the scripts in a separate Blender process. No changes to the preferences of
  your normal Blender installation are required. The AZERTY profile is opt-in.
  A/Z/E/R select, move, rotate and scale. Tab toggles Object and Edit modes.
- **Privacy** — These scripts use local files. They send no geometry to a server, and do
  not fetch executable code. Drafts and scene snapshots may contain your entire scene.
  Keep them private. Only use trusted files and trusted hosts.

## Development

Run `python build.py` with Python 3.11+ to rebuild the ZIP. The drawing sources in
`atelier_mesh_bridge/artwork` reproduce the icons with PowerShell 7 on Windows.
The two .blend templates are editable in Blender. For automated checks run

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python Tests/test_extension.py
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python Tests/test_mesh_buffer.py
```

## License

Copyright 2026 Martin Plumas. [GNU GPL v3 or later](atelier_mesh_bridge/COPYING).
You may use, modify, share and sell copies under that license. Provide the corresponding
sources and retain the notices when redistributing. See [NOTICE](atelier_mesh_bridge/NOTICE.txt).
This independent project is unaffiliated with the Blender Foundation, Autodesk and Epic Games.
