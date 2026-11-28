"""Keep transitions continuous with the relaxed idle arm pose."""
import bpy
exec(compile(open('Tools/repair_plush_transitions.py').read().split('for action in list(bpy.data.actions):')[0],'sleeve_helpers','exec'))
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
names=[part+'.'+side for side in ('L','R') for part in ('UpperArm','Forearm')]
r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
idle={n:(r.pose.bones[n].rotation_quaternion.copy(),r.pose.bones[n].location.copy()) for n in names}
for action in list(bpy.data.actions):
 enter=action.name.startswith('VOY_IdleTo') or (action.name.startswith('NPC_') and action.name.endswith('_Enter'))
 leave=action.name.endswith(('ToIdle','To_Idle')) or (action.name.startswith('NPC_') and action.name.endswith('_Exit'))
 if not enter and not leave:continue
 r.animation_data.action=action;start,end=map(int,action.frame_range)
 s.frame_set(start if enter else end)
 correction={n:(idle[n][0]@r.pose.bones[n].rotation_quaternion.inverted(),idle[n][1]-r.pose.bones[n].location) for n in names}
 original={}
 for frame in range(start,end+1):
  s.frame_set(frame);original[frame]={n:(r.pose.bones[n].rotation_quaternion.copy(),r.pose.bones[n].location.copy()) for n in names}
 for frame in range(start,end+1):
  s.frame_set(frame);t=(frame-start)/max(1,end-start);t=t*t*(3-2*t);weight=1-t if enter else t
  for n in names:
   pb=r.pose.bones[n];q,loc=original[frame][n];delta,shift=correction[n]
   pb.rotation_quaternion=q.slerp(delta@q,weight);pb.location=loc+shift*weight
   for prop in ('rotation_quaternion','location'):pb.keyframe_insert(prop,frame=frame,group=n)
  bpy.context.view_layer.update();sleeve('L');sleeve('R')
r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_PlushFlex.blend')
