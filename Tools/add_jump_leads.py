import sys, math, json
sys.path.insert(0,'C:/Users/Ragon/Voyage/Tools')
from character_anim_io import *
if r.get('jump_leads_revision'):raise RuntimeError('Jump leads already authored')
data={a.name:[sample(a,f) for f in range(1,int(a.frame_range[1])+1)] for a in list(bpy.data.actions) if 'Preview' not in a.name}
names=['VOY_IdleToJump','VOY_WalkToJump','VOY_RunToJump','VOY_JumpRise','VOY_JumpAirLoop','VOY_JumpFallLoop','VOY_JumpLandToIdle','VOY_JumpLandToWalk','VOY_JumpLandToRun']
for lead in ['L','R']:
    other='R' if lead=='L' else 'L'
    def split(p,kind,amount=1):
        p=clone(p)
        # Forward thigh flexion + backward knee flexion; the opposite leg
        # trails at takeoff and stays tucked for the first landing beat.
        values={'launch':(26,-38,-10,12), 'air':(20,-22,-14,8), 'fall':(10,8,-8,-28), 'land':(2,5,22,-40)}[kind]
        for side,t,k in [(lead,values[0],values[1]),(other,values[2],values[3])]:
            axis(p,'Thigh.'+side,(1,0,0),t*amount)
            axis(p,'Shin.'+side,(1,0,0),k*amount)
        return p
    launch=split(data['VOY_JumpRise'][0],'launch')
    air=split(data['VOY_JumpAirLoop'][0],'air')
    fall=split(data['VOY_JumpFallLoop'][0],'fall')
    for name in names:
        old=data[name]
        if name.endswith('ToJump'): poses=tween(old[0],launch,len(old))
        elif name=='VOY_JumpRise': poses=tween(launch,air,len(old))
        elif name=='VOY_JumpAirLoop': poses=[clone(air) for _ in old]
        elif name=='VOY_JumpFallLoop': poses=[clone(fall) for _ in old]
        else:
            # First foot accepts weight, second joins over the next 0.13 s.
            poses=[split(p,'land',max(0,1-i/4)) for i,p in enumerate(old)]
            if name.endswith('Walk') or name.endswith('Run'):
                dest=data['VOY_'+('Run' if name.endswith('Run') else 'Walk')][0]
                poses[-1]=clone(dest)
        variant=name+'_Lead'+lead;data[variant]=poses;bake(variant,poses)
    for gait in ['Walk','Run']:
        for i,start in enumerate(data['VOY_'+gait][:-1]):
            name=f'JUMP_{gait}_{i:02d}_Lead{lead}'
            data[name]=tween(start,launch,4);bake(name,data[name])
# Refresh legacy endpoints used by fallback/preview paths.
for gait in ['Walk','Run']:
    name='VOY_'+gait+'ToJump';data[name]=tween(data['VOY_'+gait][0],data[name][-1],len(data[name]));bake(name,data[name])
    name='VOY_JumpLandTo'+gait;data[name]=tween(data[name][0],data['VOY_'+gait][0],len(data[name]));bake(name,data[name])
preview=[]
for name in ['VOY_Idle','VOY_Walk','VOY_Run','VOY_IdleToJump_LeadL','VOY_JumpRise_LeadL','VOY_JumpFallLoop_LeadL','VOY_JumpLandToIdle_LeadL','VOY_IdleToJump_LeadR','VOY_JumpRise_LeadR','VOY_JumpFallLoop_LeadR','VOY_JumpLandToIdle_LeadR']:
    preview.extend(data[name])
bake('ALL_Preview_Movement_And_Gestures',preview)
r['jump_leads_revision']=True
r.animation_data.action=bpy.data.actions['VOY_JumpRise_LeadL'];s.frame_start=1;s.frame_end=6;s.frame_set(3)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
with open('C:/Users/Ragon/Voyage/Logs/JumpLeadAuthoring.json','w') as f:json.dump({'base_and_variant_clips':len(data),'new_variants':130,'lead_semantics':'lift first and land first; push-off uses opposite foot'},f,indent=2)
print('JUMP LEADS SAVED',len(data))
