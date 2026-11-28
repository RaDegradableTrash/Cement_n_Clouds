import bpy
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
for n in ['VOY_Walk','VOY_Run']:
 a=bpy.data.actions[n];r.animation_data.action=a;out=[]
 for f in range(1,int(a.frame_range[1])+1):
  s.frame_set(f);p=r.pose.bones['Foot.L'].head;out.append(tuple(p))
 print(n,[(i+1,round(p[1],2),round(p[2],2),round((p[1]-out[i-1][1])*30*.52,2)) for i,p in enumerate(out) if i and p[2]<.3])
