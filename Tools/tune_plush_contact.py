import bpy,math,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene;o=bpy.data.objects['Wear_LooseJacket'];r.animation_data.action=bpy.data.actions['NPC_HandOnChest_Hold']
rest=r.data.bones['UpperArm.R'];ar=rest.head_local;br=rest.tail_local;fore=r.data.bones['Forearm.R'];cr=fore.tail_local+(fore.tail_local-fore.head_local).normalized()*.075
def test(root,height,rad):
 total=0
 for frame in (3,19,40):
  s.frame_set(frame);u=r.pose.bones['UpperArm.R'];f=r.pose.bones['Forearm.R'];a=u.head.copy();b=u.tail.copy();c=f.tail+(f.tail-f.head).normalized()*.075
  chord=c-a;length=chord.length;chord.normalize();mid=(a+c)*.5;bulge=b-mid;bulge-=chord*bulge.dot(chord);bulge.normalize();h=min(height,length*.45);radius=length*length/(8*h)+h*.5;angle=math.asin(min(1,length/(2*radius)));prev=None;rot=None
  for i in range(9):
   t=i/8;phi=(2*t-1)*angle
   pos=mid-bulge*(radius-h)+chord*(radius*math.sin(phi))+bulge*(radius*math.cos(phi));pos.y+=root*(1-t)
   d=(chord*math.cos(phi)-bulge*math.sin(phi))*(2*angle*radius);d.y-=root;axial=d.length/(((br-ar)*(1-t)+(cr-br)*t)*2).length;d.normalize()
   pb=r.pose.bones['SleeveFlex%02d.R'%i]
   if prev is None:rot=(u.tail-u.head).normalized().rotation_difference(d)@u.matrix.to_quaternion()@u.bone.matrix_local.to_quaternion().inverted()@pb.bone.matrix_local.to_quaternion()
   else:rot=prev.rotation_difference(d)@rot
   prev=d.copy();m=rot.to_matrix().to_4x4()@Matrix.Diagonal((rad,axial,rad,1));m.translation=pos;pb.matrix=m
  bpy.context.view_layer.update();ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.to_mesh();m.calc_loop_triangles();vs=[v.co.copy() for v in m.vertices];ts=[tuple(t.vertices) for t in m.loop_triangles];tree=BVHTree.FromPolygons(vs,ts,all_triangles=True);total+=sum(1 for i,j in tree.overlap(tree) if i<j and not set(ts[i]).intersection(ts[j]));ob.to_mesh_clear()
 return total
best=None
for root in (0,.15,.3,.45,.6):
 for h in (.08,.12,.18,.24,.30):
  for rad in (.55,.65,.75,.85):
   count=test(root,h,rad);score=(count,abs(rad-.75)+abs(root-.2)+abs(h-.18))
   if best is None or score<best[0]:best=(score,root,h,rad);print('BEST',best,flush=True)
json.dump(best,open('Logs/PlushChestFit.json','w'))
