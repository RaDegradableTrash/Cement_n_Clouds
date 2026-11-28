import bpy,math,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene;o=bpy.data.objects['Wear_LooseJacket'];r.animation_data.action=bpy.data.actions['NPC_HandOnChest_Hold'];s.frame_set(16)
u=r.pose.bones['UpperArm.R'];f=r.pose.bones['Forearm.R'];ar=u.bone.head_local;br=u.bone.tail_local;cr=f.bone.tail_local+(f.bone.tail_local-f.bone.head_local).normalized()*.075
base_u=u.matrix.copy();base_f=f.matrix.copy()
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def aim(bone,target):
 mat=bone.matrix.copy();pos=mat.translation.copy();mat=(bone.tail-bone.head).normalized().rotation_difference(target).to_matrix().to_4x4()@mat;mat.translation=pos;bone.matrix=mat;bpy.context.view_layer.update()
def test(ud,goal):
 u.matrix=base_u;f.matrix=base_f;bpy.context.view_layer.update();aim(u,ud);aim(f,(goal-f.head).normalized())
 a=u.head.copy();b=u.tail.copy();c=f.tail+(f.tail-f.head).normalized()*.075;offset=Vector((.25*(1-smooth(3.05,3.45,c.z)),0,0));prev=None;rotation=None
 for i in range(9):
  t=i/8;pos=a*(1-t)**2+b*2*t*(1-t)+c*t*t+offset*math.sin(math.pi*t);d=2*((b-a)*(1-t)+(c-b)*t)+offset*math.pi*math.cos(math.pi*t);axial=d.length/(2*((br-ar)*(1-t)+(cr-br)*t)).length;d.normalize();pb=r.pose.bones['SleeveFlex%02d.R'%i]
  if prev is None:rotation=(u.tail-u.head).normalized().rotation_difference(d)@u.matrix.to_quaternion()@u.bone.matrix_local.to_quaternion().inverted()@pb.bone.matrix_local.to_quaternion()
  else:rotation=prev.rotation_difference(d)@rotation
  prev=d.copy();mat=rotation.to_matrix().to_4x4()@Matrix.Diagonal((.75,axial,.75,1));mat.translation=pos;pb.matrix=mat
 bpy.context.view_layer.update();ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.to_mesh();m.calc_loop_triangles();vs=[v.co.copy() for v in m.vertices];ts=[tuple(t.vertices) for t in m.loop_triangles];tree=BVHTree.FromPolygons(vs,ts,all_triangles=True);count=sum(1 for i,j in tree.overlap(tree) if i<j and not set(ts[i]).intersection(ts[j]));ob.to_mesh_clear()
 return count,(f.tail-Vector((.30,.03,3.05))).length,tuple((f.tail-f.head).normalized()),tuple(f.tail)
best=None
for x in (.4,.6,.8,1.0):
 for y in (.3,.6,.9):
  for z in (-.1,-.3,-.6):
   for gy in (.20,.35,.50,.65):
    ud=Vector((x,y,z)).normalized();result=test(ud,Vector((.40,gy,3.05)));score=result[:2]
    if best is None or score<best[0]:best=(score,tuple(ud),result[2],result[3]);print('BEST',best,flush=True)
json.dump(best,open('Logs/PlushPoseFit.json','w'))
