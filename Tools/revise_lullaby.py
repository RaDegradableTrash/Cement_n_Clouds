"""Blender 5.2: preserve mesh/weights, polish actions and bake frame-specific transitions."""
import bpy, math, os, json, shutil
from mathutils import Vector, Quaternion
BASE='C:/Users/Ragon/Documents/Blender/'
OUT='C:/Users/Ragon/Voyage/Assets/VoyageLullaby/VoyageLullaby.fbx'
source=BASE+'VoyageLullaby_Rigged.blend'
backup=BASE+'VoyageLullaby_BeforeExpressive20261009.blend'
if not os.path.exists(backup): shutil.copy2(source,backup)
if not os.path.exists(OUT+'.before-expressive'): shutil.copy2(OUT,OUT+'.before-expressive')
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
if any(a.name.startswith('PHASE_') for a in bpy.data.actions):
    raise RuntimeError('This revision is already applied. Run against VoyageLullaby_BeforeExpressive20261009.blend to regenerate.')
scene=bpy.context.scene
rig.animation_data_create()
for t in rig.animation_data.nla_tracks: t.mute=True
bones=list(rig.pose.bones)
def read():
    return {b.name:(b.location.copy(),b.rotation_quaternion.copy() if b.rotation_mode=='QUATERNION' else b.rotation_euler.to_quaternion(),b.scale.copy()) for b in bones}
def put(p):
    for b in bones:
        b.rotation_mode='QUATERNION';b.location,b.rotation_quaternion,b.scale=p[b.name]
def sample(a,f):
    rig.animation_data.action=a;scene.frame_set(int(f),subframe=f-int(f));return read()
def clone(p):return {n:tuple(v.copy() for v in vals) for n,vals in p.items()}
def axis(p,n,world_axis,angle):
    l,q,s=p[n]; local=rig.data.bones[n].matrix_local.to_quaternion().inverted()@Vector(world_axis)
    p[n]=(l,Quaternion(local,angle)@q,s)
def move(p,n,v):
    l,q,s=p[n];p[n]=(l+rig.data.bones[n].matrix_local.to_quaternion().inverted()@Vector(v),q,s)
def blend(a,b,t):return {n:(a[n][0].lerp(b[n][0],t),a[n][1].slerp(b[n][1],t),a[n][2].lerp(b[n][2],t)) for n in a}
def bake(name,poses):
    old=bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data.action=action
    for i,p in enumerate(poses,1):
        put(p)
        for b in bones:
            for prop in ('location','rotation_quaternion','scale'):b.keyframe_insert(prop,frame=i,group=b.name)
    for l in action.layers:
        for st in l.strips:
            for bag in st.channelbags:
                for f in bag.fcurves:
                    for k in f.keyframe_points:k.interpolation='LINEAR'
    return action
original={a.name:[sample(a,f) for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1)] for a in list(bpy.data.actions) if 'Preview' not in a.name}
data={}
for name,poses in original.items():
    count=len(poses)-1;out=[]
    for i,p0 in enumerate(poses):
        p=clone(p0);phase=i/max(1,count)*math.tau
        if name in ('VOY_Walk','VOY_Run'):
            # Amplify excursion around the cycle mean, not the rest/T pose.
            for n in p:
                factor=1.65 if 'UpperArm' in n else 1.6 if 'Forearm' in n else 1.45 if 'Thigh' in n else 1.30 if 'Shin' in n else 1.0
                if factor==1:continue
                mean=poses[0][n][1].copy()
                for j,pp in enumerate(poses[1:],2):mean=mean.slerp(pp[n][1],1/j)
                l,q,s=p[n];delta=mean.inverted()@q;ax,ang=delta.to_axis_angle()
                if ang>math.pi:ang-=math.tau
                p[n]=(l,mean@Quaternion(ax,ang*factor),s)
            # Keep the lowest foot at its authored support height.
            put(p0);bpy.context.view_layer.update();base=min(rig.pose.bones[n].head.z for n in ('Foot.L','Foot.R'))
            put(p);bpy.context.view_layer.update();now=min(rig.pose.bones[n].head.z for n in ('Foot.L','Foot.R'))
            move(p,'Hips',(0,0,base-now))
        # Visible chest expansion with shoulder and head follow-through.
        breath=math.sin(phase)
        l,q,s=p['Chest'];p['Chest']=(l,q,Vector((s.x*(1+.035*breath),s.y*(1+.015*breath),s.z*(1+.035*breath))))
        axis(p,'Chest',(1,0,0),.022*breath)
        axis(p,'Neck',(1,0,0),-.011*math.sin(phase-.3))
        for side in ('L','R'):axis(p,'Shoulder.'+side,(0,1,0),(.017 if side=='L' else -.017)*breath)
        out.append(p)
    data[name]=out;bake(name,out)
