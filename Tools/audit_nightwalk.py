import bpy,json,math
from pathlib import Path
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
actions={a.name:a for a in bpy.data.actions if 'Preview' not in a.name}
report={'clips':len(actions),'bones':len(r.data.bones),'errors':[],'gaits':{}}
for o in bpy.data.objects:
 if o.type!='MESH':continue
 for v in o.data.vertices:
  total=sum(g.weight for g in v.groups)
  if abs(total-1)>.001:report['errors'].append(f'{o.name} vertex {v.index}: weight {total}')
for n in ['VOY_Idle','VOY_Walk','VOY_Run']:
 r.animation_data.action=actions[n];s.frame_set(1);first={b.name:b.matrix.copy() for b in r.pose.bones};prev=None;maximum=0
 for f in range(1,int(actions[n].frame_range[1])+1):
  s.frame_set(f)
  current={b.name:b.matrix.to_quaternion() for b in r.pose.bones}
  if prev:maximum=max(maximum,max(math.degrees(prev[k].rotation_difference(current[k]).angle) for k in current))
  prev=current
 loop=max((b.matrix.translation-first[b.name].translation).length for b in r.pose.bones)
 report['gaits'][n]={'max_frame_rotation_degrees':maximum,'loop_position_error':loop}
 if loop>.001:report['errors'].append(n+' loop mismatch')
Path('C:/Users/Ragon/Voyage/Logs/NightwalkBlenderAudit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
