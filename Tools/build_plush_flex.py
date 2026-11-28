import bpy,math,json,sys
from mathutils import Vector,Matrix
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
objs=[bpy.data.objects[n] for n in ('Wear_LooseJacket','Wear_TShirt')]
steps=9
rest={}
for side in ('L','R'):
 u=r.data.bones['UpperArm.'+side];f=r.data.bones['Forearm.'+side]
 rest[side]=(u.head_local.copy(),u.tail_local.copy(),f.tail_local+(f.tail_local-f.head_local).normalized()*.075)
def curve(a,b,c,t):return a*(1-t)**2+b*2*t*(1-t)+c*t*t
def tangent(a,b,c,t):return ((b-a)*(1-t)+(c-b)*t).normalized()
bpy.context.view_layer.objects.active=r;bpy.ops.object.mode_set(mode='EDIT')
for side in ('L','R'):r.data.edit_bones['UpperArm.'+side].use_connect=False
for side in ('L','R'):
 a,b,c=rest[side]
 for i in range(steps):
  t=i/(steps-1);name='SleeveFlex%02d.%s'%(i,side);bone=r.data.edit_bones.get(name) or r.data.edit_bones.new(name)
  bone.head=curve(a,b,c,t);bone.tail=bone.head+tangent(a,b,c,t)*.08;bone.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT')
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
for o in objs:
 for v in o.data.vertices:
  p=v.co;ax=abs(p.x);side='R' if p.x>0 else 'L';a,b,c=rest[side]
  lo,hi=0.,1.
  for _ in range(20):
   t=(lo+hi)/2
   if abs(curve(a,b,c,t).x)<ax:lo=t
   else:hi=t
  t=(lo+hi)/2;idx=t*(steps-1);i=min(steps-2,int(idx));frac=idx-i
  gate=smooth(2.55,2.88,p.z);gate=gate+(1-gate)*smooth(.96,1.16,ax)
  aw=smooth(.60,1.02,ax)*gate
  ch=smooth(2.28,2.7,p.z);hp=1-smooth(1.95,2.24,p.z)
  ws={'Chest':(1-aw)*ch,'Spine':(1-aw)*(1-ch)*(1-hp),'Hips':(1-aw)*(1-ch)*hp,'SleeveFlex%02d.%s'%(i,side):aw*(1-frac),'SleeveFlex%02d.%s'%(i+1,side):aw*frac}
  for g in list(v.groups):o.vertex_groups[g.group].remove([v.index])
  for name,w in ws.items():
   if w>1e-7:
    g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name);g.add([v.index],w,'REPLACE')
