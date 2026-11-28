import bpy,collections,sys
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene;o=bpy.data.objects['Wear_LooseJacket'];args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['NPC_HandOnChest_Hold','40'];r.animation_data.action=bpy.data.actions[args[0]];s.frame_set(int(args[1]))
e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();ts=[tuple(t.vertices) for t in m.loop_triangles];vs=[v.co.copy() for v in m.vertices];tree=BVHTree.FromPolygons(vs,ts,all_triangles=True)
h=collections.Counter()
for i,j in tree.overlap(tree):
 if i>=j or set(ts[i]).intersection(ts[j]):continue
 a=sum((o.data.vertices[k].co for k in ts[i]),vs[0]*0)/3;b=sum((o.data.vertices[k].co for k in ts[j]),vs[0]*0)/3
 h[(round(a.x,1),round(a.z,1),round(b.x,1),round(b.z,1))]+=1
print(h.most_common(20))
