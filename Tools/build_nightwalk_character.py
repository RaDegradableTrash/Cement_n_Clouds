"""Original monochrome chibi character, Yomawari-inspired silhouette; +Y forward.
Rebuild all geometry and animation. Existing clip names remain the gameplay API.
Run from Blender background; outputs a candidate before publishing.
"""
import bpy, math, json, sys
from mathutils import Vector, Quaternion, Matrix
from pathlib import Path
ROOT=Path('C:/Users/Ragon/Voyage')
contract=json.loads((ROOT/'Logs/RedesignActionContract.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
s=bpy.context.scene;s.render.fps=30
palette={'Ink':(.022,.025,.032,1),'Hair':(.085,.09,.105,1),'HairLight':(.15,.16,.18,1),'Skin':(.88,.77,.65,1),'White':(.85,.86,.84,1),'Coat':(.19,.21,.24,1),'Pants':(.085,.095,.12,1),'Sole':(.27,.28,.30,1),'Cheek':(.65,.37,.34,1)}
mats={}
for n,c in palette.items():
 m=bpy.data.materials.new('Night_'+n);m.diffuse_color=c;mats[n]=m
arm=bpy.data.armatures.new('NightwalkSkeleton');r=bpy.data.objects.new('Voyage_Rig',arm);s.collection.objects.link(r)
bpy.context.view_layer.objects.active=r;r.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,parent=None):
 b=arm.edit_bones.new(n);b.head=h;b.tail=t
 if parent:b.parent=arm.edit_bones[parent]
 return b
bone('Root',(0,0,0),(0,0,.2))
bone('Hips',(0,0,1.02),(0,0,1.2),'Root');bone('Spine',(0,0,1.2),(0,0,1.43),'Hips')
bone('Chest',(0,0,1.43),(0,0,1.69),'Spine');bone('Neck',(0,0,1.69),(0,0,1.9),'Chest');bone('Head',(0,0,1.9),(0,0,2.8),'Neck')
for side,sg in [('L',-1),('R',1)]:
 bone('Shoulder.'+side,(0,0,1.66),(sg*.36,0,1.64),'Chest')
 bone('UpperArm.'+side,(sg*.36,0,1.64),(sg*.61,0,1.36),'Shoulder.'+side)
 bone('Forearm.'+side,(sg*.61,0,1.36),(sg*.74,.025,1.12),'UpperArm.'+side)
 bone('Hand.'+side,(sg*.74,.025,1.12),(sg*.78,.03,1.01),'Forearm.'+side)
 bone('Thigh.'+side,(sg*.20,0,1.06),(sg*.205,.045,.64),'Hips')
 bone('Shin.'+side,(sg*.205,.045,.64),(sg*.21,0,.20),'Thigh.'+side)
 bone('Foot.'+side,(sg*.21,0,.20),(sg*.21,.19,.12),'Shin.'+side)
 bone('Toe.'+side,(sg*.21,.19,.12),(sg*.21,.30,.12),'Foot.'+side)
bpy.ops.object.mode_set(mode='OBJECT');r.show_in_front=True
groups={}
def attach(o,group,mat,weights):
 o.name=group;o.data.materials.append(mats[mat]);groups.setdefault(group,[]).append(o)
 for p in o.data.polygons:p.use_smooth=True
 for v in o.data.vertices:
  p=o.matrix_world@v.co
  w=weights(p) if callable(weights) else {weights:1}
  for n,val in w.items():
   vg=o.vertex_groups.get(n) or o.vertex_groups.new(name=n);vg.add([v.index],val,'REPLACE')
 return o
def ell(group,mat,pos,size,weights,rotation=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=pos)
 o=bpy.context.object;o.scale=size;o.rotation_euler[1]=rotation
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return attach(o,group,mat,weights)
def mesh(group,mat,verts,faces,weights):
 me=bpy.data.meshes.new(group);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(group,me);s.collection.objects.link(o);return attach(o,group,mat,weights)
def tube(group,mat,points,radii,weights):
 vs=[];fs=[];N=20
 for i,p in enumerate(points):
  p=Vector(p);d=Vector(points[min(i+1,len(points)-1)])-Vector(points[max(0,i-1)]);d.normalize()
  a=d.cross(Vector((0,1,0))).normalized();b=d.cross(a).normalized()
  rad=radii[i];rx,ry=(rad,rad) if isinstance(rad,(float,int)) else rad
  for j in range(N):vs.append(p+a*rx*math.cos(j*math.tau/N)+b*ry*math.sin(j*math.tau/N))
  if i:
   for j in range(N):fs.append(((i-1)*N+j,(i-1)*N+(j+1)%N,i*N+(j+1)%N,i*N+j))
 fs += [tuple(reversed(range(N))),tuple((len(points)-1)*N+j for j in range(N))]
 return mesh(group,mat,vs,fs,weights)
def blendweight(a,b,t):t=max(0,min(1,t));return {a:1-t,b:t}
def bodyweight(p):
 return blendweight('Hips','Chest',(p.z-1.12)/.40)
# Clothes are the visible body, with no hidden skin shell underneath.
ell('Wear_LooseJacket','Coat',(0,-.015,1.39),(.43,.265,.39),bodyweight)
ell('Wear_LooseJacket','Ink',(0,-.015,1.10),(.405,.255,.095),'Hips')
ell('Wear_TShirt','White',(0,.243,1.48),(.15,.035,.225),'Chest')
for sg in [-1,1]:
 mesh('Wear_TShirt','White',[(sg*.06,.265,1.73),(sg*.21,.257,1.68),(sg*.10,.279,1.51)],[(0,1,2)],'Chest')
 ell('Wear_LooseJacket','Ink',(sg*.265,.227,1.26),(.075,.023,.028),bodyweight,sg*.20)
ell('Wear_TShirt','White',(0,.012,1.78),(.14,.12,.12),'Neck')
for side,sg in [('L',-1),('R',1)]:
 def aw(p,side=side,sg=sg):
  return blendweight('UpperArm.'+side,'Forearm.'+side,(1.46-p.z)/.22)
 points=[(sg*.35,0,1.65),(sg*.43,0,1.57),(sg*.53,0,1.46),(sg*.61,0,1.36),(sg*.66,.008,1.27),(sg*.71,.019,1.17),(sg*.735,.024,1.12)]
 tube('Wear_LooseJacket','Coat',points,[.17,.19,.18,.17,.16,.135,.11],aw)
 ell('Wear_LooseJacket','Coat',(sg*.36,0,1.64),(.18,.17,.17),'UpperArm.'+side)
 ell('Wear_LooseJacket','Ink',(sg*.735,.024,1.12),(.118,.12,.072),'Forearm.'+side)
 ell('Hands','Skin',(sg*.775,.035,1.035),(.086,.095,.115),'Hand.'+side)
 def lw(p,side=side):return blendweight('Thigh.'+side,'Shin.'+side,(.74-p.z)/.20)
 tube('Wear_Trousers','Pants',[(sg*.20,0,1.12),(sg*.20,0,1.0),(sg*.203,.018,.84),(sg*.205,.045,.64),(sg*.208,.022,.43),(sg*.21,0,.26)],[.18,.18,.16,.145,.13,.12],lw)
 ell('Wear_Boots','Ink',(sg*.21,.075,.19),(.16,.24,.16),'Foot.'+side)
 ell('Wear_Boots','Sole',(sg*.21,.08,.07),(.163,.243,.055),'Foot.'+side)
 ell('Wear_Boots','White',(sg*.21,.215,.205),(.10,.043,.035),'Foot.'+side)
# Warm, flat oval face, broad dark silhouette and tapered fringe locks.
ell('Hair','Hair',(0,-.075,2.53),(.79,.57,.72),'Head')
# Face panel sits in front of hair; it is a complete volume, not a decal.
ell('Face','Skin',(0,.23,2.35),(.65,.435,.54),'Head')
for sg in [-1,1]:
 ell('Face','Skin',(sg*.65,.10,2.28),(.12,.115,.16),'Head')
 ell('Eyes','Ink',(sg*.24,.646,2.29),(.042,.028,.105),'Head')
 ell('FaceDetails','Cheek',(sg*.37,.610,2.16),(.065,.016,.025),'Head')
 ell('Eyes','White',(sg*.249,.671,2.33),(.009,.006,.021),'Head')
ell('FaceDetails','Ink',(0,.661,2.11),(.028,.012,.009),'Head')
# Surface-following broad locks with pointed ends, less spherical than noodle hair.
for idx,(x,z,tipx,tipz,width) in enumerate([(-.53,2.84,-.53,2.28,.20),(-.30,3.04,-.37,2.43,.22),(-.02,3.10,-.14,2.49,.24),(.25,3.04,.09,2.47,.245),(.48,2.89,.52,2.29,.21)]):
 points=[];rads=[]
 for i in range(9):
  t=i/8;points.append((x*(1-t)+tipx*t,.34+.24*math.sin(t*math.pi*.65),z*(1-t)+tipz*t))
  rads.append((max(.009,width*math.sin(math.pi*(.18+.82*t))**.6),.105*(1-.8*t)))
 tube('Hair','HairLight' if idx==2 else 'Hair',points,rads,'Head')
# Rounded side/back locks, one small off-centre pale barrette.
for sg in [-1,1]:
 ell('Hair','Hair',(sg*.64,-.025,2.30),(.16,.38,.37),'Head',sg*-.18)
 ell('Hair','HairLight',(sg*.67,.25,2.43),(.09,.08,.27),'Head',sg*-.15)
ell('Hair','White',(-.53,.623,2.66),(.135,.028,.035),'Head',-.30)
ell('Wear_Backpack','Pants',(0,-.28,1.43),(.25,.12,.27),'Chest')
ell('Wear_Backpack','Sole',(0,-.393,1.38),(.18,.025,.11),'Chest')
# Union the coat's main volume before skinning: shoulder and sleeve share a surface.
coat=[o for o in groups['Wear_LooseJacket'] if o.data.materials[0]==mats['Coat']]
bpy.ops.object.select_all(action='DESELECT')
for o in coat:o.select_set(True)
bpy.context.view_layer.objects.active=coat[0];bpy.ops.object.join();co=coat[0]
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
rem=co.modifiers.new('Continuous cloth volume','REMESH');rem.mode='VOXEL';rem.voxel_size=.018
bpy.ops.object.modifier_apply(modifier=rem.name)
sm=co.modifiers.new('Rounded seams','SMOOTH');sm.factor=1;sm.iterations=3;bpy.ops.object.modifier_apply(modifier=sm.name)
co.vertex_groups.clear()
for v in co.data.vertices:
 p=v.co;side='R' if p.x>0 else 'L';boundary=.42-.15*max(0,min(1,(p.z-1.42)/.22));armw=max(0,min(1,(abs(p.x)-boundary)/.16));w={n:a*(1-armw) for n,a in bodyweight(p).items()}
 for n,a in blendweight('UpperArm.'+side,'Forearm.'+side,(1.46-p.z)/.22).items():w[n]=a*armw
 for n,a in w.items():
  if a>0:(co.vertex_groups.get(n) or co.vertex_groups.new(name=n)).add([v.index],a,'REPLACE')
groups['Wear_LooseJacket']=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Wear_LooseJacket')]
# Join by renderer and install skinning, no helper bones or hidden overlays.
for group,objs in groups.items():
 bpy.ops.object.select_all(action='DESELECT')
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0];bpy.ops.object.join();o=bpy.context.object;o.name=group
 for p in o.data.polygons:p.use_smooth=True
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 o.parent=r;mod=o.modifiers.new('Skin','ARMATURE');mod.object=r;mod.use_deform_preserve_volume=True
 # Consistent outward winding on generated tubes.
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
sys.path.insert(0,str(ROOT/'Tools'))
from character_anim_io import read,put,clone,blend,tween,bake
rest={b.name:(Vector((0,0,0)),Quaternion((1,0,0,0)),Vector((1,1,1))) for b in r.pose.bones}
r.animation_data_create();r.animation_data.action=None
def aim(n,d):
 b=r.pose.bones[n];q=(b.tail-b.head).normalized().rotation_difference(Vector(d).normalized());m=q.to_matrix().to_4x4()@b.matrix;m.translation=b.head;b.matrix=m;bpy.context.view_layer.update()
