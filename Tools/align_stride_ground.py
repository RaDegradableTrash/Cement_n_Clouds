import sys, json
sys.path.insert(0,'C:/Users/Ragon/Voyage/Tools')
from character_anim_io import *
if r.get('stride_ground_revision'): raise RuntimeError('Already aligned')
data={a.name:[sample(a,f) for f in range(1,int(a.frame_range[1])+1)] for a in list(bpy.data.actions) if 'Preview' not in a.name}
metrics={}
for name in ('VOY_Walk','VOY_Run'):
    poses=data[name]
    for p in poses:
        r.animation_data.action=None;put(p);bpy.context.view_layer.update()
        b=r.pose.bones['Hips'];m=b.matrix.copy();m.translation.z-=.12;b.matrix=m;bpy.context.view_layer.update()
        p['Hips']=read()['Hips']
    bake(name,poses)
    metrics[name]={'stance_height_offset_blender':-.12}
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
r['stride_ground_revision']=True
r.animation_data.action=bpy.data.actions['VOY_Run'];s.frame_start=1;s.frame_end=25;s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
json.dump(metrics,open('C:/Users/Ragon/Voyage/Logs/StrideGroundAlignment.json','w'),indent=2)
