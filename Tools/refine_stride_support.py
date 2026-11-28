"""Reduce overextension and refit the pelvis to the revised stance arc."""
import sys, math, json
sys.path.insert(0,'C:/Users/Ragon/Voyage/Tools')
from character_anim_io import *
if r.get('stride_support_revision'): raise RuntimeError('Already revised')
data={a.name:[sample(a,f) for f in range(1,int(a.frame_range[1])+1)] for a in list(bpy.data.actions) if 'Preview' not in a.name}
metrics={}
for name in ('VOY_Walk','VOY_Run'):
    poses=data[name]; count=len(poses)-1; heights=[]
    for p in poses[:-1]:
        for side in ('L','R'):
            loc,q,scale=p['Thigh.'+side]
            p['Thigh.'+side]=(loc,Quaternion().slerp(q,.78),scale)
        r.animation_data.action=None;put(p);bpy.context.view_layer.update()
        heights.append(r.pose.bones['Hips'].head.z+.12-min(r.pose.bones['Foot.L'].head.z,r.pose.bones['Foot.R'].head.z))
    smooth=[sum(heights[(i+j)%count]*w for j,w in zip(range(-2,3),(1,4,6,4,1)))/16 for i in range(count)]
    feet=[]
    for i,p in enumerate(poses[:-1]):
        put(p);bpy.context.view_layer.update()
        b=r.pose.bones['Hips']; m=b.matrix.copy();m.translation.z=smooth[i];b.matrix=m;bpy.context.view_layer.update()
        p['Hips']=read()['Hips'];feet.extend([r.pose.bones['Foot.L'].head.z,r.pose.bones['Foot.R'].head.z])
    poses[-1]=clone(poses[0]);bake(name,poses)
    metrics[name]={'hip_height_range_blender':[min(smooth),max(smooth)],'minimum_foot_height_blender':min(feet)}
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
r['stride_support_revision']=True
r.animation_data.action=bpy.data.actions['VOY_Run'];s.frame_start=1;s.frame_end=25;s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
json.dump(metrics,open('C:/Users/Ragon/Voyage/Logs/StrideSupport.json','w'),indent=2)