def ik(side,target):
 t=r.pose.bones['Thigh.'+side];k=r.pose.bones['Shin.'+side];h=t.head.copy();v=Vector(target)-h
 a=t.bone.length;b=k.bone.length;dist=min(v.length,a+b-.004);direction=v.normalized()
 along=(a*a-b*b+dist*dist)/(2*dist);bend=Vector((0,1,0));bend=(bend-direction*bend.dot(direction)).normalized()
 knee=h+direction*along+bend*math.sqrt(max(0,a*a-along*along))
 aim(t.name,knee-h);aim(k.name,Vector(target)-k.head)
 aim('Foot.'+side,(0,.19,-.08))
def pose(kind='Idle',phase=0):
 put(rest);bpy.context.view_layer.update();ph=phase*math.tau
 run=kind=='Run';gait=kind in ('Walk','Run')
 bob=(.018*math.sin(ph) if not gait else (.018 if not run else .025)*math.cos(2*ph))
 r.pose.bones['Hips'].location=Vector((0,bob-(.11 if run else .065 if gait else .025),0))
 bpy.context.view_layer.update()
 aim('Chest',(0,.05 if run else .015,1));aim('Head',(math.sin(ph)*.008,0,1))
 for side,sg,off in [('L',-1,0),('R',1,.5)]:
  u=(phase+off)%1;wave=math.cos(u*math.tau)
  if gait:
   stance=.58 if not run else .46;stride=.19 if not run else .29
   if u<stance:y=stride*(1-2*u/stance);z=.20
   else:
    f=(u-stance)/(1-stance);smooth=f*f*(3-2*f);tangent=-2*stride*(1-stance)/stance
    y=-stride+2*stride*smooth+tangent*(2*f**3-3*f*f+f);z=.20+(.12 if not run else .20)*math.sin(math.pi*f)**2
   ik(side,(sg*.21,y,z))
  else:ik(side,(sg*.21,0,.20))
  angle=(.32 if not run else .56)*(-wave) if gait else .015*math.sin(ph)
  upper=Vector((sg*.25,math.sin(angle),-math.cos(angle)))
  aim('UpperArm.'+side,upper)
  # Forearm lags the upper arm; bend varies without crossing behind the spine.
  bend=(.16 if not run else .48)+(.07 if not run else .14)*math.sin(u*math.tau-.7) if gait else .12
  fore=Quaternion(Vector((1,0,0)),bend)@upper
  aim('Forearm.'+side,fore);aim('Hand.'+side,fore)
 return read()
