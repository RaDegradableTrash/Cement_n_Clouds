import bpy,bmesh
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
for a in list(bpy.data.actions):
    if 'Preview' in a.name:bpy.data.actions.remove(a)
# Clothing construction modifiers are static in the bind pose. Evaluate them
# once for export rather than rebuilding subdivision/thickness on every frame
# of every action. The editable .blend has already been saved by the caller.
r.data.pose_position='REST';bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    if o.type!='MESH' or not o.name.startswith('Wear_'):continue
    bpy.context.view_layer.objects.active=o
    for mod in list(o.modifiers):
        if mod.type=='ARMATURE':break
        bpy.ops.object.modifier_apply(modifier=mod.name)
    # Explicitly tessellate the curved lapel/cuff cuts. Unity's FBX importer
    # can otherwise reject a non-planar ngon even though Blender renders it.
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
    bm.to_mesh(o.data);bm.free();o.data.update()
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o==r or o.type=='MESH' and not o.hide_render and any(m.type=='ARMATURE' and m.object==r for m in o.modifiers):o.select_set(True)
bpy.context.view_layer.objects.active=r
r.data.pose_position='POSE';r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
bpy.ops.export_scene.fbx(filepath='C:/Users/Ragon/Voyage/Assets/VoyageLullaby/VoyageLullaby.fbx',use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y',use_armature_deform_only=True)
print('FULL CHARACTER EXPORTED',len(bpy.data.actions))
