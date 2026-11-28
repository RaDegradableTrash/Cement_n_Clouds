import bpy
r=bpy.data.objects['Voyage_Rig'];r.data.pose_position='POSE';r.animation_data.action=bpy.data.actions['VOY_Idle'];bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
exec(compile(open('Tools/export_character_full.py').read(),'export_character_full.py','exec'))
