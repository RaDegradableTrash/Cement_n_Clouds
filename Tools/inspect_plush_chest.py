import bpy,collections,json
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene;o=bpy.data.objects['Wear_LooseJacket']
for pose in ['REST','POSE']:
 r.data.pose_position=pose;r.animation_data.action=bpy.data.actions['NPC_HandOnChest_Hold'];s.frame_set(19)
 ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.to_mesh();m.calc_loop_triangles();vs=[v.co.copy() for v in m.vertices];ts=[tuple(t.vertices) for t in m.loop_triangles];tree=BVHTree.FromPolygons(vs,ts,all_triangles=True)
 pairs=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(ts[i]).intersection(ts[j])]
 hist=collections.Counter()
 for i,j in pairs:
  p=sum((vs[k] for k in ts[i]),vs[0]*0)/3;hist[tuple(round(x*4)/4 for x in p)]+=1
 print(pose,len(pairs),hist.most_common(20));ob.to_mesh_clear()

for side in ('L','R'):
 print(side,tuple(r.pose.bones['UpperArm.'+side].head),tuple(r.pose.bones['UpperArm.'+side].tail),tuple(r.pose.bones['Forearm.'+side].tail))

