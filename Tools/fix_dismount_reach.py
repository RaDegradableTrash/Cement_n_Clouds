import bpy,math
from mathutils import Vector,Quaternion
rig=bpy.data.objects['Voyage_Rig'];scene=bpy.context.scene
# The rig faces +Y: positive rotation about world X brings a hanging arm forward.
for name in ('VOY_DismountStart','VOY_DismountAir'):
    a=bpy.data.actions[name];rig.animation_data.action=a
    for f in range(1,int(a.frame_range[1])+1):
        scene.frame_set(f)
        t=(f-1)/6 if name.endswith('Start') else max(0,1-(f-1)/8)
        t=t*t*(3-2*t)
        for side in ('L','R'):
            b=rig.pose.bones['UpperArm.'+side]
            axis=b.bone.matrix_local.to_quaternion().inverted()@Vector((1,0,0))
            b.rotation_quaternion=Quaternion(axis,math.radians(96)*t)@b.rotation_quaternion
            b.keyframe_insert('rotation_quaternion',frame=f,group=b.name)
rig.animation_data.action=bpy.data.actions['VOY_Walk'];scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
for a in list(bpy.data.actions):
    if 'Preview' in a.name:bpy.data.actions.remove(a)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o==rig or o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers):o.select_set(True)
bpy.context.view_layer.objects.active=rig
rig.animation_data.action=bpy.data.actions['VOY_Idle'];scene.frame_set(1)
bpy.ops.export_scene.fbx(filepath='C:/Users/Ragon/Voyage/Assets/VoyageLullaby/VoyageLullaby.fbx',use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y',use_armature_deform_only=True)
