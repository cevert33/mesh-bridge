# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Maya modeling workspace for the isolated Blender process owned by the Unreal tab."""
from pathlib import Path
import math
import bpy
import bpy.utils.previews
from bpy.app.handlers import persistent
from bpy.props import EnumProperty, StringProperty

WORKSPACE = "Mesh Modeling"
icons = None
# Each shelf button also serves as a searchable named action and a menu entry.
ACTIONS = {
    "cube": ("Polygon Cube","mesh.primitive_cube_add",{}),
    "sphere": ("Polygon Sphere","mesh.primitive_uv_sphere_add",{}),
    "cylinder": ("Polygon Cylinder","mesh.primitive_cylinder_add",{}),
    "cone": ("Polygon Cone","mesh.primitive_cone_add",{}),
    "plane": ("Polygon Plane","mesh.primitive_plane_add",{}),
    "torus": ("Polygon Torus","mesh.primitive_torus_add",{}),
    "curve": ("Bézier Curve","curve.primitive_bezier_curve_add",{}),
    "select": ("Select Tool","wm.tool_set_by_id",{"name":"builtin.select_box"}),
    "move": ("Move Tool","wm.tool_set_by_id",{"name":"builtin.move"}),
    "rotate": ("Rotate Tool","wm.tool_set_by_id",{"name":"builtin.rotate"}),
    "scale": ("Scale Tool","wm.tool_set_by_id",{"name":"builtin.scale"}),
    "extrude": ("Extrude","wm.tool_set_by_id",{"name":"builtin.extrude_region"}),
    "bevel": ("Bevel","wm.tool_set_by_id",{"name":"builtin.bevel"}),
    "loop": ("Insert Edge Loop","wm.tool_set_by_id",{"name":"builtin.loop_cut"}),
    "cut": ("Multi-Cut","wm.tool_set_by_id",{"name":"builtin.knife"}),
    "bridge": ("Bridge Edge Loops","mesh.bridge_edge_loops",{}),
    "merge": ("Merge to Center","mesh.merge",{"type":"CENTER"}),
    "quad": ("Quadrangulate","mesh.tris_convert_to_quads",dict(face_threshold=0.035,shape_threshold=0.9,materials=True,uvs=True,vcols=True,sharp=True,seam=True)),
    "tri": ("Triangulate","mesh.quads_convert_to_tris",{}),
    "vertex": ("Vertex","maya.component",{"kind":"VERT"}),
    "edge": ("Edge","maya.component",{"kind":"EDGE"}),
    "face": ("Face","maya.component",{"kind":"FACE"}),
    "object": ("Object","maya.component",{"kind":"OBJECT"}),
    "four": ("Four View / Single View","screen.region_quadview",{}),
    "frame": ("Frame Selection","view3d.view_selected",{}),
    "top": ("Top","view3d.view_axis",{"type":"TOP"}),
    "front": ("Front","view3d.view_axis",{"type":"FRONT"}),
    "side": ("Side","view3d.view_axis",{"type":"RIGHT"}),
    "persp": ("Perspective / Orthographic","view3d.view_persportho",{}),
    "all": ("Frame All","view3d.view_all",{}),
    "uv": ("Unwrap","uv.unwrap",{}),
    "key": ("Set Key","anim.keyframe_insert",{}),
    "duplicate": ("Duplicate","object.duplicate",{}),
    "group": ("Group","maya.group",{}),
    "undo": ("Undo","ed.undo",{}), "redo": ("Redo","ed.redo",{}),
    "savecopy": ("Save Scene As…","wm.save_as_mainfile",{"copy":True}),
    "flip": ("Reverse Normals","mesh.flip_normals",{}),
    "smooth": ("Smooth Shading","object.shade_smooth",{}),
    "flat": ("Flat Shading","object.shade_flat",{}),
    "search": ("Search Commands…","wm.search_menu",{}),
    "send": ("Apply to Unreal    Ctrl Enter", "maya.send", {}),
    "center": ("Center Pivot", "object.origin_set", {"type":"ORIGIN_GEOMETRY", "center":"BOUNDS"}),
    "freeze": ("Freeze Rotation and Scale", "object.transform_apply", {"location":False,"rotation":True,"scale":True,"isolate_users":True}),
    "combine": ("Combine", "object.join", {}),
    "separate": ("Separate Shells", "mesh.separate", {"type":"LOOSE"}),
    "extract": ("Extract Selection", "mesh.separate", {"type":"SELECTED"}),
    "mirror": ("Mirror", "maya.add_input", {"kind":"MIRROR"}),
    "round": ("Bevel Modifier", "maya.add_input", {"kind":"BEVEL"}),
    "subdiv": ("Smooth", "maya.add_input", {"kind":"SUBSURF"}),
    "weight": ("Weighted Normal", "maya.add_input", {"kind":"WEIGHTED_NORMAL"}),
    "inset": ("Inset Faces", "wm.tool_set_by_id", {"name":"builtin.inset_faces"}),
    "build": ("Quad Draw / Poly Build", "wm.tool_set_by_id", {"name":"builtin.poly_build"}),
    "slide": ("Slide Edge", "wm.tool_set_by_id", {"name":"builtin.edge_slide"}),
    "weld": ("Merge by Distance", "maya.merge_distance", {}),
    "target": ("Merge to Last Vertex", "mesh.merge", {"type":"LAST"}),
    "fill": ("Make Face", "mesh.edge_face_add", {}),
    "holes": ("Fill Hole", "mesh.fill_holes", {"sides":0}),
    "dissolve": ("Delete Edge / Vertex", "mesh.dissolve_mode", {}),
    "connect": ("Connect Vertices", "mesh.vert_connect_path", {}),
    "split": ("Detach", "mesh.split", {}),
    "grow": ("Grow Selection", "mesh.select_more", {}),
    "shrink": ("Shrink Selection", "mesh.select_less", {}),
    "shell": ("Select Shell", "mesh.select_linked", {"delimit":set()}),
    "bad": ("Select Non-Manifold", "maya.find_non_manifold", {}),
    "seam": ("Cut UV Edges", "mesh.mark_seam", {"clear":False}),
    "sew": ("Remove UV Seams", "mesh.mark_seam", {"clear":True}),
    "smart": ("Automatic UV Projection", "uv.smart_project", {"island_margin":.015}),
    "pack": ("Layout UVs · Fast", "maya.layout_uvs", {}),
    "pack_detail": ("Layout UVs · Exact…", "uv.pack_islands", {"margin":.015,"shape_method":"CONCAVE"}),
    "uvscale": ("Match Texel Density", "uv.average_islands_scale", {}),
    "uveditor": ("UV Editor / Model View", "maya.component", {"kind":"UV"}),
    "normals": ("Unlock Normals", "mesh.customdata_custom_splitnormals_clear", {}),
    "soft": ("Soften Selected Edges", "mesh.mark_sharp", {"clear":True}),
    "hard": ("Harden Selected Edges", "mesh.mark_sharp", {"clear":False}),
    "recalc": ("Conform Normals", "mesh.normals_make_consistent", {"inside":False}),
    "circle": ("Bézier Circle", "curve.primitive_bezier_circle_add", {}),
    "isolate": ("Isolate Select", "view3d.localview", {}),
    "wire": ("Wireframe on Shaded", "wm.context_toggle", {"data_path":"space_data.overlay.show_wireframes"}),
}
EDIT_ACTIONS = set("extrude bevel loop cut bridge merge quad tri uv flip extract inset build slide weld target fill holes dissolve connect split grow shrink shell bad seam sew smart pack pack_detail uvscale soft hard recalc separate".split())
OBJECT_ACTIONS = set("combine freeze center mirror round subdiv weight normals group duplicate smooth flat".split())
SHELVES = {
    "Poly Modeling": "cube sphere cylinder cone plane torus | extrude bevel inset loop cut bridge merge build | mirror combine separate | center freeze",
    "Curves": "curve circle | select move rotate scale frame",
    "UV Editing": "vertex edge face | seam sew | uv smart uvscale pack uveditor",
    "Animation": "select move rotate scale | key frame",
    "Mesh Cleanup": "quad tri | weld holes bad | hard soft flip recalc | center freeze",
}
MENUS = {
    "File": ("savecopy","|","send"), "Edit": ("undo","redo","|","duplicate","search"),
    "Create": ("cube","sphere","cylinder","cone","plane","torus","curve","circle"),
    "Select": ("object","vertex","edge","face","|","grow","shrink","shell","bad"),
    "Modify": ("move","rotate","scale","|","center","freeze","group"),
    "Display": ("frame","all","four","isolate","wire"),
    "Mesh": ("combine","separate","extract","|","mirror","round","subdiv","weight","|","quad","tri","holes"),
    "Edit Mesh": ("extrude","bevel","inset","bridge","|","merge","target","weld","|","connect","split","fill","dissolve"),
    "Mesh Tools": ("loop","cut","slide","build"),
    "Mesh Display": ("hard","soft","|","normals","recalc","flip","|","smooth","flat"),
    "UV": ("uveditor","|","seam","sew","uv","smart","uvscale","pack","pack_detail"),
    "View": ("frame","all","isolate","persp"), "Panels": ("top","front","side","persp","four"),
}

