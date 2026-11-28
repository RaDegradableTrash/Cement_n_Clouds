import bpy
r=bpy.data.objects['Voyage_Rig'];r.animation_data.action=bpy.data.actions['VOY_Run']
for f in [1,6,12,18,24]:
 bpy.context.scene.frame_set(f)
 print(f,[(n,tuple(round(x,3) for x in r.pose.bones[n].scale),tuple(round(x,3) for x in r.pose.bones[n].location)) for n in ['Hips','Thigh.L','Shin.L','Foot.L']])
