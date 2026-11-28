import bpy,json
from pathlib import Path
root=Path('C:/Users/Ragon/Documents/Blender')
rows=[]
for name in ['VoyageLullaby_BeforeFullRevision20261010.blend','VoyageLullaby_BeforeStrideRecovery.blend','VoyageLullaby_BeforeArmTiming.blend','VoyageLullaby_BeforeLooseJacket.blend']:
    bpy.ops.wm.open_mainfile(filepath=str(root/name))
    rig=bpy.data.objects['Voyage_Rig']
    rows.append({'file':name,'meshes':[o.name for o in bpy.data.objects if o.type=='MESH'],'bones':len(rig.data.bones),'actions':len(bpy.data.actions),'rig_properties':dict(rig.items())})
Path('Logs/PreClothingDiscovery.json').write_text(json.dumps(rows,indent=2,default=str))
print(json.dumps(rows,indent=2,default=str),flush=True)