RADIAL = {
    "OBJECT": ("combine","separate","center","mirror","freeze","round","duplicate","subdiv"),
    "VERT": ("merge","target","weld","connect","dissolve","split","fill","bad"),
    "EDGE": ("bevel","bridge","dissolve","loop","slide","cut","hard","soft"),
    "FACE": ("extrude","inset","extract","bridge","quad","tri","flip","shell"),
}


class MAYA_OT_send(bpy.types.Operator):
    bl_idname="maya.send"
    bl_label="Apply to Unreal"
    bl_description="Enregistre le maillage actif dans la cible affichée dans Unreal"

    def execute(self,ctx):
        obj=ctx.active_object
        if not obj or obj.type!="MESH" or not obj.select_get():
            self.report({"WARNING"},"Sélectionne le maillage à envoyer.")
            return {"CANCELLED"}
        try:
            if "request_apply" not in globals():
                raise ValueError("Ouvre cet espace depuis Atelier Mesh.")
            request_apply()
        except (ValueError,OSError) as exc:
            self.report({"WARNING"},str(exc))
            return {"CANCELLED"}
        self.report({"INFO"},"Transfert demandé pour "+obj.name+" · vérifie la confirmation dans Unreal.")
        return {"FINISHED"}


class MAYA_OT_merge_distance(bpy.types.Operator):
    bl_idname="maya.merge_distance"
    bl_label="Merge by Distance"
    bl_options={"REGISTER","UNDO"}
    distance: bpy.props.FloatProperty(name="Distance",default=.0001,min=0.0,precision=5,subtype="DISTANCE")

    def invoke(self,ctx,event):
        return ctx.window_manager.invoke_props_dialog(self,width=280)

    def execute(self,ctx):
        return bpy.ops.mesh.remove_doubles(threshold=self.distance)


class MAYA_OT_find_non_manifold(bpy.types.Operator):
    bl_idname="maya.find_non_manifold"
    bl_label="Select Non-Manifold"
    bl_options={"REGISTER","UNDO"}

    def execute(self,ctx):
        bpy.ops.mesh.select_mode(type="EDGE")
        return bpy.ops.mesh.select_non_manifold(extend=False)


class MAYA_OT_add_input(bpy.types.Operator):
    bl_idname="maya.add_input"
    bl_label="Add Construction Input"
    bl_options={"UNDO"}
    kind: StringProperty()

    def execute(self,ctx):
        obj=ctx.active_object
        if not obj or obj.type!="MESH" or not obj.select_get():
            self.report({"WARNING"},"Sélectionne un maillage actif.")
            return {"CANCELLED"}
        name={"MIRROR":"Mirror","BEVEL":"Bevel","SUBSURF":"Smooth","WEIGHTED_NORMAL":"Weighted Normal"}[self.kind]
        mod=obj.modifiers.new(name,self.kind)
        if self.kind=="MIRROR":
            mod.use_clip=True
            mod.use_bisect_axis[0]=True
        if self.kind=="BEVEL":
            mod.width=max(.0001, .015*max(obj.dimensions))
            mod.segments=3
            mod.limit_method="ANGLE"
            mod.use_clamp_overlap=True
        if self.kind=="SUBSURF":
            mod.levels=1
            mod.render_levels=1
        ctx.window_manager.maya_channels="Inputs"
        return {"FINISHED"}


class MAYA_MT_modeling_pie(bpy.types.Menu):
    bl_label="Modeling"
    bl_idname="MAYA_MT_modeling_pie"

    def draw(self,ctx):
        mode="OBJECT"
        if ctx.mode=="EDIT_MESH":
            vert,edge,face=ctx.tool_settings.mesh_select_mode
            mode="FACE" if face else "EDGE" if edge else "VERT"
        pie=self.layout.menu_pie()
        for key in RADIAL[mode]:
            button(pie,key)



def model_workspace(context):
    return context.workspace and context.workspace.name == WORKSPACE


def view_area(context):
    if context.area and context.area.type == "VIEW_3D":
        return context.area
    return next((area for area in context.screen.areas if area.type == "VIEW_3D"), None)


