import bpy,json
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
names=[a.name for a in bpy.data.actions if a.name.startswith('NPC_') and a.name.endswith('_Hold')]+['VOY_Walk','VOY_Run','VOY_Idle','VOY_JumpRise_LeadL','VOY_JumpRise_LeadR','VOY_JumpStart','VOY_JumpLand']
print('ACTIONS',names)
results=[]
for name in names:
 a=bpy.data.actions.get(name)
 if not a:continue
 r.animation_data.action=a
 result={'name':name,'frames':0,'max_self_pairs':0,'worst_frame':0}
 for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1):
  s.frame_set(f);deps=bpy.context.evaluated_depsgraph_get();obj=bpy.data.objects['Wear_LooseJacket'].evaluated_get(deps);m=obj.to_mesh();m.calc_loop_triangles()
  vs=[v.co.copy() for v in m.vertices];tris=[tuple(t.vertices) for t in m.loop_triangles]
  tree=BVHTree.FromPolygons(vs,tris,all_triangles=True,epsilon=0)
  pairs=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(tris[i]).intersection(tris[j])]
  if len(pairs)>result['max_self_pairs']:result.update(max_self_pairs=len(pairs),worst_frame=f)
  result['frames']+=1;obj.to_mesh_clear()
 results.append(result);print(result,flush=True)
json.dump(results,open('Logs/PlushGeometryAudit.json','w'),indent=2)
