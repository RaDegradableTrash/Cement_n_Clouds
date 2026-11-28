import bpy, math
from mathutils import Vector, Matrix
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def sleeve(side):
 u=r.pose.bones['UpperArm.'+side];f=r.pose.bones['Forearm.'+side]
 a=u.head.copy();b=u.tail.copy();c=f.tail+(f.tail-f.head).normalized()*.075
 ar=u.bone.head_local;br=u.bone.tail_local;cr=f.bone.tail_local+(f.bone.tail_local-f.bone.head_local).normalized()*.075
 arm_bend=1-(b-a).normalized().dot((c-b).normalized())
 offset=Vector(((1 if side=='R' else -1)*.25*(1-smooth(3.05,3.45,c.z))*(.1+.9*smooth(.15,.55,arm_bend)),0,0))
 previous=None;rotation=None
 chord=c-a;length=chord.length;chord.normalize();mid=(a+c)*.5
 bulge=b-mid;bulge-=chord*bulge.dot(chord);bend_depth=bulge.length;bulge.normalize()
 height=max(.001,min(.18,length*.25,bend_depth*.5));radius=length*length/(8*height)+height*.5;angle=math.asin(min(1,length/(2*radius)))
 for i in range(9):
  t=i/8;phi=(2*t-1)*angle
  pos=mid-bulge*(radius-height)+chord*(radius*math.sin(phi))+bulge*(radius*math.cos(phi))+offset*math.sin(math.pi*t)
  d=(chord*math.cos(phi)-bulge*math.sin(phi))*(2*angle*radius)+offset*math.pi*math.cos(math.pi*t)
  axial=d.length/(2*((br-ar)*(1-t)+(cr-br)*t)).length;d.normalize()
  pb=r.pose.bones['SleeveFlex%02d.%s'%(i,side)]
  if previous is None:rotation=(pb.bone.tail_local-pb.bone.head_local).normalized().rotation_difference(d)@pb.bone.matrix_local.to_quaternion()
  else:rotation=previous.rotation_difference(d)@rotation
  previous=d.copy();mat=rotation.to_matrix().to_4x4()@Matrix.Diagonal((.75,axial,.75,1));mat.translation=pos;pb.matrix=mat
  for prop in ('location','rotation_quaternion','scale'):pb.keyframe_insert(prop,frame=s.frame_current,group=pb.name)
for action in list(bpy.data.actions):
 if 'HandOnChest' not in action.name or action.name.endswith('_Hold'):continue
 r.animation_data.action=action;start,end=map(int,action.frame_range)
 names=['UpperArm.R','Forearm.R']
 s.frame_set(start);first={n:r.pose.bones[n].rotation_quaternion.copy() for n in names}
 s.frame_set(end);last={n:r.pose.bones[n].rotation_quaternion.copy() for n in names}
 for frame in range(start+1,end):
  s.frame_set(frame);t=(frame-start)/(end-start);t=t*t*(3-2*t)
  for n in names:
   pb=r.pose.bones[n];pb.rotation_quaternion=first[n].slerp(last[n],t);pb.keyframe_insert('rotation_quaternion',frame=frame,group=n)
  bpy.context.view_layer.update();sleeve('R')
r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_PlushFlex.blend')