class MAYA_OT_workbench_action(bpy.types.Operator):
    bl_idname = "maya.workbench_action"
    bl_label = "Modeling command"
    action: StringProperty()

    @classmethod
    def description(cls, context, props):
        return ACTIONS.get(props.action, ("Modeling command",))[0]

    def execute(self, context):
        action=self.action
        area=view_area(context)
        if not area:
            area=next((a for a in context.screen.areas if a.ui_type=="UV"),None)
            if not area:
                self.report({"INFO"},"Reviens à la vue de modélisation.")
                return {"CANCELLED"}
            if action not in {"uv","pack","pack_detail","smart","uvscale","send","search","savecopy","undo","redo"}:
                area.type="VIEW_3D"
                if action=="uveditor":return {"FINISHED"}
        region=next(r for r in area.regions if r.type=="WINDOW")
        title,path,args=ACTIONS[action]
        category,name=path.split(".")
        op=getattr(getattr(bpy.ops,category),name)
        with context.temp_override(area=area,region=region):
            obj=context.active_object
            try:
                if action in EDIT_ACTIONS and context.mode!="EDIT_MESH":
                    if not obj or obj.type!="MESH" or not obj.select_get():
                        self.report({"INFO"},"Sélectionne un maillage.")
                        return {"CANCELLED"}
                    bpy.ops.object.mode_set(mode="EDIT")
                if action in OBJECT_ACTIONS and context.mode!="OBJECT":
                    bpy.ops.object.mode_set(mode="OBJECT")
                if action=="combine" and (len(context.selected_editable_objects)<2 or
                        any(o.type!="MESH" for o in context.selected_editable_objects)):
                    self.report({"INFO"},"Sélectionne au moins deux maillages.")
                    return {"CANCELLED"}
                if not op.poll():
                    self.report({"INFO"},title+" indisponible pour cette sélection.")
                    return {"CANCELLED"}
                mode="INVOKE_DEFAULT" if action in {"search","savecopy","weld","pack_detail"} else "EXEC_DEFAULT"
                result=op(mode,**args)
                if action=="separate" and "FINISHED" in result:
                    bpy.ops.object.mode_set(mode="OBJECT")
            except (RuntimeError, ValueError) as exc:
                self.report({"WARNING"},str(exc))
                return {"CANCELLED"}
        return {"CANCELLED"} if "CANCELLED" in result else {"FINISHED"}


def button(layout, action, text=None, selected=False, artwork=True):
    icon = icons.get(action) if artwork else None
    item = layout.operator("maya.workbench_action",text=ACTIONS[action][0] if text is None else text,
                           icon_value=icon.icon_id if icon else 0,depress=selected)
    item.action = action


def menu_class(title):
    def draw(self, context):
        for action in MENUS[title]:
            if action=="|":self.layout.separator()
            else:button(self.layout,action)
    ident = "MAYA_MT_workbench_" + title.lower().replace(" ","_")
    return type(ident, (bpy.types.Menu,), dict(bl_label=title, draw=draw, __module__=__name__))


menu_classes = {title:menu_class(title) for title in MENUS}


def tabs(layout, data, prop, values):
    row = layout.row(align=True)
    for value in values:
        row.prop_enum(data, prop, value, text=value)
    return row


class MAYA_OT_choose_object(bpy.types.Operator):
    bl_idname="maya.choose_object"
    bl_label="Select Object"
    object_name: StringProperty()
    extend: bpy.props.BoolProperty(default=False)
    bl_description="Sélectionner · Maj pour ajouter ou retirer de la sélection"

    def invoke(self,ctx,event):
        self.extend=event.shift or event.ctrl
        return self.execute(ctx)

    def execute(self,ctx):
        obj=ctx.view_layer.objects.get(self.object_name)
        if not obj or obj.hide_select:return {"CANCELLED"}
        if ctx.mode!="OBJECT":bpy.ops.object.mode_set(mode="OBJECT")
        if not self.extend:
            for selected in ctx.selected_objects:selected.select_set(False)
        obj.hide_viewport=False
        obj.hide_set(False)
        obj.select_set(not (self.extend and obj.select_get()))
        ctx.view_layer.objects.active=obj if obj.select_get() else next(iter(ctx.selected_objects),None)
        return {"FINISHED"}


class MAYA_MT_windows(bpy.types.Menu):
    bl_label="Windows"
    def draw(self,ctx):
        row=self.layout
        for tab in ("Channel Box","Modeling Toolkit","Inputs","Attributes","Outliner"):
            choice=row.operator("wm.context_set_enum",text=tab)
            choice.data_path="window_manager.maya_channels";choice.value=tab
        button(row,"four")


def role(context):
    # The full-width shelf and two stacked right-hand editors are authored in the template.
    if context.area.width > context.window.width * .55:
        return "shelf"
    right = sorted((a for a in context.screen.areas if a.type=="PREFERENCES" and a.width <= context.window.width*.55),key=lambda a:a.y)
    return "layers" if len(right)>1 and right[0]==context.area else "channels"


class MayaPanel:
    bl_space_type="PREFERENCES"
    bl_region_type="WINDOW"
    bl_context="interface"
    bl_options={"HIDE_HEADER"}
    @classmethod
    def poll(cls,ctx):
        return model_workspace(ctx) and role(ctx)==cls.zone


# Draw the shelf at viewport resolution. Blender header buttons clamp preview artwork to 16 px.
_shelf_hover=None
_shelf_textures={}
_shelf_shaders={}
_shelf_armed=False

STATUS_GROUPS=(("model","Modeling"),("object","Object"),("vertex","Vertex"),("edge","Edge"),("face","Face"),
               ("snap_grid","Grid"),("snap_vertex","Point"),("snap_edge","Edge Snap"),("channels","Channel Box"),("toolkit","Modeling Toolkit"),("inputs","Inputs"),("outliner","Outliner"),("softsel","Soft Select"),("sym","Symmetry X"))

PANELS={"toolkit":"Modeling Toolkit","channels":"Channel Box","inputs":"Inputs","outliner":"Outliner"}
STATUS_LABELS=dict(STATUS_GROUPS)
SHELF_CAPTIONS={
    "Poly Modeling":("Create","Edit Mesh","Mesh","Modify"),
    "Curves":("Create","Transform"),
    "UV Editing":("Components","UV Edges","Unwrap and Layout"),
    "Animation":("Transform","Key"),
    "Mesh Cleanup":("Faces","Cleanup","Normals","Modify"),
}
_shelf_batches={}

