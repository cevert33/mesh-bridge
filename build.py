# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Create the deterministic offline ZIP. Python 3.11 or later, standard library only."""
import hashlib
from pathlib import Path
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "atelier_mesh_bridge"
VERSION = tomllib.loads((SOURCE / "blender_manifest.toml").read_text("utf-8"))["version"]
ZIP = ROOT / "downloads" / f"atelier-mesh-bridge-{VERSION}.zip"
SOURCES = {"COPYING", "NOTICE.txt", "FORMAT.md", "blender_manifest.toml", "__init__.py",
           "atelier_mesh.py", "embedded_blender.py", "mesh_buffer.py", "Empty.blend",
           "Workspace.blend", "maya_layout.py", "maya_controls.py", "maya_bindings.py",
           "presets/keyconfig/Atelier AZERTY.py", "artwork/icons0.ps1", "artwork/icons1.ps1"}
ICONS = set("bad bevel bridge build center circle combine cone cube curve cut cylinder edge extrude face flip four frame freeze hard holes inset key loop merge mirror move pack plane quad recalc rotate scale seam select separate sew smart snap soft sphere torus tri uv uveditor uvscale vertex weld".split())
FILES = sorted(SOURCES | {f"maya_icons/{icon}.png" for icon in ICONS})


def build():
    ZIP.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", compression=zipfile.ZIP_STORED) as target:
        for name in FILES:
            path = SOURCE / name
            if not path.resolve().is_relative_to(SOURCE.resolve()) or path.is_symlink():
                raise ValueError(name)
            data = path.read_bytes()
            if path.suffix not in (".png", ".blend"):
                data = data.replace(b"\r\n", b"\n")
            if path.suffix in (".py", ".ps1") and b"SPDX-License-Identifier: GPL-3.0-or-later" not in data:
                raise ValueError(name)
            if path.suffix == ".py":
                compile(data, name, "exec")
            info = zipfile.ZipInfo(name, (2026, 12, 12, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            target.writestr(info, data)
    with zipfile.ZipFile(ZIP) as z:
        if z.namelist() != FILES or z.testzip() is not None:
            raise RuntimeError("Invalid archive")
    digest = hashlib.sha256(ZIP.read_bytes()).hexdigest()
    ZIP.with_suffix(".zip.sha256").write_text(f"{digest}  {ZIP.name}\n", encoding="ascii", newline="\n")
    print(ZIP.name, digest, len(FILES), "files")


if __name__ == "__main__":
    build()
