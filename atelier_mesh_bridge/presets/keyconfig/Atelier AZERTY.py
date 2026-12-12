# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
import bpy
import runpy
from bl_keymap_utils.io import keyconfig_init_from_data
def keymap():
    prefs = bpy.context.preferences
    prefs.use_preferences_save = False
    prefs.view.show_splash = False
    preset = next(Path(d) / "keymap_data" / "industry_compatible_data.py"
                  for d in bpy.utils.preset_paths("keyconfig")
                  if (Path(d) / "keymap_data" / "industry_compatible_data.py").is_file())
    module = runpy.run_path(str(preset))
    data = module["generate_keymaps"](module["Params"](use_mouse_emulate_3_button=False))
    # Swap the bare keys as pairs, preserving displaced Industry Compatible commands.
    swaps = {"A": "Q", "Q": "A", "Z": "W", "W": "Z"}
    for name, context, content in data:
        if context.get("space_type") != "VIEW_3D" and name not in ("Object Mode","Mesh","Sculpt","Pose","Curve","Armature","Metaball","Lattice"):
            continue
        for operator, event, props in content["items"]:
            if event["type"] in swaps and not any(event.get(k) for k in ("alt","ctrl","shift","oskey","any","key_modifier")):
                event["type"] = swaps[event["type"]]
    resources = Path(__file__).resolve().parents[2]
    runpy.run_path(str(resources / "maya_controls.py"))["register"]()
    runpy.run_path(str(resources / "maya_bindings.py"))["apply"](data)
    configs = bpy.context.window_manager.keyconfigs
    profile = configs.new("Atelier AZERTY")
    keyconfig_init_from_data(profile, data)
    # Blender activates the preset after this file returns.
    prefs.inputs.use_mouse_emulate_3_button = False
    return profile



keymap()