def shelf_rects(width,height,active):
    status_height=21 if height>=63 else 0
    tab_height=min(25,max(16,int((height-status_height)*.34)))
    header_top=height-status_height
    inset=7
    row_top=header_top-tab_height-4
    if status_height:
        x=inset
        for key,label in STATUS_GROUPS:
            if key in {"object","snap_grid","channels"}:x+=10
            w=len(label)*7+15
            if x+w>=width:break
            yield ("status",key,(x,header_top+2,x+w, height-1))
            x+=w+1
    tools=SHELVES[active].split()
    count=len(tools)
    size=max(8,min(44,row_top-5,(width-2*inset)//count-2))
    x=inset
    for title in SHELVES:
        w=min(114, max(64,len(title)*8+16), max(1,(width-2*inset)//len(SHELVES)))
        yield ("tab",title,(x,header_top-tab_height,x+w-1,header_top-1))
        x+=w
    x=inset
    group_start=x
    group_index=0
    for action in tools:
        if action=="|":
            if row_top-size>=24:
                yield ("group",SHELF_CAPTIONS[active][group_index],(group_start,4,x-2,row_top-size-1))
            group_index+=1
            x+=min(12,size//3)
            group_start=x
            continue
        yield ("action",action,(x,row_top-size,x+size,row_top))
        x+=size+2
    if row_top-size>=24:
        yield ("group",SHELF_CAPTIONS[active][group_index],(group_start,4,x-2,row_top-size-1))


def shelf_paint():
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    ctx=bpy.context
    if not model_workspace(ctx) or role(ctx)!="shelf":return
    width,height=ctx.region.width,ctx.region.height
    if not _shelf_shaders:
        _shelf_shaders["color"]=gpu.shader.from_builtin("UNIFORM_COLOR")
        _shelf_shaders["image"]=gpu.shader.from_builtin("IMAGE")
    def rectangle(rect,color=None,texture=None):
        x,y,r,t=rect
        key=(bool(texture),rect)
        sh=_shelf_shaders["image" if texture else "color"]
        if key not in _shelf_batches:
            if len(_shelf_batches)>=384:_shelf_batches.clear()
            data={"pos":((x,y),(r,y),(r,t),(x,t))}
            if texture:data["texCoord"]=((0,0),(1,0),(1,1),(0,1))
            _shelf_batches[key]=batch_for_shader(sh,"TRI_FAN",data)
        sh.bind()
        if texture:sh.uniform_sampler("image",texture)
        else:sh.uniform_float("color",color)
        _shelf_batches[key].draw(sh)
    def label(text,x,y,size,color=(.86,.87,.88,1)):
        blf.size(0,size);blf.color(0,*color);blf.position(0,x,y,0);blf.draw(0,text)
    gpu.state.blend_set("ALPHA")
    active=ctx.window_manager.maya_shelf
    try:
        right=0
        rectangle((0,0,width,height),(.19,.195,.20,1))
        for kind,name,rect in shelf_rects(width,height,active):
            x,y,r,t=rect
            hover=_shelf_hover==(kind,name)
            if kind=="status":
                labels=STATUS_LABELS
                settings=ctx.scene.tool_settings
                mask={"vertex":0,"edge":1,"face":2}
                selected=(name=="object" and ctx.mode=="OBJECT" or name in mask and ctx.mode=="EDIT_MESH" and settings.mesh_select_mode[mask[name]])
                selected=selected or PANELS.get(name)==ctx.window_manager.maya_channels
                if name=="softsel":selected=settings.use_proportional_edit_objects if ctx.mode=="OBJECT" else settings.use_proportional_edit
                if name=="sym":
                    obj=ctx.active_object
                    selected=obj and obj.type=="MESH" and obj.data.use_mirror_x
                snap={"snap_grid":"INCREMENT","snap_edge":"EDGE","snap_vertex":"VERTEX"}.get(name)
                selected=selected or (snap and settings.use_snap and snap in settings.snap_elements)
                rectangle(rect,(.25,.39,.42,1) if selected else (.245,.25,.26,1) if hover else (.20,.205,.21,1))
                label(labels[name],x+5,y+4,12)
            elif kind=="group":
                rectangle((x,t-2,r,t-1),(.29,.31,.32,1))
                blf.size(0,11)
                tw,_=blf.dimensions(0,name)
                if tw<r-x:label(name,x+(r-x-tw)/2,y+max(2,(t-y-11)/2),11,(.68,.74,.77,1))
            elif kind=="tab":
                rectangle(rect,(.30,.31,.32,1) if name==active or hover else (.22,.23,.24,1))
                if name==active:rectangle((x,y,r,y+2),(.37,.69,.74,1))
                font=min(14,max(11,int((t-y)*.57)))
                label(name,x+6,y+(t-y-font)*.5+2,font)
            else:
                right=r
                if hover:rectangle(rect,(.33,.38,.40,1))
                if not icons.get(name):continue
                if name not in _shelf_textures:
                    preview=icons[name]
                    w,h=preview.image_size
                    if not w or not h:continue
                    # The stock IMAGE shader writes opaque pixels on some Windows backends.
                    # Composite previews over the shelf color before uploading.
                    import numpy as np
                    rgba=np.asarray(preview.image_pixels_float[:],dtype=np.float32).reshape(-1,4)
                    rgba[:,:3]+=np.array([.19,.195,.20],dtype=np.float32)*(1-rgba[:,3:4])
                    rgba[:,3]=1
                    buf=gpu.types.Buffer("FLOAT",w*h*4,rgba.ravel())
                    _shelf_textures[name]=gpu.types.GPUTexture((w,h),format="RGBA8",data=buf)
                rectangle((x+2,y+2,r-2,t-2),texture=_shelf_textures[name])
        if _shelf_hover and _shelf_hover[0]=="action":
            text=ACTIONS[_shelf_hover[1]][0]
            blf.size(0,12)
            tw,_=blf.dimensions(0,text)
            if width-tw-12>right:label(text,width-tw-12,9,12)
            else:
                header_y=height-20
                rectangle((4,header_y,min(width,tw+24),height),(.18,.31,.34,1))
                label(text,12,header_y+5,12)
    finally:
        gpu.state.blend_set("NONE")


class MAYA_OT_shelf_events(bpy.types.Operator):
    bl_idname="maya.shelf_events"
    bl_label="Modeling shelf input"
    bl_options={"INTERNAL"}
    def invoke(self,ctx,event):
        ctx.window_manager.modal_handler_add(self)
        self.pressed=None
        return {"RUNNING_MODAL"}
    def modal(self,ctx,event):
        global _shelf_hover
        if not model_workspace(ctx):return {"PASS_THROUGH"}
        if event.type not in {"MOUSEMOVE","LEFTMOUSE"}:return {"PASS_THROUGH"}
        shelf=next((a for a in ctx.screen.areas if a.type=="PREFERENCES" and a.width>ctx.window.width*.55),None)
        if not shelf:return {"PASS_THROUGH"}
        reg=next((r for r in shelf.regions if r.type=="WINDOW"),None)
        if not reg:return {"PASS_THROUGH"}
        x,y=event.mouse_x-reg.x,event.mouse_y-reg.y
        hit=None
        if 0<=x<reg.width and 0<=y<reg.height:
            for kind,name,(l,b,r,t) in shelf_rects(reg.width,reg.height,ctx.window_manager.maya_shelf):
                if kind!="group" and l<=x<r and b<=y<t:
                    hit=(kind,name);break
        if hit!=_shelf_hover:
            _shelf_hover=hit;shelf.tag_redraw()
        if hit==("status","model"):hit=None
        if event.type=="LEFTMOUSE" and event.value=="PRESS" and hit:
            self.pressed=hit
            return {"RUNNING_MODAL"}
        if event.type=="LEFTMOUSE" and event.value=="RELEASE" and self.pressed:
            pressed=self.pressed;self.pressed=None
            if hit==pressed:
                kind,name=hit
                if kind=="tab":ctx.window_manager.maya_shelf=name
                elif kind=="status" and name.startswith("snap_"):
                    snap={"snap_grid":"INCREMENT","snap_edge":"EDGE","snap_vertex":"VERTEX"}[name]
                    settings=ctx.scene.tool_settings
                    was_enabled=settings.use_snap and snap in settings.snap_elements
                    settings.snap_elements={snap}
                    settings.use_snap=not was_enabled
                elif kind=="status" and name=="softsel":
                    ts=ctx.scene.tool_settings
                    prop="use_proportional_edit_objects" if ctx.mode=="OBJECT" else "use_proportional_edit"
                    setattr(ts,prop,not getattr(ts,prop))
                elif kind=="status" and name=="sym":
                    obj=ctx.active_object
                    if obj and obj.type=="MESH":
                        obj.data.use_mirror_x=not obj.data.use_mirror_x
                        shelf.tag_redraw()
                elif kind=="status" and name in PANELS:
                    ctx.window_manager.maya_channels=PANELS[name]
                else:
                    with ctx.temp_override(area=shelf,region=reg):
                        bpy.ops.maya.workbench_action(action=name)
            return {"RUNNING_MODAL"}
        return {"PASS_THROUGH"}


_last_state=None

def refresh_panels():
    # Preferences areas do not receive Blender's normal selection notifications.
    # Watch a small signature instead of redrawing the entire workspace on every event.
    global _last_state
    ctx=bpy.context
    if not ctx.window or not model_workspace(ctx) or not ctx.scene:
        return .4
    obj=ctx.active_object
    ts=ctx.tool_settings
    mesh=obj.data if obj and obj.type=="MESH" else None
    state=(ctx.mode,tuple(ts.mesh_select_mode),ts.use_snap,tuple(ts.snap_elements),
           ts.use_proportional_edit,ts.use_proportional_edit_objects,
           obj.session_uid if obj else None, obj.name if obj else None,
           tuple(obj.location) if obj else None, tuple(obj.rotation_euler) if obj else None,
           tuple(obj.scale) if obj else None,len(obj.modifiers) if obj else 0,
           (len(mesh.vertices),len(mesh.polygons),mesh.use_mirror_x) if mesh else None,
           (mesh.total_vert_sel,mesh.total_edge_sel,mesh.total_face_sel) if mesh and mesh.is_editmode else None)
    if state!=_last_state:
        _last_state=state
        for area in ctx.screen.areas:
            if area.type=="PREFERENCES":area.tag_redraw()
    return .16


def arm_shelf():
    global _shelf_armed
    if not _shelf_armed:
        win=bpy.context.window_manager.windows[0]
        with bpy.context.temp_override(window=win):
            bpy.ops.maya.shelf_events("INVOKE_DEFAULT")
        _shelf_armed=True


@persistent
def reload_shelf(_):
    global _shelf_armed,_shelf_hover
    _shelf_armed=False
    _shelf_hover=None
    _shelf_batches.clear()
    bpy.app.timers.register(arm_shelf,first_interval=.1)


def tool_pairs(layout, pairs):
    col=layout.column(align=True)
    for pair in pairs:
        row=col.row(align=True)
        for key,label in pair:
            button(row,key,label,artwork=bpy.context.region.width / bpy.context.preferences.system.ui_scale>234)


def draw_toolkit(layout,ctx,obj):
    row=layout.row(align=True)
    for key,label,mode in (("object","Obj",None),("vertex","Vtx",0),("edge","Edge",1),("face","Face",2)):
        active=ctx.mode=="OBJECT" if mode is None else ctx.mode=="EDIT_MESH" and ctx.tool_settings.mesh_select_mode[mode]
        button(row,key,label,active,artwork=False)
    if ctx.mode=="EDIT_MESH":
        count=(obj.data.total_vert_sel,obj.data.total_edge_sel,obj.data.total_face_sel)
        layout.label(text="%d verts    %d edges    %d faces"%count)
        row=layout.row(align=True)
        for key,label in (("grow","Grow"),("shrink","Shrink"),("shell","Shell")):
            button(row,key,label,artwork=bpy.context.region.width / bpy.context.preferences.system.ui_scale>234)
    else:
        layout.label(text=f"{len(ctx.selected_objects)} selected   ·   {len(obj.data.polygons):,} faces")
    ts=ctx.tool_settings
    soft="use_proportional_edit_objects" if ctx.mode=="OBJECT" else "use_proportional_edit"
    row=layout.row(align=True)
    row.prop(ts,soft,text="Soft Select",toggle=True)
    row.prop(obj.data,"use_mirror_x",text="Symmetry X",toggle=True)
    if getattr(ts,soft):
        row=layout.row(align=True)
        row.prop(ts,"proportional_size",text="Radius")
        row.prop(ts,"proportional_edit_falloff",text="",icon_only=True)
    layout.label(text="MESH")
    tool_pairs(layout,[(("combine","Combine"),("separate","Separate")),
                       (("mirror","Mirror"),("subdiv","Smooth")),
                       (("center","Center Pivot"),("freeze","Freeze R/S"))])
    layout.label(text="COMPONENTS")
    tool_pairs(layout,[(("extrude","Extrude"),("bevel","Bevel")),
                       (("bridge","Bridge"),("inset","Inset")),
                       (("merge","Merge"),("weld","By Distance")),
                       (("extract","Extract"),("holes","Fill Hole"))])
    layout.label(text="TOOLS")
    tool_pairs(layout,[(("cut","Multi-Cut"),("loop","Insert Loop")),
                       (("build","Quad Draw"),("slide","Slide Edge"))])
    if obj.data.has_custom_normals:
        button(layout,"normals","Unlock Custom Normals")
    tool_pairs(layout,[(("hard","Harden"),("soft","Soften")),
                       (("quad","Quadrangulate"),("bad","Check Mesh"))])


def draw_inputs(layout,ctx,obj):
    tool_pairs(layout,[(("mirror","Mirror"),("round","Bevel")),
                       (("subdiv","Smooth"),("weight","Weighted Normal"))])
    if not obj.modifiers:
        layout.label(text="No construction inputs")
    for idx,mod in enumerate(obj.modifiers):
        box=layout.box()
        col=box.column(align=True)
        head=col.row(align=True)
        head.prop(mod,"show_expanded",text="",emboss=False,icon="TRIA_DOWN" if mod.show_expanded else "TRIA_RIGHT")
        head.prop(mod,"name",text="")
        head.prop(mod,"show_viewport",text="",emboss=False)
        if not mod.show_expanded:continue
        if mod.type=="MIRROR":
            for key,caption in (("use_axis","Axis"),("use_bisect_axis","Bisect"),("use_bisect_flip_axis","Flip")):
                row=col.row(align=True)
                row.label(text=caption)
                for i,axis in enumerate("XYZ"):
                    row.prop(mod,key,index=i,text=axis,toggle=True)
            row=col.row(align=True)
            row.prop(mod,"use_clip",text="Clip")
            row.prop(mod,"use_mirror_merge",text="Merge")
            if mod.use_mirror_merge:col.prop(mod,"merge_threshold",text="Distance")
        elif mod.type=="BEVEL":
            col.prop(mod,"width",text="Width")
            col.prop(mod,"segments",text="Segments")
            col.prop(mod,"limit_method",text="")
            if mod.limit_method=="ANGLE":col.prop(mod,"angle_limit",text="Angle")
            col.prop(mod,"harden_normals",text="Harden Normals")
        elif mod.type=="SUBSURF":
            col.prop(mod,"levels",text="Divisions")
        elif mod.type=="WEIGHTED_NORMAL":
            col.prop(mod,"weight",text="Weight")
            col.prop(mod,"keep_sharp",text="Keep Sharp")
        if mod.type=="SUBSURF" and mod.name=="Maya · aperçu":
            col.label(text="Preview only",icon="INFO")
        row=col.row(align=True)
        row.enabled=ctx.mode=="OBJECT"
        if idx>0:row.operator("object.modifier_move_up",text="",icon="TRIA_UP").modifier=mod.name
        if idx+1<len(obj.modifiers):row.operator("object.modifier_move_down",text="",icon="TRIA_DOWN").modifier=mod.name
        if idx==0 and mod.name!="Maya · aperçu":
            row.operator("object.modifier_apply",text="Apply").modifier=mod.name
        row.operator("object.modifier_remove",text="",icon="X").modifier=mod.name


def draw_outliner(layout,ctx):
    wm=ctx.window_manager
    row=layout.row(align=True)
    row.prop(wm,"maya_search",text="",icon="VIEWZOOM")
    row.prop(wm,"maya_mesh_only",text="",icon="MESH_DATA",toggle=True)
    pattern=wm.maya_search.casefold()
    col=layout.column(align=True)
    col.scale_y=.94
    shown=0
    first=wm.maya_outliner_page*80
    for item in ctx.view_layer.objects:
        if wm.maya_mesh_only and item.type!="MESH":continue
        if pattern and pattern not in item.name.casefold():continue
        shown+=1
        if shown<=first:continue
        if shown>first+80:break
        row=col.row(align=True)
        icon={"MESH":"MESH_DATA","CURVE":"CURVE_DATA","EMPTY":"EMPTY_DATA","CAMERA":"CAMERA_DATA","LIGHT":"LIGHT_DATA"}.get(item.type,"OBJECT_DATA")
        prefix=""
        parent=item.parent
        while parent and len(prefix)<12:
            parent=parent.parent
            prefix+="   "
        op=row.operator("maya.choose_object",text=prefix+item.name,icon=icon,depress=item.select_get())
        op.object_name=item.name
        row.prop(item,"hide_viewport",text="",emboss=False,icon="HIDE_ON" if item.hide_viewport else "HIDE_OFF")
    if not shown:layout.label(text="No matches")
    if first or shown>80:
        row=layout.row(align=True)
        for text,step,allowed in (("Previous",-1,first>0),("Next",1,shown>first+80)):
            cell=row.row(align=True)
            cell.enabled=allowed
            op=cell.operator("wm.context_set_int",text=text)
            op.data_path="window_manager.maya_outliner_page"
            op.value=max(0,wm.maya_outliner_page+step)
    row=layout.row(align=True)
    button(row,"group","Group")
    button(row,"combine","Combine")


class MAYA_PT_channel_box(MayaPanel,bpy.types.Panel):
    bl_label="Channel Box / Channel Editor"
    zone="channels"

    def draw(self,ctx):
        layout=self.layout
        wm=ctx.window_manager
        row=layout.row(align=True)
        caption="Channel Box" if ctx.region.width / ctx.preferences.system.ui_scale>250 else "Channels"
        for name,label in (("Channel Box",caption),("Modeling Toolkit","Toolkit"),("Inputs","Inputs")):
            row.prop_enum(wm,"maya_channels",name,text=label)
        row=layout.row(align=True)
        for name in ("Outliner","Attributes"):
            row.prop_enum(wm,"maya_channels",name,text=name)
        mode=wm.maya_channels
        obj=ctx.active_object
        if mode=="Outliner":
            draw_outliner(layout,ctx)
            return
        if not obj:
            layout.label(text="Select an object",icon="INFO")
            return
        layout.prop(obj,"name",text="",icon="OBJECT_DATA")
        if mode in {"Modeling Toolkit","Inputs"}:
            if obj.type!="MESH":
                layout.label(text="Select a mesh")
                return
            if mode=="Modeling Toolkit":draw_toolkit(layout,ctx,obj)
            else:draw_inputs(layout,ctx,obj)
            return
        if mode=="Attributes":
            layout.prop(obj,"rotation_mode",text="Rotation")
            layout.prop(obj,"display_type",text="Display")
            layout.prop(obj,"color",text="Color")
            if obj.type=="MESH":
                row=layout.row(align=True)
                row.prop(obj,"show_wire",text="Wireframe")
                row.prop(obj,"show_in_front",text="In Front")
                layout.label(text="MATERIALS")
                row=layout.row()
                row.template_list("MATERIAL_UL_matslots","",obj,"material_slots",obj,"active_material_index",rows=2)
                col=row.column(align=True)
                col.operator("object.material_slot_add",icon="ADD",text="")
                col.operator("object.material_slot_remove",icon="REMOVE",text="")
                layout.template_ID(obj,"active_material",new="material.new")
                if ctx.mode=="EDIT_MESH":
                    row=layout.row(align=True)
                    row.operator("object.material_slot_assign",text="Assign")
                    row.operator("object.material_slot_select",text="Select")
                layout.label(text="UV SETS")
                row=layout.row()
                row.template_list("MESH_UL_uvmaps","",obj.data,"uv_layers",obj.data.uv_layers,"active_index",rows=2)
                col=row.column(align=True)
                col.operator("mesh.uv_texture_add",icon="ADD",text="")
                col.operator("mesh.uv_texture_remove",icon="REMOVE",text="")
            return
        col=layout.column(align=True)
        col.scale_y=.86
        rot={"QUATERNION":"rotation_quaternion","AXIS_ANGLE":"rotation_axis_angle"}.get(obj.rotation_mode,"rotation_euler")
        for label,prop,lock in (("Translate","location","lock_location"),("Rotate",rot,"lock_rotation"),("Scale","scale","lock_scale")):
            axes="WXYZ" if len(getattr(obj,prop))==4 else "XYZ"
            for index,axis in enumerate(axes):
                split=col.split(factor=.49,align=True)
                split.label(text=label+" "+axis)
                row=split.row(align=True)
                field=row.row(align=True)
                locked=axis!="W" and getattr(obj,lock)["XYZ".index(axis)]
                field.enabled=not locked
                field.prop(obj,prop,index=index,text="")
                if axis!="W":
                    row.prop(obj,lock,index="XYZ".index(axis),text="",icon="LOCKED" if locked else "UNLOCKED",emboss=False)
        layout.label(text="SHAPES")
        if obj.data:layout.prop(obj.data,"name",text="")
        if obj.modifiers:
            row=layout.row(align=True)
            row.prop_enum(wm,"maya_channels","Inputs",text=f"INPUTS   ({len(obj.modifiers)})")
            for modifier in obj.modifiers:layout.prop(modifier,"show_viewport",text=modifier.name)



class MAYA_PT_display_layers(MayaPanel,bpy.types.Panel):
    bl_label="Layer Editor"
    zone="layers"
    def draw(self,ctx):
        layout=self.layout
        obj=ctx.active_object
        if obj and obj.type=="MESH":
            row=layout.row(align=True)
            row.enabled=obj.select_get()
            wide=ctx.region.width / ctx.preferences.system.ui_scale>=220
            row.operator("maya.send",text="Apply to Unreal   Ctrl Enter" if wide else "Apply to Unreal",icon="EXPORT")
            mesh=obj.data
            if ctx.mode=="EDIT_MESH":
                layout.label(text=f"{mesh.total_vert_sel} verts   {mesh.total_edge_sel} edges   {mesh.total_face_sel} faces")
            else:
                layout.label(text=f"{len(mesh.vertices):,} verts    {len(mesh.polygons):,} faces    {len(mesh.uv_layers)} UV")
        layout.label(text="Display Layers",icon="RENDERLAYERS")
        def draw_layers(parent,level):
            for layer in parent.children:
                row=layout.row(align=True)
                row.prop(layer,"hide_viewport",text="",icon="HIDE_ON" if layer.hide_viewport else "HIDE_OFF",emboss=False)
                row.prop(layer.collection,"hide_select",text="",icon="RESTRICT_SELECT_ON" if layer.collection.hide_select else "RESTRICT_SELECT_OFF",emboss=False)
                row.label(text="   "*level+layer.name)
                draw_layers(layer,level+1)
        root=ctx.view_layer.layer_collection
        row=layout.row(align=True)
        row.label(text="defaultLayer",icon="RENDERLAYERS")
        draw_layers(root,0)


class MAYA_MT_shading(bpy.types.Menu):
    bl_label="Shading"
    def draw(self,ctx):
        self.layout.prop(ctx.space_data.shading,"type",expand=True)
        self.layout.prop(ctx.space_data.shading,"show_xray",text="X-Ray")


class MAYA_MT_lighting(bpy.types.Menu):
    bl_label="Lighting"
    def draw(self,ctx):
        shading=ctx.space_data.shading
        if shading.type=="SOLID":
            self.layout.prop(shading,"light",expand=True)
            self.layout.prop(shading,"show_shadows",text="Shadows")
        else:
            self.layout.prop_enum(shading,"type","SOLID",text="Use Default Lighting")
            self.layout.prop_enum(shading,"type","RENDERED",text="Use Scene Lighting")


class MAYA_MT_show(bpy.types.Menu):
    bl_label="Show"
    def draw(self,ctx):
        ov=ctx.space_data.overlay
        for prop,title in (("show_floor","Grid"),("show_axis_x","X Axis"),("show_axis_y","Y Axis"),("show_wireframes","Wireframes"),("show_overlays","Overlays")):
            self.layout.prop(ov,prop,text=title)


def topbar(self,ctx):
    row=self.layout.row(align=True)
    if ctx.region.alignment=="RIGHT":
        return
    for title in ("File","Edit","Create","Select","Modify","Display","Windows","Mesh","Edit Mesh","Mesh Tools","Mesh Display","UV"):
        row.menu("MAYA_MT_windows" if title=="Windows" else menu_classes[title].__name__,text=title)


def viewport_header(self,ctx):
    row=self.layout.row(align=True)
    row.menu(menu_classes["View"].__name__,text="View")
    row.menu("MAYA_MT_shading")
    row.menu("MAYA_MT_lighting")
    row.menu("MAYA_MT_show")
    row.menu(menu_classes["Panels"].__name__,text="Panels")
    row.separator_spacer()
    if ctx.region.width>600:
        row.prop(ctx.space_data.overlay,"show_wireframes",text="",icon="SHADING_WIRE",toggle=True)
        row.prop(ctx.space_data.shading,"show_xray",text="",icon="XRAY",toggle=True)
        button(row,"isolate","Isolate",bool(ctx.space_data.local_view))
    row.prop(ctx.space_data.shading,"type",text="",icon_only=True)


def toolbox(self,ctx):
    col=self.layout.column(align=True)
    col.scale_y=1.4
    tool=ctx.workspace.tools.from_space_view3d_mode(ctx.mode,create=False)
    for action in ("select","move","rotate","scale"):
        button(col,action,"",bool(tool and tool.idname==ACTIONS[action][2]["name"]))
    col.separator()
    button(col,"four","")
    button(col,"frame","")
    col.separator()
    for action in ("extrude","bevel","cut","loop","build"):
        button(col,action,"",bool(tool and tool.idname==ACTIONS[action][2]["name"]))


def time_header(self,ctx):
    scene=ctx.scene
    row=self.layout.row(align=True)
    row.prop(scene,"frame_start",text="Start")
    row.prop(scene,"frame_end",text="End")
    row.separator_spacer()
    row.prop(scene,"frame_current",text="Time")
    row.operator("screen.frame_jump",text="",icon="REW").end=False
    row.operator("screen.keyframe_jump",text="",icon="PREV_KEYFRAME").next=False
    row.operator("screen.animation_play",text="",icon="PAUSE" if ctx.screen.is_animation_playing else "PLAY")
    row.operator("screen.keyframe_jump",text="",icon="NEXT_KEYFRAME").next=True
    row.operator("screen.frame_jump",text="",icon="FF").end=True


def status(self,ctx):
    row=self.layout.row(align=True)
    button(row,"search","Command Search…")
    row.template_reports_banner()
    row.template_running_jobs()
    if ctx.region.width>740:
        row.separator_spacer()
        row.label(text="A / Z / E / R     •     Tab   Object / Edit     •     Shift + RMB   Modeling     •     F   Frame")


def replace_draw(name, replacement):
    cls=getattr(bpy.types,name)
    original=cls.draw
    def draw(self,ctx):
        if model_workspace(ctx):replacement(self,ctx)
        else:original(self,ctx)
    cls.draw=draw


def theme():
    t=bpy.context.preferences.themes[0]
    prefs=bpy.context.preferences
    # Match the pixel-based shelf to the surrounding controls in a high-DPI dock.
    prefs.view.ui_scale=max(.60,min(1.0,prefs.view.ui_scale*1.05/max(1,prefs.system.ui_scale)))
    ui=t.user_interface
    for name in ("regular","tool","toolbar_item","num","numslider","text","toggle","radio","tab","box","menu","menu_item"):
        widget=getattr(ui,"wcol_"+name)
        widget.roundness=.08
        widget.inner=(.245,.25,.26,1)
        widget.inner_sel=(.205,.39,.45,1)
        widget.show_shaded=False
    ui.panel_roundness=0
    ui.panel_back=(.195,.20,.205,1)
    for editor in (t.properties,t.topbar,t.statusbar,t.view_3d,t.dopesheet_editor):
        editor.space.header=(.17,.175,.18,1)
    t.preferences.space.back=(.195,.20,.205)
    grad=t.view_3d.space.gradients
    grad.background_type="LINEAR"
    grad.high_gradient=(.34,.38,.43)
    grad.gradient=(.20,.22,.235)
    t.view_3d.object_active=(.40,1.0,.48)
    t.view_3d.object_selected=(.35,.86,.46)
    t.view_3d.edge_select=(1,.65,.18)
    t.view_3d.vertex_select=(1,.83,.26)


def register_enum(name,values,default):
    def redraw(self,ctx):
        for area in ctx.screen.areas:area.tag_redraw()
    setattr(bpy.types.WindowManager,name,EnumProperty(items=[(v,v,"") for v in values],default=default,update=redraw))


def install():
    global icons
    if hasattr(bpy.types,"MAYA_PT_channel_box"):return
    icons=bpy.utils.previews.new()
    for path in (Path(__file__).parent/"maya_icons").glob("*.png"):
        icons.load(path.stem,str(path),"IMAGE")
    register_enum("maya_shelf",list(SHELVES),"Poly Modeling")
    register_enum("maya_channels",["Channel Box","Modeling Toolkit","Inputs","Attributes","Outliner"],"Channel Box")
    def reset_page(wm,ctx):wm.maya_outliner_page=0
    bpy.types.WindowManager.maya_outliner_page=bpy.props.IntProperty(default=0,min=0,options={"SKIP_SAVE"})
    bpy.types.WindowManager.maya_search=StringProperty(name="Filter",options={"TEXTEDIT_UPDATE","SKIP_SAVE"},update=reset_page)
    bpy.types.WindowManager.maya_mesh_only=bpy.props.BoolProperty(name="Meshes only",default=False,options={"SKIP_SAVE"},update=reset_page)
    # Keep stock Scene panels available in Blender's other workspaces only.
    bpy.context.preferences.active_section="INTERFACE"
    # Re-register children as well as parents. Blender otherwise promotes children
    # to top-level panels when their original parent is temporarily unregistered.
    panels=[getattr(bpy.types,n) for n in dir(bpy.types) if n.startswith("USERPREF_PT_")]
    panels=[p for p in panels if getattr(p,"bl_context",None)=="interface"]
    by_name={p.__name__:p for p in panels}
    def depth(panel):
        parent=by_name.get(getattr(panel,"bl_parent_id",""))
        return 1+depth(parent) if parent else 0
    panels.sort(key=depth)
    original_polls={p:getattr(p,"poll",None) for p in panels}
    def workspace_poll(prior):
        def poll(cls,ctx):return not model_workspace(ctx) and (prior(ctx) if prior else True)
        return classmethod(poll)
    for panel in reversed(panels):
        bpy.utils.unregister_class(panel)
    for panel in panels:
        panel.poll=workspace_poll(original_polls[panel])
        bpy.utils.register_class(panel)
    for cls in (MAYA_OT_send,MAYA_OT_merge_distance,MAYA_OT_find_non_manifold,MAYA_OT_add_input,MAYA_MT_modeling_pie,MAYA_OT_workbench_action,MAYA_OT_choose_object,*menu_classes.values(),MAYA_MT_windows,MAYA_MT_shading,MAYA_MT_lighting,MAYA_MT_show,
                MAYA_OT_shelf_events,MAYA_PT_channel_box,MAYA_PT_display_layers):
        bpy.utils.register_class(cls)
    for name,fn in (("TOPBAR_HT_upper_bar",topbar),("VIEW3D_HT_header",viewport_header),
                    ("VIEW3D_PT_tools_active",toolbox),("DOPESHEET_HT_header",time_header),("STATUSBAR_HT_header",status)):
        replace_draw(name,fn)
    bpy.types.SpacePreferences.draw_handler_add(shelf_paint,(),"WINDOW","POST_PIXEL")
    bpy.app.handlers.load_post.append(reload_shelf)
    bpy.app.timers.register(refresh_panels,first_interval=.18,persistent=True)
    bpy.app.timers.register(arm_shelf,first_interval=.1)
    theme()
