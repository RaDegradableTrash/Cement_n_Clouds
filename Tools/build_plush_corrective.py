import bpy,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene;o=bpy.data.objects['Wear_LooseJacket'];r.animation_data.action=bpy.data.actions['NPC_HandOnChest_Hold'];s.frame_set(16)
e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();coords=[v.co.copy() for v in m.vertices];original=[p.copy() for p in coords];triangles=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
adj=[set() for _ in coords]
for edge in o.data.edges:
 a,b=edge.vertices;adj[a].add(b);adj[b].add(a)
def collisions():
 tree=BVHTree.FromPolygons(coords,triangles,all_triangles=True)
 return [(i,j) for i,j in tree.overlap(tree) if i<j and not set(triangles[i]).intersection(triangles[j])]
selected=set()
for iteration in range(151):
 pairs=collisions()
 if iteration%10==0:print(iteration,len(pairs),flush=True)
 if not pairs:break
 vertices={k for pair in pairs for t in pair for k in triangles[t]}
 for _ in range(3):vertices|={j for i in list(vertices) for j in adj[i]}
 selected|=vertices
 updated={i:coords[i].lerp(sum((coords[j] for j in adj[i]),Vector())/len(adj[i]),.45) for i in vertices}
 for i,p in updated.items():coords[i]=p
print('FINAL',len(collisions()),'max displacement',max((a-b).length for a,b in zip(coords,original)))
basis=o.shape_key_add(name='Basis');key=o.shape_key_add(name='PlushContactCorrection');deltas={}
for i,v in enumerate(o.data.vertices):
 transform=Matrix(((0,0,0,0),)*4)
 for g in v.groups:
  bone=r.pose.bones.get(o.vertex_groups[g.group].name)
  if bone:transform+= (bone.matrix@bone.bone.matrix_local.inverted())*g.weight
 delta=transform.to_3x3().inverted_safe()@(coords[i]-original[i]);key.data[i].co=v.co+delta
 deltas[tuple(round(x,5) for x in v.co)]=delta
shirt=bpy.data.objects['Wear_TShirt'];shirt.shape_key_add(name='Basis');sk=shirt.shape_key_add(name='PlushContactCorrection')
for i,v in enumerate(shirt.data.vertices):sk.data[i].co=v.co+deltas.get(tuple(round(x,5) for x in v.co),Vector())
key.value=1;sk.value=1
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_PlushCorrective.blend')
