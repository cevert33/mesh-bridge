# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

"""Key bindings for the embedded Maya AZERTY preset, grouped by editor context."""
def apply(data):
    maps = {name: content["items"] for name, context, content in data}

    def bind(contexts, chord, operator, **props):
        tokens = chord.split("+")
        event = {"type":tokens[-1], "value":"PRESS"}
        for modifier in tokens[:-1]:
            event[modifier.lower()] = True
        def matches(e):
            return e["type"]==event["type"] and e.get("key_modifier","NONE")=="NONE" and (
                e.get("any") or all(bool(e.get(k))==bool(event.get(k)) for k in ("shift","ctrl","alt","oskey")))
        for context in contexts:
            items = maps[context]
            items[:] = [item for item in items if not matches(item[1])]
            items.insert(0,(operator,dict(event),{"properties":list(props.items())} if props else None))

    obj, mesh, uv = ("Object Mode",), ("Mesh",), ("UV Editor",)
    edit = obj + mesh
    view = ("3D View",) + edit
    animation = ("Graph Editor","Dopesheet","NLA Editor","Sequencer")
    for chord, op in (("CTRL+O","wm.open_mainfile"),("CTRL+S","wm.save_mainfile"),("CTRL+SHIFT+S","wm.save_as_mainfile"),("CTRL+N","wm.read_homefile"),("CTRL+Q","wm.quit_blender")):
        bind(("Window",),chord,op)

    for chord, op in (("CTRL+Z","ed.undo"),("CTRL+Y","ed.redo"),("CTRL+SHIFT+Z","ed.redo")):
        bind(("Screen",),chord,op)
    # Bare Maya Z is the move key in the AZERTY physical layout. Use W for bare undo.
    bind(view,"W","ed.undo")
    bind(view,"SHIFT+W","ed.redo")
    bind(view,"G","screen.repeat_last")
    bind(view,"F","view3d.view_selected")
    bind(view,"Q","view3d.view_all")
    bind(view,"SHIFT+Q","view3d.view_all",use_all_regions=True)
    bind(view,"SHIFT+F","view3d.view_selected",use_all_regions=True)
    bind(view,"CTRL+ONE","view3d.localview")
    bind(view,"SHIFT+I","view3d.localview")
    bind(view,"CTRL+SPACE","screen.screen_full_area")
    bind(view,"SPACE","maya.space")
    for chord, mode in (("FOUR","WIREFRAME"),("FIVE","SOLID"),("SIX","MATERIAL"),("SEVEN","RENDERED")):
        bind(view,chord,"wm.context_set_enum",data_path="space_data.shading.type",value=mode)
    for chord, level in (("ONE","1"),("TWO","2"),("THREE","3")):
        bind(edit,chord,"maya.preview",level=level)
    for chord, action in (("TAB","TOGGLE"),("F8","TOGGLE"),("F9","VERT"),("F10","EDGE"),("F11","FACE"),("F7","MULTI"),("F12","UV"),("ALT+F12","ISLAND"),
                           ("CTRL+F9","VERT"),("CTRL+F10","EDGE"),("CTRL+F11","FACE"),("CTRL+F12","UV")):
        bind(edit,chord,"maya.component",kind=action)
    for chord in ("RIGHTMOUSE","CTRL+RIGHTMOUSE","SHIFT+A"):
        bind(edit,chord,"wm.call_menu_pie",name="MAYA_MT_components")
    bind(edit,"SHIFT+RIGHTMOUSE","wm.call_menu_pie",name="MAYA_MT_modeling_pie")
    for chord in ("CTRL+RET","CTRL+NUMPAD_ENTER"):
        bind(edit+uv,chord,"maya.send")
    for chord, setting in (("X","GRID"),("C","EDGE"),("V","VERTEX"),("J","INCREMENT")):
        bind(edit,chord,"maya.hold",setting=setting)
        bind(edit,"SHIFT+"+chord,"maya.hold",setting=setting)
    bind(obj,"D","maya.hold",setting="PIVOT")
    bind(obj,"INSERT","wm.context_toggle",data_path="tool_settings.use_transform_data_origin")
    for ctx, prefix, hide, reveal in ((obj,"object","object.hide_view_set","object.hide_view_clear"),(mesh,"mesh","mesh.hide","mesh.reveal")):
        for chord, action in (("CTRL+SHIFT+A","SELECT"),("ALT+D","DESELECT"),("CTRL+SHIFT+I","INVERT")):
            bind(ctx,chord,prefix+".select_all",action=action)
        bind(ctx,"CTRL+H",hide,unselected=False)
        bind(ctx,"ALT+H",hide,unselected=True)
        for chord in ("SHIFT+H","CTRL+ALT+H"):
            bind(ctx,chord,reveal,select=False)
        bind(ctx,"CTRL+T","wm.tool_set_by_id",name="builtin.transform")
    bind(edit,"CTRL+A","maya.attributes")
    bind(mesh,"B","wm.context_toggle",data_path="tool_settings.use_proportional_edit")
    bind(obj,"B","wm.context_toggle",data_path="tool_settings.use_proportional_edit_objects")
    for chord,variant in (("CTRL+D","NORMAL"),("SHIFT+D","REPEAT"),("CTRL+SHIFT+D","SPECIAL")):
        bind(obj,chord,"maya.duplicate",variant=variant)
    bind(edit,"CTRL+LEFTMOUSE","view3d.select",deselect=True)
    bind(edit,"CTRL+SHIFT+LEFTMOUSE","view3d.select",extend=True)
    bind(mesh,"CTRL+D","mesh.duplicate")
    bind(obj,"P","object.parent_set",type="OBJECT",keep_transform=True)
    bind(obj,"SHIFT+P","object.parent_clear",type="CLEAR_KEEP_TRANSFORM")
    bind(obj,"CTRL+G","maya.group")
    bind(obj,"UP_ARROW","object.select_hierarchy",direction="PARENT",extend=False)
    bind(obj,"DOWN_ARROW","object.select_hierarchy",direction="CHILD",extend=False)
    bind(mesh,"CTRL+E","view3d.edit_mesh_extrude_move_normal")
    bind(mesh,"CTRL+B","mesh.bevel",affect="EDGES")
    bind(mesh,"CTRL+SHIFT+X","mesh.knife_tool")
    bind(mesh,"CTRL+SHIFT+Q","wm.tool_set_by_id",name="builtin.poly_build")
    bind(mesh,"GRLESS","mesh.select_less")
    bind(mesh,"SHIFT+GRLESS","mesh.select_more")
    for chord, clockwise in (("CTRL+ALT+LEFT_ARROW",False),("CTRL+ALT+RIGHT_ARROW",True)):
        bind(mesh,chord,"mesh.edge_rotate",use_ccw=not clockwise)
    for chord in ("CTRL+DEL","CTRL+BACK_SPACE"):
        bind(mesh,chord,"mesh.dissolve_mode")
    for ctx in (obj,("Pose",)):
        for chord, keyset in (("S","LocRotScale"),("SHIFT+Z","Location"),("SHIFT+E","Rotation"),("SHIFT+R","Scaling")):
            bind(ctx,chord,"anim.keyframe_insert_by_name",type=keyset)
    bind(view,"ALT+X","view3d.walk")
    bind(view,"ALT+FIVE","wm.context_toggle",data_path="space_data.overlay.show_wireframes")
    for chord, prop in (("ALT+ONE","show_object_viewport_curve"),("ALT+TWO","show_object_viewport_mesh")):
        bind(view,chord,"wm.context_toggle",data_path="space_data."+prop)
    bind(view,"CTRL+F","wm.search_menu")
    bind(view,"ALT+P","view3d.view_persportho")
    bind(view,"SHIFT+SPACE","screen.screen_full_area",use_hide_panels=True)
    for chord, workspace in (("F2","Modeling"),("F4","Animation"),("F6","Rendering")):
        bind(view,chord,"maya.workspace",workspace=workspace)
    for ctx in (view,animation):
        bind(ctx,"ALT+V","screen.animation_play")
        bind(ctx,"ALT+SHIFT+V","screen.frame_jump",end=False)
        for chord, next_key in (("COMMA",False),("PERIOD",True)):
            bind(ctx,chord,"screen.keyframe_jump",next=next_key)
            bind(ctx,"ALT+"+chord,"screen.frame_offset",delta=1 if next_key else -1)

    for ctx,prefix in ((("Graph Editor",),"graph"),(("Dopesheet",),"action"),(("Sequencer",),"sequencer"),(("Node Editor",),"node")):
        bind(ctx,"A",prefix+".view_all")
        bind(ctx,"F",prefix+".view_selected")
    for ctx,prefix in ((("Graph Editor",),"graph"),(("Dopesheet",),"action")):
        bind(ctx,"T",prefix+".view_frame")
        bind(ctx,"G","anim.scene_range_frame")
        bind(ctx,"H","anim.channels_setting_enable",type="PROTECT")
        bind(ctx,"J","anim.channels_setting_disable",type="PROTECT")
    bind(("Graph Editor",),"D","graph.handle_type",type="AUTO")
    bind(("Sequencer",),"SHIFT+K","sequencer.split",type="SOFT")
    for chord, side in (("COMMA",False),("PERIOD",True)):
        bind(("Sequencer",),chord,"sequencer.strip_jump",next=side)
    bind(("Outliner",),"RET","outliner.item_rename")
    bind(("Outliner",),"F","outliner.show_active")
    for chord,op in (("CTRL+C","node.clipboard_copy"),("CTRL+V","node.clipboard_paste"),("COMMA","node.select_linked_to"),("PERIOD","node.select_linked_from")):
        bind(("Node Editor",),chord,op)
    # Blender names these operators after the direction of the link relative to the newly selected node.
    for chord,op in (("CTRL+C","uv.copy"),("CTRL+V","uv.paste"),("CTRL+U","uv.unwrap"),("SHIFT+S","uv.stitch"),("F","image.view_selected"),("Q","image.view_all")):
        bind(uv,chord,op)
    bind(uv,"CTRL+L","maya.layout_uvs")
    bind(uv,"SHIFT+X","uv.mark_seam",clear=False)
    bind(uv,"SEVEN","wm.context_toggle",data_path="space_data.uv_editor.show_stretch")
    for chord, tool in (("A","builtin.select_box"),("Z","builtin.move"),("E","builtin.rotate"),("R","builtin.scale")):
        bind(uv,chord,"wm.tool_set_by_id",name=tool)
    bind(uv,"F8","maya.component",kind="RETURN_OBJECT")
    bind(uv,"F12","maya.component",kind="RETURN_EDIT")
    bind(uv,"TAB","maya.component",kind="RETURN_OBJECT")
    for chord, brush in (("ZERO","Mask"),("ONE","Draw"),("TWO","Smooth"),("THREE","Relax Slide"),("FOUR","Grab"),("FIVE","Pinch/Magnify"),("SIX","Flatten/Contrast"),("EIGHT","Airbrush")):
        bind(("Sculpt",),"CTRL+"+chord,"brush.asset_activate",asset_library_type="ESSENTIALS",relative_asset_identifier="brushes/essentials_brushes-mesh_sculpt.blend/Brush/"+brush)
    for chord,brush in (("ONE","Density"),("TWO","Comb"),("SIX","Smooth")):
        bind(("Sculpt Curves",),"CTRL+"+chord,"brush.asset_activate",asset_library_type="ESSENTIALS",relative_asset_identifier="brushes/essentials_brushes-curve_sculpt.blend/Brush/"+brush)
    bind(("Sculpt",),"CTRL+SHIFT+I","paint.mask_flood_fill",mode="INVERT")
    bind(("Sculpt",),"SHIFT+U","paint.mask_flood_fill",mode="VALUE",value=0.0)
    bind(("Sculpt",),"F","view3d.view_selected")
    for chord, prop in (("B","size"),("M","strength")):
        bind(("Sculpt",),chord,"wm.radial_control",data_path_primary="tool_settings.sculpt.brush."+prop,release_confirm=True)
    for ctx in (view,animation):
        bind(ctx,"ALT+SHIFT+T","marker.add")
    # Global rendering must not pre-empt Ctrl Enter or the UV/shell selection keys.
    def reserved(row):
        op,event,_=row
        key=event["type"]
        if event.get("shift"):return False
        if key in {"RET","NUMPAD_ENTER"}:
            return op=="render.render" and event.get("ctrl") and not event.get("alt")
        return key in {"F2","F4","F6","F7","F8","F9","F10","F11","F12"} and (not event.get("alt") or key=="F12" and not event.get("ctrl"))
    for context in ("Window","Screen","Screen Editing"):
        if context in maps:
            maps[context][:]=[row for row in maps[context] if not reserved(row)]