data={}
for name,count in [('Idle',61),('Walk',33),('Run',25)]:data['VOY_'+name]=[pose(name,i/(count-1)) for i in range(count)]
def gesture(name,t):
 put(pose('Idle',t));bpy.context.view_layer.update()
 for side,sg in [('L',-1),('R',1)]:
  if name=='WaveHello' and side=='R':
   aim('UpperArm.'+side,(sg*.95,.18,.05));aim('Forearm.'+side,(sg*(.55+.30*math.sin(t*math.tau*2)),.25,1));aim('Hand.'+side,(sg*.4,.20,1))
  elif name=='CarryBoth':
   aim('UpperArm.'+side,(sg*.28,.24,-.8));aim('Forearm.'+side,(sg*.08,1,.16));aim('Hand.'+side,(0,1,.12))
  elif name in ('OfferBothHands','OfferOneHand') and (name=='OfferBothHands' or side=='R'):
   aim('UpperArm.'+side,(sg*.45,.20,-.6));aim('Forearm.'+side,(sg*.4,.8,.25));aim('Hand.'+side,(sg*.3,.8,.2))
  elif name=='HandOnChest' and side=='R':
   aim('UpperArm.'+side,(sg*.4,.30,-.8));aim('Forearm.'+side,(-.35,.60,.8));aim('Hand.'+side,(-.4,.4,.5))
 return read()
