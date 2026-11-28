"""Smooth knee takeoff/recovery and keep rear arm swing outside the torso."""
import sys, math, json
sys.path.insert(0, 'C:/Users/Ragon/Voyage/Tools')
from character_anim_io import *
if r.get('stride_recovery_revision'):
    raise RuntimeError('Already revised; use the BeforeStrideRecovery backup')
data = {a.name: [sample(a, f) for f in range(1, int(a.frame_range[1])+1)]
        for a in list(bpy.data.actions) if 'Preview' not in a.name}
def aim(name, direction):
    b = r.pose.bones[name]; m = b.matrix.copy(); pos = m.translation.copy()
    m = (b.tail-b.head).normalized().rotation_difference(direction.normalized()).to_matrix().to_4x4() @ m
    m.translation = pos; b.matrix = m; bpy.context.view_layer.update()
metrics = {}
for name in ('VOY_Walk', 'VOY_Run'):
    poses = data[name]; count = len(poses)-1
    shin_limits = {}
    for side in ('L', 'R'):
        qs = [p['Shin.'+side][1] for p in poses]
        peak = max(qs, key=lambda q: q.angle)
        shin_limits[side] = (peak.axis.copy(), min(q.angle for q in qs), peak.angle)
    rear = []; lateral = []
    for i, p in enumerate(poses[:-1]):
        for side, sign, offset in [('L', -1, 0), ('R', 1, math.pi)]:
            phase = i/count*math.tau + offset
            axis_v, low, high = shin_limits[side]
            loc, q, scale = p['Shin.'+side]
            # Zero angular velocity at both stance/swing boundaries, including
            # the cyclic seam; retain the original peak flexion and bone lengths.
            p['Shin.'+side] = (loc, Quaternion(axis_v, low+(high-low)*max(0,math.sin(phase))**2), scale)
        r.animation_data.action = None; put(p); bpy.context.view_layer.update()
        for side, sign, offset in [('L', -1, 0), ('R', 1, math.pi)]:
            phase = i/count*math.tau+offset
            angle = math.radians((-2 if name=='VOY_Run' else -4) + (36 if name=='VOY_Run' else 32)*math.cos(phase))
            upper = Vector((sign*.29, math.sin(angle), -math.cos(angle))).normalized()
            fore_angle = angle + math.radians(43+12*math.sin(phase-.4))
            fore = Vector((sign*.16, math.sin(fore_angle), -math.cos(fore_angle))).normalized()
            aim('UpperArm.'+side, upper); aim('Forearm.'+side, fore)
            rear.append(math.degrees(angle)); lateral.append(sign*(r.pose.bones['Hand.'+side].head.x-r.pose.bones['UpperArm.'+side].head.x))
        posed=read()
        for side in ('L','R'):
            for prefix in ('UpperArm.','Forearm.'):
                p[prefix+side]=posed[prefix+side]
    poses[-1]=clone(poses[0]); bake(name,poses)
    metrics[name]={'upper_arm_sagittal_min_deg':min(rear),'upper_arm_sagittal_max_deg':max(rear),'minimum_hand_outside_shoulder':min(lateral)}
for name, old in list(data.items()):
    if name.startswith('PHASE_') or name.startswith('JUMP_'):
        parts=name.split('_'); gait=parts[1]; index=int(parts[2]); end=old[-1]
        if name.startswith('PHASE_') and parts[-1] in ('Walk','Run'):
            dest=parts[-1]; end=data['VOY_'+dest][round(index/(len(data['VOY_'+gait])-1)*(len(data['VOY_'+dest])-1))]
        data[name]=tween(data['VOY_'+gait][index],end,len(old)); bake(name,data[name])
    elif name.startswith(('VOY_WalkTo','VOY_RunTo')):
        gait='Walk' if name.startswith('VOY_Walk') else 'Run'
        data[name]=tween(data['VOY_'+gait][0],old[-1],len(old)); bake(name,data[name])
    elif name.startswith(('VOY_JumpLandToWalk','VOY_JumpLandToRun')):
        gait='Walk' if 'ToWalk' in name else 'Run'
        # Change only the tail of the landing, preserving the first-foot timing.
        end=data['VOY_'+gait][0]
        ps=[blend(p,end,max(0,(i-3)/max(1,len(old)-4))**2) for i,p in enumerate(old)]
        data[name]=ps; bake(name,ps)
preview=[]
for name in ('VOY_Idle','VOY_Walk','VOY_Run','VOY_IdleToJump_LeadL','VOY_JumpRise_LeadL','VOY_JumpFallLoop_LeadL','VOY_JumpLandToIdle_LeadL'):
    preview.extend(data[name])
bake('ALL_Preview_Movement_And_Gestures',preview)
r['stride_recovery_revision']=True
r.animation_data.action=bpy.data.actions['VOY_Run'];s.frame_start=1;s.frame_end=25;s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
json.dump(metrics,open('C:/Users/Ragon/Voyage/Logs/StrideRecovery.json','w'),indent=2)
