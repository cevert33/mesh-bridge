# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Maya gestures that need more than a single Blender operator."""
import ctypes
import time
import bpy
from bpy.props import StringProperty, BoolProperty, IntProperty, FloatVectorProperty
from mathutils import Matrix, Vector, Euler

class MAYA_OT_component(bpy.types.Operator):
    bl_idname = "maya.component"
    bl_label = "Composants AZERTY"
    kind: StringProperty()

    @classmethod
    def poll(cls, ctx):
        return ctx.active_object is not None and ctx.active_object.type == "MESH"

    def execute(self, ctx):
        if self.kind == "RETURN_EDIT":
            ctx.area.type="VIEW_3D"
        elif self.kind == "TOGGLE":
            bpy.ops.object.mode_set(mode="OBJECT" if ctx.mode == "EDIT_MESH" else "EDIT")
        elif self.kind in ("OBJECT","RETURN_OBJECT"):
            if self.kind == "RETURN_OBJECT":
                ctx.area.type = "VIEW_3D"
            bpy.ops.object.mode_set(mode="OBJECT")
        else:
            if ctx.mode != "EDIT_MESH":
                bpy.ops.object.mode_set(mode="EDIT")
            if self.kind in ("UV", "ISLAND"):
                ctx.tool_settings.use_uv_select_sync = False
                ctx.tool_settings.uv_select_mode = "ISLAND" if self.kind == "ISLAND" else "VERTEX"
                ctx.area.ui_type = "UV"
            elif self.kind == "MULTI":
                ctx.tool_settings.mesh_select_mode = (True, True, True)
            else:
                bpy.ops.mesh.select_mode(type=self.kind)
        return {"FINISHED"}


class MAYA_MT_components(bpy.types.Menu):
    bl_idname = "MAYA_MT_components"
    bl_label = "Sélection AZERTY"
    def draw(self, ctx):
        pie = self.layout.menu_pie()
        for label, kind in (("Sommet","VERT"),("Arête","EDGE"),("Face","FACE"),("Objet","OBJECT"),("UV","UV"),("Multi-composants","MULTI"),("Îlot UV","ISLAND")):
            pie.operator("maya.component",text=label).kind = kind


class MAYA_MT_hotbox(bpy.types.Menu):
    bl_idname = "MAYA_MT_hotbox"
    bl_label = "Hotbox de modélisation"
    def draw(self, ctx):
        pie = self.layout.menu_pie()
        if hasattr(bpy.types,"MAYA_MT_workbench_mesh"):
            for name,title in (("view","View"),("create","Create"),("select","Select"),("modify","Modify"),
                               ("mesh","Mesh"),("edit_mesh","Edit Mesh"),("mesh_tools","Mesh Tools"),("uv","UV")):
                pie.menu("MAYA_MT_workbench_"+name,text=title)
            return
        for label, name in (("Vue","VIEW3D_MT_view"),("Objet","VIEW3D_MT_object"),
                            ("Sélection","VIEW3D_MT_select_edit_mesh" if ctx.mode=="EDIT_MESH" else "VIEW3D_MT_select_object"),
                            ("Ajouter","VIEW3D_MT_mesh_add")):
            pie.menu(name,text=label)
        pie.operator("wm.call_menu_pie",text="Composants").name = "MAYA_MT_components"
        if ctx.mode=="EDIT_MESH":
            for title, menu in (("Sommets","VIEW3D_MT_edit_mesh_vertices"),("Arêtes","VIEW3D_MT_edit_mesh_edges"),("Faces","VIEW3D_MT_edit_mesh_faces")):
                pie.menu(menu,text=title)


class MAYA_OT_space(bpy.types.Operator):
    bl_idname = "maya.space"
    bl_label = "Quatre vues / hotbox"
    def invoke(self, ctx, event):
        self.started = time.monotonic()
        self.timer = ctx.window_manager.event_timer_add(0.06,window=ctx.window)
        ctx.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}
    def cancel(self, ctx):
        ctx.window_manager.event_timer_remove(self.timer)
    def modal(self, ctx, event):
        if event.type in {"ESC","WINDOW_DEACTIVATE"}:
            self.cancel(ctx)
            return {"CANCELLED"}
        if event.type=="TIMER" and time.monotonic()-self.started >= 0.27:
            self.cancel(ctx)
            bpy.ops.wm.call_menu_pie("INVOKE_DEFAULT",name="MAYA_MT_hotbox")
            return {"FINISHED"}
        if event.type=="SPACE" and event.value=="RELEASE":
            self.cancel(ctx)
            bpy.ops.screen.region_quadview()
            return {"FINISHED"}
        return {"RUNNING_MODAL"}


