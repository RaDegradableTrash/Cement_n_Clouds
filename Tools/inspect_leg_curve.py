import bpy,math,json
r=bpy.data.objects['Voyage_Rig'];a=bpy.data.actions['VOY_Run'];r.animation_data.action=a
for f in range(1,26):
 bpy.context.scene.frame_set(f)
 print('LEG',f,[(n,tuple(round(x,3) for x in r.pose.bones[n].rotation_quaternion)) for n in ['Thigh.L','Shin.L']])