gestures=['CarryBoth','HandOnChest','OfferBothHands','OfferOneHand','WaveHello']
for g in gestures:data['NPC_'+g+'_Hold']=[gesture(g,i/44) for i in range(45)]
def jump(stage,lead='',t=0):
 put(pose());bpy.context.view_layer.update()
 for side,sg in [('L',-1),('R',1)]:
  lift=(.12 if stage=='Rise' else .07 if stage=='Air' else .02)
  if lead:lift*=1.4 if side==lead else .6
  ik(side,(sg*.21,.07 if side==lead else -.04,.20+lift))
  aim('UpperArm.'+side,(sg*.5,-.15 if stage=='Rise' else .12,-.7));aim('Forearm.'+side,(sg*.3,.30,-.5))
 return read()
for lead in ['', 'L','R']:
 suffix='_Lead'+lead if lead else ''
 for stage,key,count in [('Rise','JumpRise',6),('Air','JumpAirLoop',13),('Fall','JumpFallLoop',13)]:
  data['VOY_'+key+suffix]=[jump(stage,lead,i/(count-1)) for i in range(count)]
 for g in ['Idle','Walk','Run']:
  data['VOY_'+g+'ToJump'+suffix]=tween(data['VOY_'+g][0],data['VOY_JumpRise'+suffix][0],5)
  data['VOY_JumpLandTo'+g+suffix]=tween(data['VOY_JumpFallLoop'+suffix][-1],data['VOY_'+g][0],int(contract['VOY_JumpLandTo'+g+suffix][1]))