idle=data['VOY_Idle'][0]
def jump_pose(thigh,shin,arm,hip=0,lean=0):
    p=clone(idle)
    for side in ('L','R'):
        axis(p,'Thigh.'+side,(1,0,0),math.radians(thigh))
        axis(p,'Shin.'+side,(1,0,0),math.radians(shin))
        axis(p,'UpperArm.'+side,(1,0,0),math.radians(arm))
    axis(p,'Chest',(1,0,0),math.radians(lean));move(p,'Hips',(0,0,hip));return p
launch=jump_pose(8,-14,-22,0,3)
air=jump_pose(22,-40,-12,.02,2)
fall=jump_pose(8,-16,8,0,-2)
land=jump_pose(25,-47,15,-.16,7)
def tween(a,b,frames):return [blend(a,b,(i/(frames-1))**2*(3-2*i/(frames-1))) for i in range(frames)]
jumps={'VOY_IdleToJump':tween(idle,launch,5),'VOY_WalkToJump':tween(data['VOY_Walk'][0],launch,5),'VOY_RunToJump':tween(data['VOY_Run'][0],launch,5),
 'VOY_JumpRise':tween(launch,air,6),'VOY_JumpAirLoop':[clone(air) for _ in range(13)],'VOY_JumpFallLoop':[clone(fall) for _ in range(13)],
 'VOY_JumpLandToIdle':tween(land,idle,10),'VOY_JumpLandToWalk':tween(land,data['VOY_Walk'][0],8),'VOY_JumpLandToRun':tween(land,data['VOY_Run'][0],8)}
for n,ps in jumps.items():data[n]=ps;bake(n,ps)
# A separate backward dismount gesture: hands reach toward the door, feet tuck,
# torso stays facing the vehicle while the game controller supplies translation.
push=jump_pose(12,-24,48,-.035,-5)
back=jump_pose(28,-48,-28,.01,-3)
for n,ps in {'VOY_DismountStart':tween(idle,push,7),'VOY_DismountAir':tween(push,back,9)+tween(back,fall,9)[1:],'VOY_DismountLand':tween(land,idle,10)}.items():data[n]=ps;bake(n,ps)
gestures=['CarryBoth','HandOnChest','OfferOneHand','OfferBothHands','WaveHello']
manifest=[]
for gait in ('Walk','Run'):
    cycle=data['VOY_'+gait];count=len(cycle)-1
    for frame in range(count):
        targets={'Jump':launch,'Idle':idle,('Run' if gait=='Walk' else 'Walk'):data['VOY_'+('Run' if gait=='Walk' else 'Walk')][round(frame/count*(len(data['VOY_'+('Run' if gait=='Walk' else 'Walk')])-1))]}
        targets.update({n:data['NPC_'+n+'_Hold'][0] for n in gestures})
        for target,dest in targets.items():
            name=f'PHASE_{gait}_{frame:02d}_To_{target}'
            ps=tween(cycle[frame],dest,4 if target=='Jump' else 9)
            bake(name,ps);manifest.append({'name':name,'gait':gait,'frame':frame,'phase':frame/count,'target':target})
# Regenerate a compact overview rather than leaving stale gesture previews.
preview=[]
for n in ['VOY_Idle','VOY_Walk','VOY_Run','VOY_IdleToJump','VOY_JumpRise','VOY_JumpAirLoop','VOY_JumpFallLoop','VOY_JumpLandToIdle','VOY_DismountStart','VOY_DismountAir','VOY_DismountLand']:
    preview.extend(data[n])
bake('ALL_Preview_Movement_And_Gestures',preview)
rig.animation_data.action=bpy.data.actions['VOY_Walk'];scene.frame_start=1;scene.frame_end=33;scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o==rig or o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers):o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=source)
# Preview actions are retained in the blend but excluded from FBX export.
previews=[a for a in bpy.data.actions if 'Preview' in a.name]
for a in previews:bpy.data.actions.remove(a)
rig.animation_data.action=bpy.data.actions['VOY_Idle'];scene.frame_set(1)
bpy.ops.export_scene.fbx(filepath=OUT,use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,
 bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,
 axis_forward='-Z',axis_up='Y',use_armature_deform_only=True)
with open('C:/Users/Ragon/Voyage/Logs/AnimationRevision.json','w') as f:json.dump({'clips':len(data)+len(manifest),'transitions':manifest,'amplitude':{'upperArm':1.65,'forearm':1.6,'thigh':1.45,'shin':1.3}},f,indent=2)
print('REVISION OK',len(data),'base actions,',len(manifest),'phase transitions')
