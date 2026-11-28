import bpy,json
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
out={}
for name in ['VOY_Idle','VOY_Run']:
 r.animation_data.action=bpy.data.actions[name];out[name]=[]
 for f in (1,4,7,10,13,16,19,22,25):
  s.frame_set(f);out[name].append({'frame':f,'bones':{n: {'head':list(r.pose.bones[n].head),'tail':list(r.pose.bones[n].tail),'q':list(r.pose.bones[n].rotation_quaternion)} for n in ['UpperArm.L','Forearm.L','Hand.L']}})
json.dump(out,open('C:/Users/Ragon/Voyage/Logs/ArmInspect.json','w'),indent=2)
