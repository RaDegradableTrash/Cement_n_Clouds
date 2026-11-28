import bpy,math,json
from mathutils import Vector
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene;bones=list(r.pose.bones)
if r.get('gait_fix_20261010'):raise RuntimeError('Already revised; use BeforeGaitFix20261010 baseline')
def read():return {b.name:(b.location.copy(),b.rotation_quaternion.copy(),b.scale.copy()) for b in bones}
def put(p):
 for b in bones:b.rotation_mode='QUATERNION';b.location,b.rotation_quaternion,b.scale=p[b.name]
def sample(a,f):r.animation_data.action=a;s.frame_set(f);return read()
def blend(a,b,t):return {n:(a[n][0].lerp(b[n][0],t),a[n][1].slerp(b[n][1],t),a[n][2].lerp(b[n][2],t)) for n in a}
def bake(name,ps):
 old=bpy.data.actions.get(name)
 if old:bpy.data.actions.remove(old)
 a=bpy.data.actions.new(name);a.use_fake_user=True;r.animation_data.action=a
 for f,p in enumerate(ps,1):
  put(p)
  for b in bones:
   for prop in ['location','rotation_quaternion','scale']:b.keyframe_insert(prop,frame=f,group=b.name)
 for layer in a.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
def aim(n,d):
 b=r.pose.bones[n];mat=b.matrix.copy();pos=mat.translation.copy()
 mat=(b.tail-b.head).normalized().rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()@mat
 mat.translation=pos;b.matrix=mat;bpy.context.view_layer.update()
data={a.name:[sample(a,f) for f in range(1,int(a.frame_range[1])+1)] for a in list(bpy.data.actions) if 'Preview' not in a.name}
for name in ['VOY_Walk','VOY_Run']:
 old=data[name];count=len(old)-1;ps=[]
 for i in range(count):
  # Circular filter: smooth both sides of the loop boundary without a duplicate endpoint bias.
  p=blend(old[i],blend(old[(i-1)%count],old[(i+1)%count],.5),.35)
  if name=='VOY_Run':
   r.animation_data.action=None;put(p);bpy.context.view_layer.update()
   for side,sign,offset in [('L',-1,0),('R',1,math.pi)]:
    phase=i/count*math.tau+offset
    angle=math.radians(10+35*math.cos(phase))
    aim('UpperArm.'+side,(sign*.22,math.sin(angle),-math.cos(angle)))
    fore=angle+math.radians(65+8*math.sin(phase-.4))
    aim('Forearm.'+side,(sign*.06,math.sin(fore),-math.cos(fore)))
   posed=read()
   for side in ['L','R']:
    for prefix in ['UpperArm.','Forearm.']:p[prefix+side]=posed[prefix+side]
  ps.append(p)
 ps.append(blend(ps[0],ps[0],0));data[name]=ps;bake(name,ps)
# Rebuild every phase transition from the changed gait, preserving its destination.
for name,old in list(data.items()):
 if not name.startswith('PHASE_'):continue
 _,gait,frame,_,target=name.split('_');start=data['VOY_'+gait][int(frame)];end=old[-1]
 if target in ['Walk','Run']:
  end=data['VOY_'+target][round(int(frame)/(len(data['VOY_'+gait])-1)*(len(data['VOY_'+target])-1))]
 ps=[blend(start,end,(i/(len(old)-1))**2*(3-2*i/(len(old)-1))) for i in range(len(old))]
 data[name]=ps;bake(name,ps)
for name in ['VOY_WalkToJump','VOY_RunToJump','VOY_JumpLandToWalk','VOY_JumpLandToRun']:
 old=data[name];gait='Run' if 'Run' in name else 'Walk';a,b=(data['VOY_'+gait][0],old[-1]) if 'ToJump' in name else (old[0],data['VOY_'+gait][0])
 ps=[blend(a,b,(i/(len(old)-1))**2*(3-2*i/(len(old)-1))) for i in range(len(old))];data[name]=ps;bake(name,ps)
preview=[]
for n in ['VOY_Idle','VOY_Walk','VOY_Run','VOY_IdleToJump','VOY_JumpRise','VOY_JumpAirLoop','VOY_JumpFallLoop','VOY_JumpLandToIdle','VOY_DismountStart','VOY_DismountAir','VOY_DismountLand']:preview.extend(data[n])
bake('ALL_Preview_Movement_And_Gestures',preview)
r['gait_fix_20261010']=True;r.animation_data.action=bpy.data.actions['VOY_Run'];s.frame_start=1;s.frame_end=25;s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
for a in list(bpy.data.actions):
 if 'Preview' in a.name:bpy.data.actions.remove(a)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
 if o==r or o.type=='MESH' and any(m.type=='ARMATURE' and m.object==r for m in o.modifiers):o.select_set(True)
bpy.context.view_layer.objects.active=r
r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
bpy.ops.export_scene.fbx(filepath='C:/Users/Ragon/Voyage/Assets/VoyageLullaby/VoyageLullaby.fbx',use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y',use_armature_deform_only=True)
print('GAIT FIX EXPORTED')