# Keep evaluation cheap while adding new deform channels.
mods=[(m,m.show_viewport) for o in bpy.data.objects if o.type=='MESH' for m in o.modifiers]
for m,_ in mods:m.show_viewport=False
all_actions='--all-actions' in sys.argv
names=None if all_actions else ['VOY_Idle','VOY_Walk','VOY_Run','NPC_CarryBoth_Hold','NPC_HandOnChest_Hold','NPC_OfferBothHands_Hold','NPC_OfferOneHand_Hold','NPC_WaveHello_Hold','VOY_JumpRise_LeadL','VOY_JumpRise_LeadR']
for action in list(bpy.data.actions):
 if 'Preview' in action.name or (names and action.name not in names):continue
 for side in ('L','R'):r.pose.bones['UpperArm.'+side].location=(0,0,0)
 r.animation_data.action=action
 original_locations={}
 for fno in range(int(action.frame_range[0]),int(action.frame_range[1])+1):
  s.frame_set(fno);original_locations[fno]={side:r.pose.bones['UpperArm.'+side].location.copy() for side in ('L','R')}
 for fno in range(int(action.frame_range[0]),int(action.frame_range[1])+1):
  s.frame_set(fno)
  for side in ('L','R'):
   u=r.pose.bones['UpperArm.'+side];f=r.pose.bones['Forearm.'+side]
   u.location=original_locations[fno][side];bpy.context.view_layer.update()
   sign=1 if side=='R' else -1
   arm_bend=1-(u.tail-u.head).normalized().dot((f.tail-f.head).normalized())
   motion_space=max(smooth(.15,.55,arm_bend),smooth(.10,.25,abs((u.tail-u.head).normalized().y)))
   shoulder_space=.45+.10*motion_space
   if action.name=='VOY_Idle':shoulder_space=.50
   mat=u.matrix.copy();mat.translation.x+=sign*shoulder_space;u.matrix=mat
   u.keyframe_insert('location',frame=fno,group=u.name);bpy.context.view_layer.update()
   old_c=f.tail.copy();sign=1 if side=='R' else -1
   old_c.x-=sign*shoulder_space
   if action.name=='VOY_Idle':
    for bone,target in [(u,Vector((sign*.22,.02,-1)).normalized()),(f,Vector((sign*.10,.14,-1)).normalized())]:
     mat=bone.matrix.copy();pos=mat.translation.copy();mat=(bone.tail-bone.head).normalized().rotation_difference(target).to_matrix().to_4x4()@mat;mat.translation=pos;bone.matrix=mat
     bpy.context.view_layer.update();bone.keyframe_insert('rotation_quaternion',frame=fno,group=bone.name)
   contact_pose=(1-smooth(.15,.30,abs(old_c.x)))*smooth(-.6,-.2,old_c.y)
   if 'HandOnChest' in action.name:
    contact_pose=max(contact_pose,(1-smooth(.30,.70,abs(old_c.x)))*smooth(-.9,-.3,old_c.y))
   if contact_pose>0:
    for bone,target in [(u,Vector((sign*.346844,.780399,-.520266)).normalized()),(f,Vector((-sign*.40,.72,.55)).normalized())]:
     direction=(bone.tail-bone.head).normalized();q=direction.rotation_difference(target)
     q=Matrix.Identity(3).to_quaternion().slerp(q,contact_pose)
     mat=bone.matrix.copy();pos=mat.translation.copy();mat=q.to_matrix().to_4x4()@mat;mat.translation=pos;bone.matrix=mat
     bpy.context.view_layer.update();bone.keyframe_insert('rotation_quaternion',frame=fno,group=bone.name)
   a=u.head.copy();b=u.tail.copy();c=f.tail+(f.tail-f.head).normalized()*.075
   sign=1 if side=='R' else -1
   ar,br,cr=rest[side]
   contact=(1-smooth(.15,.30,abs(c.x)))*smooth(-.6,-.2,c.y)
   # Preserve the authored elbow bend.
   arm_bend=1-(b-a).normalized().dot((c-b).normalized())
   offset=Vector((sign*.25*(1-smooth(3.05,3.45,c.z))*(.1+.9*smooth(.15,.55,arm_bend)),0,0))
   previous_direction=None;previous_rotation=None
   for i in range(steps):
    t=i/(steps-1);pos=curve(a,b,c,t);pos+=offset*math.sin(math.pi*t)
    direction=((b-a)*(1-t)+(c-b)*t)*2+offset*math.pi*math.cos(math.pi*t)
    if True:
     chord=c-a;length=chord.length;chord.normalize();mid=(a+c)*.5
     bulge=b-mid;bulge-=chord*bulge.dot(chord);bend_depth=bulge.length;bulge.normalize()
     height=max(.001,min(.18,length*.25,bend_depth*.5));radius=length*length/(8*height)+height*.5
     angle=math.asin(min(1,length/(2*radius)));phi=(2*t-1)*angle
     arc=mid-bulge*(radius-height)+chord*(radius*math.sin(phi))+bulge*(radius*math.cos(phi))
     derivative=(chord*math.cos(phi)-bulge*math.sin(phi))*(2*angle*radius)
     pos=arc+offset*math.sin(math.pi*t);direction=derivative+offset*math.pi*math.cos(math.pi*t)
    axial=direction.length/(((br-ar)*(1-t)+(cr-br)*t)*2).length;direction.normalize()
    pb=r.pose.bones['SleeveFlex%02d.%s'%(i,side)]
    if previous_direction is None:
     rotation=(pb.bone.tail_local-pb.bone.head_local).normalized().rotation_difference(direction) @ pb.bone.matrix_local.to_quaternion()
    else:rotation=previous_direction.rotation_difference(direction) @ previous_rotation
    previous_direction=direction.copy();previous_rotation=rotation.copy()
    mat=rotation.to_matrix().to_4x4()
    mat=mat@Matrix.Diagonal((.75,axial,.75,1));mat.translation=pos;pb.matrix=mat;pb.rotation_mode='QUATERNION'
    for prop in ('location','rotation_quaternion','scale'):pb.keyframe_insert(prop,frame=fno,group=pb.name)
 for layer in action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     if 'SleeveFlex' in fc.data_path:
      for k in fc.keyframe_points:k.interpolation='LINEAR'
 print('SLEEVE',action.name,flush=True)
# Match each phase entry exactly, including sleeve helper orientation.
# Tiny authored main-bone differences must not amplify into cuff twist.
if all_actions:
 for action in list(bpy.data.actions):
  if not action.name.startswith(('PHASE_','JUMP_')):continue
  parts=action.name.split('_');source=bpy.data.actions.get('VOY_'+parts[1])
  if not source:continue
  r.animation_data.action=source;s.frame_set(int(source.frame_range[0])+int(parts[2]))
  transforms={pb.name:(pb.location.copy(),pb.rotation_quaternion.copy(),pb.scale.copy()) for pb in r.pose.bones}
  r.animation_data.action=action;start=int(action.frame_range[0]);s.frame_set(start)
  for name,(loc,rot,scale) in transforms.items():
   pb=r.pose.bones[name];pb.location=loc;pb.rotation_quaternion=rot;pb.scale=scale
   for prop in ('location','rotation_quaternion','scale'):pb.keyframe_insert(prop,frame=start,group=name)
for m,visible in mods:m.show_viewport=visible
body=bpy.data.objects['Plane.001'];group=body.vertex_groups['ClothingVisibleBody']
for vertex in body.data.vertices:
 p=body.matrix_world@vertex.co;group.add([vertex.index],1.0 if p.z<1.65 or abs(p.x)>1.64 else 0.0,'REPLACE')
r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_PlushFlex.blend')
if all_actions:exec(compile(open('Tools/repair_plush_transitions.py').read(),'repair_plush_transitions.py','exec'))
if all_actions:exec(compile(open('Tools/repair_idle_endpoints.py').read(),'repair_idle_endpoints.py','exec'))
exec(compile(open('Tools/render_clothing_review.py').read(),'render','exec'))
