class MAYA_OT_hold(bpy.types.Operator):
    bl_idname = "maya.hold"
    bl_label = "Modificateur temporaire"
    setting: StringProperty()
    def invoke(self, ctx, event):
        ts = ctx.tool_settings
        previous = {}
        if self.setting == "PIVOT":
            if ctx.mode!="OBJECT":
                return {"CANCELLED"}
            changes = {"use_transform_data_origin":True}
        else:
            changes = {"snap_elements":{self.setting},"use_snap":True}
        for name, value in changes.items():
            previous[name] = getattr(ts,name)
            setattr(ts,name,value)
        # Native transform tools own the release event during a gizmo drag.
        # Read only the initiating modifier until it is released.
        vk = ord(event.type)
        def release():
            if ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000:
                return 0.025
            try:
                for name, value in previous.items():
                    setattr(ts,name,value)
            except ReferenceError:
                pass
            return None
        bpy.app.timers.register(release,first_interval=0.035)
        return {"FINISHED"}


class MAYA_OT_duplicate(bpy.types.Operator):
    bl_idname = "maya.duplicate"
    bl_label = "Duplication AZERTY"
    bl_options = {"REGISTER","UNDO"}
    variant: StringProperty(default="NORMAL")
    instances: BoolProperty(name="Partager le maillage",default=False)
    count: IntProperty(name="Nombre de copies",default=1,min=1,max=1000)
    offset: FloatVectorProperty(name="Translation",subtype="TRANSLATION",size=3)
    rotation: FloatVectorProperty(name="Rotation",subtype="EULER",size=3)
    scale: FloatVectorProperty(name="Échelle",subtype="XYZ",size=3,default=(1,1,1))
    # Session only. Track a matrix by Blender's session UID, never by an object pointer.
    last_uid = None
    original = None
    @classmethod
    def poll(cls,ctx):
        return ctx.mode=="OBJECT" and ctx.active_object in ctx.selected_editable_objects
    def draw(self,ctx):
        for name in ("instances","count","offset","rotation","scale"):
            self.layout.prop(self,name)
    def invoke(self,ctx,event):
        if self.variant=="SPECIAL":
            return ctx.window_manager.invoke_props_dialog(self,width=340)
        return self.execute(ctx)
    def execute(self,ctx):
        cls=type(self)
        base=ctx.active_object.matrix_world.copy()
        delta=Matrix.Identity(4)
        repeat=self.variant=="REPEAT" and cls.last_uid==ctx.active_object.session_uid and cls.original is not None
        if repeat:
            delta=base @ cls.original.inverted_safe()
        for i in range(self.count if self.variant=="SPECIAL" else 1):
            base=ctx.active_object.matrix_world.copy()
            if self.variant=="SPECIAL":
                center=Matrix.Translation(base.translation)
                local=Matrix.LocRotScale(Vector(self.offset),Euler(self.rotation).to_quaternion(),Vector(self.scale))
                delta=center @ local @ center.inverted_safe()
            if bpy.ops.object.duplicate(linked=self.variant=="SPECIAL" and self.instances)!={"FINISHED"}:
                return {"CANCELLED"}
            copies=set(ctx.selected_editable_objects)
            for obj in copies:
                if obj.parent not in copies:
                    obj.matrix_world=delta @ obj.matrix_world
            ctx.view_layer.update()
        cls.original=base
        cls.last_uid=ctx.active_object.session_uid
        return {"FINISHED"}

