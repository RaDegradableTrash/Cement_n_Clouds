import bpy,json
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
report={}
for lead in ['L','R']:
    for name,frame in [('VOY_JumpRise',1),('VOY_JumpRise',6),('VOY_JumpFallLoop',1),('VOY_JumpLandToIdle',1),('VOY_JumpLandToIdle',5)]:
        r.animation_data.action=bpy.data.actions[name+'_Lead'+lead];s.frame_set(frame);bpy.context.view_layer.update()
        report[f'{name}_Lead{lead}:{frame}']={side:list(r.matrix_world @ r.pose.bones['Foot.'+side].head) for side in ['L','R']}
with open('C:/Users/Ragon/Voyage/Logs/JumpLeadPositions.json','w') as f:json.dump(report,f,indent=2)