data['VOY_DismountStart']=tween(data['VOY_Idle'][0],jump('Rise'),7)
data['VOY_DismountAir']=tween(jump('Rise'),jump('Fall'),17)
data['VOY_DismountLand']=tween(jump('Fall'),data['VOY_Idle'][0],10)
for name,span in contract.items():
 if 'Preview' in name or name in data:continue
 count=int(span[1]);start=end=None
 if name.startswith('PHASE_'):
  _,g,f,_,dest=name.split('_');start=data['VOY_'+g][int(f)]
  end=data['VOY_JumpRise'][0] if dest=='Jump' else data['VOY_'+dest][round(int(f)/(32 if g=='Walk' else 24)*(32 if dest=='Walk' else 24))] if dest in ('Walk','Run') else data['VOY_Idle'][0] if dest=='Idle' else data['NPC_'+dest+'_Hold'][0]
 elif name.startswith('JUMP_'):
  _,g,f,lead=name.split('_');start=data['VOY_'+g][int(f)];end=data['VOY_JumpRise_'+lead][0]
 elif name.startswith('NPC_'):
  parts=name.split('_');g=parts[1]
  if parts[2]=='Enter':start=data['VOY_Idle'][0];end=data['NPC_'+g+'_Hold'][0]
  elif parts[2]=='Exit':start=data['NPC_'+g+'_Hold'][-1];end=data['VOY_Idle'][0]
  else:start=data['NPC_'+g+'_Hold'][-1];end=data['NPC_'+parts[3]+'_Hold'][0]
 elif name.startswith('VOY_') and 'To' in name:
  a,b=name[4:].split('To');start=data['VOY_'+a][-1];end=data['VOY_'+b][0]
 if start is None:raise RuntimeError('Unimplemented '+name)
 data[name]=tween(start,end,count)
assert len(data)==633,len(data)
for name,poses in data.items():bake(name,poses)
preview=[];s.timeline_markers.clear()
for n in ['VOY_Idle','VOY_Walk','VOY_Run','VOY_IdleToJump','VOY_JumpRise','VOY_JumpAirLoop','VOY_JumpFallLoop','VOY_JumpLandToIdle']+[f'NPC_{g}_Hold' for g in gestures]:
 s.timeline_markers.new(n,frame=len(preview)+1);preview.extend(data[n])
bake('ALL_Preview_Nightwalk',preview)
r['design_revision']='Nightwalk 01: original monochrome illustration chibi';r['forward']='+Y'
s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=False;s.display.shading.show_cavity=False;s.display.shading.show_object_outline=True;s.display.shading.object_outline_color=(.015,.015,.02)
s.world.color=(.19,.205,.22);s.display.shading.background_type='WORLD'
s.display.shading.show_specular_highlight=False
bpy.ops.object.camera_add(location=(4,8,4.1));cam=bpy.context.object;cam.name='Camera';cam.data.type='ORTHO';cam.data.ortho_scale=3.9;cam.rotation_euler=(Vector((0,0,1.65))-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
s.render.resolution_x=800;s.render.resolution_y=900;s.render.resolution_percentage=100
r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1);s.frame_start=1;s.frame_end=61
bpy.ops.object.select_all(action='DESELECT');r.select_set(True);bpy.context.view_layer.objects.active=r
out='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Nightwalk.blend';bpy.ops.wm.save_as_mainfile(filepath=out)
for name,frame in [('VOY_Idle',1),('VOY_Walk',9),('VOY_Run',7),('NPC_WaveHello_Hold',8),('NPC_HandOnChest_Hold',8)]:
 r.animation_data.action=bpy.data.actions[name];s.frame_set(frame);s.render.filepath=str(ROOT/'Logs'/('Nightwalk_'+name+'.png'));bpy.ops.render.render(write_still=True)
print('NIGHTWALK BUILT',len(data),'clips',len(arm.bones),'bones')