class MAYA_OT_group(bpy.types.Operator):
    bl_idname = "maya.group"
    bl_label = "Grouper sous un parent"
    bl_options = {"REGISTER","UNDO"}
    @classmethod
    def poll(cls, ctx):
        return ctx.mode=="OBJECT" and bool(ctx.selected_editable_objects)
    def execute(self, ctx):
        selected = set(ctx.selected_editable_objects)
        def has_selected_ancestor(obj):
            ancestor = obj.parent
            while ancestor:
                if ancestor in selected:
                    return True
                ancestor = ancestor.parent
            return False
        roots = [o for o in selected if not has_selected_ancestor(o)]
        parent = roots[0].parent if all(o.parent==roots[0].parent for o in roots) else None
        group = bpy.data.objects.new("Groupe",None)
        ctx.collection.objects.link(group)
        group.parent = parent
        ctx.view_layer.update()
        for obj in roots:
            matrix = obj.matrix_world.copy()
            obj.parent = group
            obj.matrix_world = matrix
        bpy.ops.object.select_all(action="DESELECT")
        ctx.view_layer.objects.active = group
        group.select_set(True)
        return {"FINISHED"}


class MAYA_OT_workspace(bpy.types.Operator):
    bl_idname = "maya.workspace"
    bl_label = "Espace de travail"
    workspace: StringProperty()
    def execute(self, ctx):
        target = bpy.data.workspaces.get("Mesh Modeling") if self.workspace=="Modeling" else None
        target = target or bpy.data.workspaces.get(self.workspace)
        if not target:
            self.report({"INFO"}, "Espace absent de ce fichier : " + self.workspace)
            return {"CANCELLED"}
        ctx.window.workspace = target
        return {"FINISHED"}


class MAYA_OT_preview(bpy.types.Operator):
    bl_idname = "maya.preview"
    bl_label = "Aperçu de lissage"
    bl_options = {"REGISTER","UNDO"}
    level: StringProperty()
    @classmethod
    def poll(cls, ctx):
        return ctx.active_object is not None and ctx.active_object.type=="MESH"
    def execute(self, ctx):
        for obj in ctx.selected_editable_objects:
            if obj.type!="MESH":
                continue
            mod = next((m for m in obj.modifiers if m.type=="SUBSURF" and m.name=="Maya · aperçu"),None)
            if self.level=="1":
                if mod:
                    mod.show_viewport = False
                continue
            if not mod:
                mod = obj.modifiers.new("Maya · aperçu","SUBSURF")
                mod.show_render = False
            mod.show_viewport = True
            mod.levels = 2
            mod.show_in_editmode = True
            # 2 shows the control mesh together with the smooth surface.
            mod.show_on_cage = self.level=="3"
            mod.show_only_control_edges = self.level=="3"
        return {"FINISHED"}


class MAYA_OT_layout_uvs(bpy.types.Operator):
    bl_idname="maya.layout_uvs"
    bl_label="Layout UVs · Fast"
    bl_options={"UNDO"}

    @classmethod
    def poll(cls,ctx):
        return ctx.mode=="EDIT_MESH" and bpy.ops.uv.pack_islands.poll()

    def execute(self,ctx):
        return bpy.ops.uv.pack_islands("EXEC_DEFAULT",margin=.015,shape_method="AABB",
                                       rotate_method="CARDINAL",margin_method="SCALED")


class MAYA_OT_attributes(bpy.types.Operator):
    bl_idname = "maya.attributes"
    bl_label = "Attributs de l’objet"
    @classmethod
    def poll(cls,ctx):
        return ctx.active_object is not None
    def invoke(self,ctx,event):
        if ctx.workspace.name=="Mesh Modeling" and hasattr(ctx.window_manager,"maya_channels"):
            wm=ctx.window_manager
            wm.maya_channels="Channel Box" if wm.maya_channels=="Attributes" else "Attributes"
            return {"FINISHED"}
        return ctx.window_manager.invoke_popup(self,width=320)
    def draw(self,ctx):
        obj=ctx.active_object
        for prop in ("name","location","rotation_euler","scale"):
            self.layout.prop(obj,prop)
    def execute(self,ctx):
        return {"FINISHED"}


def register():
    for cls in (MAYA_OT_component,MAYA_MT_components,MAYA_MT_hotbox,MAYA_OT_space,MAYA_OT_hold,MAYA_OT_duplicate,MAYA_OT_group,MAYA_OT_workspace,MAYA_OT_preview,MAYA_OT_layout_uvs,MAYA_OT_attributes):
        if not getattr(bpy.types,cls.__name__,None):
            bpy.utils.register_class(cls)
