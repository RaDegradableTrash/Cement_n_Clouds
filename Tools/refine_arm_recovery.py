"""Let the forearm travel rearward by extending the elbow during rear swing.
Only arm rotations and their transition offsets change; legs remain untouched.
"""
import sys, math, json
sys.path.insert(0, 'C:/Users/Ragon/Voyage/Tools')
from character_anim_io import *
if r.get('arm_recovery_timing_revision'):
    raise RuntimeError('Already applied')
data = {a.name: [sample(a, f) for f in range(1, int(a.frame_range[1])+1)]
        for a in list(bpy.data.actions) if 'Preview' not in a.name}
old_data = {n: [clone(p) for p in poses] for n, poses in data.items()}
arms = ['Forearm.L', 'Forearm.R']
metrics = {}
for name in ('VOY_Walk', 'VOY_Run'):
    values = []; forward = []
    poses = data[name]; count = len(poses)-1
    for i, p in enumerate(poses[:-1]):
        r.animation_data.action=None; put(p); bpy.context.view_layer.update()
        for side, sign, offset in [('L', -1, 0), ('R', 1, math.pi)]:
            phase = i/count*math.tau+offset
            upper_b = r.pose.bones['UpperArm.'+side]
            upper = (upper_b.tail-upper_b.head).normalized()
            bend = 44 + 13*math.cos(phase-.12)
            # Stable forward hinge: rear swing extends, front swing flexes.
            hinge = upper.cross(Vector((0,1,0))).normalized()
            target = Quaternion(hinge, math.radians(bend)) @ upper
            b = r.pose.bones['Forearm.'+side]; m=b.matrix.copy(); pos=m.translation.copy()
            m=(b.tail-b.head).normalized().rotation_difference(target).to_matrix().to_4x4() @ m
            m.translation=pos; b.matrix=m; bpy.context.view_layer.update()
            p[b.name]=read()[b.name]
            values.append(math.degrees(upper.angle(target))); forward.append(target.y)
    poses[-1]=clone(poses[0]); bake(name,poses)
    metrics[name]={'elbow_flexion':[min(values),max(values)],'forearm_forward_component':[min(forward),max(forward)]}
    assert min(forward)<-.04, 'Forearm still points forward throughout cycle'

def correct(name, start=None, end=None):
    poses=data[name]; old=old_data[name]; total=len(poses)-1
    for i,p in enumerate(poses):
        t=i/total; t=t*t*(3-2*t)
        for b in arms:
            q=old[i][b][1]
            a=start[b][1] @ old[0][b][1].inverted() if start else Quaternion()
            z=end[b][1] @ old[-1][b][1].inverted() if end else Quaternion()
            loc,_,scale=p[b]; p[b]=(loc,a.slerp(z,t) @ q,scale)
    bake(name,poses)
for name in list(data):
    if name.startswith(('PHASE_','JUMP_')):
        parts=name.split('_'); gait=parts[1]; index=int(parts[2]); dest=parts[-1]
        end=None
        if name.startswith('PHASE_') and dest in ('Walk','Run'):
            end=data['VOY_'+dest][round(index/(len(data['VOY_'+gait])-1)*(len(data['VOY_'+dest])-1))]
        correct(name,data['VOY_'+gait][index],end)
    elif name.startswith(('VOY_WalkTo','VOY_RunTo')):
        gait='Walk' if name.startswith('VOY_Walk') else 'Run'
        dest=name.split('To',1)[1]
        correct(name,data['VOY_'+gait][0],data['VOY_'+dest][0] if dest in ('Walk','Run') else None)
    elif name.startswith(('VOY_JumpLandToWalk','VOY_JumpLandToRun')) or name=='VOY_IdleToWalk':
        gait='Walk' if 'ToWalk' in name else 'Run';correct(name,end=data['VOY_'+gait][0])
r['arm_recovery_timing_revision']=True
r.animation_data.action=bpy.data.actions['VOY_Run'];s.frame_start=1;s.frame_end=25;s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
json.dump(metrics,open('C:/Users/Ragon/Voyage/Logs/ArmRecoveryTiming.json','w'),indent=2)
exec(compile(open('C:/Users/Ragon/Voyage/Tools/export_character_full.py').read(),'export_character_full.py','exec'))
