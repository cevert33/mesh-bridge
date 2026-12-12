# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Session-only Blender controls and evaluated mesh transfer for the Unreal editor tab."""
import ctypes
import json
import os
import sys
import re
import traceback
import runpy
from pathlib import Path
import bpy

sys.dont_write_bytecode = True
job = Path(sys.argv[sys.argv.index("--") + 1])
settings = json.loads((job / "session.json").read_text(encoding="utf-8-sig"))


def publish(name, payload):
    tmp = job / (name + ".tmp")
    tmp.write_text(json.dumps(payload, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, job / name)


PROFILE = "Atelier AZERTY"
preset_folder = Path(__file__).resolve().parent
use_maya = settings.get("mode") == "maya"
buffer = runpy.run_path(str(preset_folder / "mesh_buffer.py"))

def keymap():
    preset = preset_folder / "presets" / "keyconfig" / (PROFILE + ".py")
    if not bpy.utils.keyconfig_set(str(preset)):
        raise RuntimeError("Chargement du profil AZERTY impossible.")
    return bpy.context.window_manager.keyconfigs.active

def export_active():
    obj = bpy.context.active_object
    if obj is None or obj.type != "MESH" or not obj.select_get():
        raise ValueError("Sélectionne un objet maillé dans Blender.")
    obj.update_from_editmode()
    # Maya smooth preview affects the working view; keep that preview in the .blend.
    preview = next((m for m in obj.modifiers if m.type=="SUBSURF" and m.name=="Maya · aperçu" and m.show_viewport),None)
    try:
        if preview:
            preview.show_viewport = False
        payload = buffer["evaluated_mesh"](obj, job / "mesh.bin")
        payload["key"] = current_key
    finally:
        if preview:
            preview.show_viewport = True
    snapshot = str(job / "source.blend")
    if bpy.ops.wm.save_as_mainfile(filepath=snapshot,copy=True) != {"FINISHED"}:
        raise OSError("Écriture de la source .blend impossible.")
    publish("mesh.json",payload)


def watch_editor():
    # A parent HWND can disappear before Unreal dispatches the tab-close callback.
    # Watch the launching process handle, so a reused process ID cannot match.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    windows = ctypes.WinDLL("user32", use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    owner = kernel.OpenProcess(0x00100000, False, os.getppid())
    if not owner:
        return
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
    windows.EnumWindows.argtypes = [callback_type, ctypes.c_void_p]
    windows.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    windows.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    windows.IsWindowVisible.argtypes = [ctypes.c_void_p]
    def check():
        if kernel.WaitForSingleObject(owner, 0) != 0:
            return 1.0
        # A detached Blender window may be displaying its own save confirmation.
        independent = []
        def visit(hwnd, unused):
            pid = ctypes.c_uint32()
            windows.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == os.getpid() and windows.IsWindowVisible(hwnd):
                name = ctypes.create_unicode_buffer(128)
                windows.GetClassNameW(hwnd, name, 128)
                if "GHOST" in name.value:
                    independent.append(hwnd)
            return True
        windows.EnumWindows(callback_type(visit), None)
        if independent:
            kernel.CloseHandle(owner)
            return None
        if bpy.data.is_dirty:
            recovery = str(job / "Recuperation.blend")
            if bpy.ops.wm.save_as_mainfile(filepath=recovery, copy=True) != {"FINISHED"}:
                return 5.0
        kernel.CloseHandle(owner)
        bpy.ops.wm.quit_blender("EXEC_DEFAULT")
        return None
    bpy.app.timers.register(check, first_interval=1.0, persistent=True)


current_key = settings.get("key","niveau")
if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", current_key):
    raise ValueError("Invalid session key")

def frame_active():
    window = bpy.context.window_manager.windows[0]
    area = next((a for a in window.screen.areas if a.type == "VIEW_3D"), None)
    if area and bpy.context.view_layer.objects.active:
        region = next(r for r in area.regions if r.type == "WINDOW")
        with bpy.context.temp_override(window=window, area=area, region=region):
            previous = bpy.context.preferences.view.smooth_view
            try:
                bpy.context.preferences.view.smooth_view = 0
                bpy.ops.view3d.view_selected(use_all_regions=False)
                area.spaces.active.region_3d.view_distance *= 1.35
            finally:
                bpy.context.preferences.view.smooth_view = previous


def load_asset(path):
    raw = path.name == "input.json"
    # Load a real, empty startup document, preserving all UI areas and keymaps.
    location = preset_folder / "Empty.blend" if raw else path
    if bpy.ops.wm.open_mainfile(filepath=str(location), load_ui=False, use_scripts=False) != {"FINISHED"}:
        raise OSError("Impossible d’ouvrir le maillage demandé.")
    if raw:
        buffer["import_asset"](path)
        work = path.with_name("Entree.blend")
        if bpy.ops.wm.save_as_mainfile(filepath=str(work)) != {"FINISHED"}:
            raise OSError("Création du fichier de travail impossible.")
        # Only the session owns its temporary input. Standalone files are never removed.
        if path.resolve().is_relative_to(job.resolve()):
            path.with_suffix(".bin").unlink(missing_ok=True)
            path.unlink(missing_ok=True)


requested_uid = None

def request_apply():
    global requested_uid
    if any((job / name).exists() for name in ("apply", "apply-request.json", "switch.json", "mesh.json")):
        raise ValueError("Un transfert est déjà en cours.")
    publish("apply-request.json", {"key": current_key})
    requested_uid = bpy.context.active_object.session_uid


def switch_asset(request):
    global current_key, requested_uid
    requested_uid = None
    destination = Path(request["file"])
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", request["key"]):
        raise ValueError("Invalid asset key")
    if not destination.is_file():
        raise FileNotFoundError(destination)
    # A full .blend also retains unapplied modifiers and objects other than the active one.
    directory = job / current_key
    directory.mkdir(exist_ok=True)
    draft = directory / "brouillon.blend"
    temporary = directory / "brouillon.tmp.blend"
    if bpy.ops.wm.save_as_mainfile(filepath=str(temporary),copy=True,relative_remap=True) != {"FINISHED"}:
        raise OSError("Impossible de conserver le brouillon courant.")
    os.replace(temporary,draft)
    if use_maya:
        wm = bpy.context.window_manager
        shelf, channels = wm.maya_shelf, wm.maya_channels
    try:
        load_asset(destination)
    except Exception as exc:
        # The previous target stays selected in Unreal until its key is acknowledged.
        try:
            load_asset(draft)
        except Exception:
            traceback.print_exc()
            publish("error.json", {"fatal": True, "error": f"Rouvre l’onglet. Brouillon conservé dans {draft}"})
            return
        raise RuntimeError(f"Ouverture annulée, brouillon restauré. {exc}") from exc
    finally:
        if use_maya:
            bpy.context.window_manager.maya_shelf = shelf
            bpy.context.window_manager.maya_channels = channels
        bpy.app.timers.register(frame_active, first_interval=.08)
    current_key = request["key"]
    publish("opened.json",{"key":current_key})

def poll():
    global requested_uid
    if (job / "cancel-start").exists():
        if bpy.data.is_dirty:
            bpy.ops.wm.save_as_mainfile(filepath=str(job/"Recuperation.blend"),copy=True)
        bpy.ops.wm.quit_blender("EXEC_DEFAULT")
        return None
    switch = job / "switch.json"
    if switch.exists():
        try:
            request = json.loads(switch.read_text(encoding="utf-8-sig"))
            switch.unlink()
            switch_asset(request)
        except Exception as exc:
            switch.unlink(missing_ok=True)
            traceback.print_exc()
            publish("error.json", {"error":str(exc)})
        return 0.2
    flag = job / "apply"
    if flag.exists():
        flag.unlink()
        try:
            expected_uid, requested_uid = requested_uid, None
            if expected_uid is not None and (not bpy.context.active_object or bpy.context.active_object.session_uid != expected_uid):
                raise ValueError("L’objet actif a changé. Vérifie la sélection puis relance l’envoi.")
            export_active()
        except Exception as exc:
            traceback.print_exc()
            publish("error.json", {"error": str(exc)})
    return 0.2


def open_workspace():
    try:
        if (job / "cancel-start").exists():
            bpy.ops.wm.quit_blender("EXEC_DEFAULT")
            return
        sources = sys.argv[sys.argv.index("--") + 2:]
        bpy.context.preferences.use_preferences_save = False
        bpy.context.preferences.view.show_splash = False
        if use_maya:
            bpy.ops.wm.read_homefile(filepath=str(preset_folder / "Workspace.blend"),load_ui=True,use_splash=False)
        if sources:
            load_asset(Path(sources[0]))
        bpy.app.timers.register(ready,first_interval=0.2)
    except Exception as exc:
        traceback.print_exc()
        publish("error.json", {"error": str(exc)})


def ready():
    try:
        if use_maya:
            bpy.utils.register_preset_path(str(preset_folder))
            profile = keymap()
            runpy.run_path(str(preset_folder / "maya_layout.py"), init_globals={"request_apply": request_apply})["install"]()
        else:
            profile = bpy.context.window_manager.keyconfigs.active
        frame_active()
        tools = {}
        for km in profile.keymaps:
            if km.name == "Object Mode":
                for item in km.keymap_items:
                    if item.idname == "wm.tool_set_by_id" and item.type in {"A","Z","E","R"}:
                        tools[item.type] = item.properties.name
        publish("ready.json",dict(version=bpy.app.version_string,keymap=profile.name,tools=tools,background=bpy.app.background))
        # Blender may complete startup preferences after the first timer event.
        # Keep the workshop profile through that initial transition.
        attempts = 0
        def settle():
            nonlocal attempts
            configs = bpy.context.window_manager.keyconfigs
            if configs.active.name != PROFILE:
                keymap()
            attempts += 1
            return 0.4 if attempts < 16 else None
        if use_maya:
            bpy.app.timers.register(settle, first_interval=0.25)
        watch_editor()
        bpy.app.timers.register(poll,persistent=True)
        if settings.get("test"):
            bpy.context.preferences.view.use_save_prompt = False
            run_keyboard_check()
    except Exception as exc:
        traceback.print_exc()
        publish("error.json", {"error": str(exc)})
    return None

def run_keyboard_check():
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    events = []
    class WM_OT_atelier_event_probe(bpy.types.Operator):
        bl_idname = "wm.atelier_event_probe"
        bl_label = "Atelier input check"
        def invoke(self,context,event):
            context.window_manager.modal_handler_add(self)
            return {"RUNNING_MODAL"}
        def modal(self,context,event):
            if event.type in {"Z","E","R","A"}:
                events.append((event.type,event.value,event.mouse_x,event.mouse_y,context.area.type if context.area else None))
            if (job / "keyboard.json").exists():
                return {"CANCELLED"}
            return {"PASS_THROUGH"}
    bpy.utils.register_class(WM_OT_atelier_event_probe)
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.wm.atelier_event_probe("INVOKE_DEFAULT")
    checks = [("Z", "builtin.move"), ("E", "builtin.rotate"), ("R", "builtin.scale"), ("A", "builtin.select_box")]
    if not use_maya:
        checks = []
    checks.extend([("TAB","EDIT_MESH"),("TAB","OBJECT")])
    tabs=[]
    results = {}
    index = 0
    sent = False
    def step():
        nonlocal index, sent
        x, y = region.x + region.width // 2, region.y + region.height // 2
        if index == len(checks):
            bpy.ops.screen.screenshot(filepath=str(job/("maya-interface.png" if use_maya else "blender-interface.png")))
            publish("diagnostic.json",dict(events=events,active=bpy.context.window_manager.keyconfigs.active.name,mode=bpy.context.mode,screen=window.screen.name,area=[area.x,area.y,area.width,area.height],region=[region.x,region.y,region.width,region.height]))
            if settings.get("key") != "niveau" and bpy.context.active_object and bpy.context.active_object.name.startswith("QA_Mesh_"):
                bpy.context.active_object.location.x += 0.25
            publish("tabs.json",{"modes":tabs,"channel_box":hasattr(bpy.types,"MAYA_PT_channel_box"),"shelf":hasattr(bpy.types,"MAYA_OT_shelf_events"),"workspace":window.workspace.name,"faces":[len(p.vertices) for p in bpy.context.active_object.data.polygons] if bpy.context.active_object and bpy.context.active_object.type=="MESH" else []})
            publish("keyboard.json",results)
            return None
        key, expected = checks[index]
        if sent:
            tool = window.workspace.tools.from_space_view3d_mode("OBJECT", create=False)
            if key=="TAB": tabs.append(bpy.context.mode)
            else: results[key] = tool.idname if tool else None
            sent = False
            index += 1
        else:
            window.cursor_warp(x,y)
            window.event_simulate(type="MOUSEMOVE",value="NOTHING",x=x,y=y)
            window.event_simulate(type=key,value="PRESS",x=x,y=y)
            window.event_simulate(type=key,value="RELEASE",x=x,y=y)
            sent = True
        return 0.35
    bpy.app.timers.register(step,first_interval=5)

bpy.app.timers.register(open_workspace,first_interval=0.25)
