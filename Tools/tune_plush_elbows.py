import bpy,json,math
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene;objs=[bpy.data.objects[n] for n in ('Wear_LooseJacket','Wear_TShirt')]
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def assign(a,b,gate):
 for o in objs:
  for v in o.data.vertices:
   p=v.co;ax=abs(p.x);side='R' if p.x>0 else 'L'
   if gate==0:aw=smooth(.2,1.2,ax)
   else:aw=smooth(.2,1.2,ax)*smooth(2.55-.6*smooth(.6,1.0,ax),2.95-.6*smooth(.6,1.0,ax),p.z)
   fw=smooth(a,b,ax);ch=smooth(2.28,2.70,p.z);hp=1-smooth(1.95,2.24,p.z)
   ws={'Chest':(1-aw)*ch,'Spine':(1-aw)*(1-ch)*(1-hp),'Hips':(1-aw)*(1-ch)*hp,'UpperArm.'+side:aw*(1-fw),'Forearm.'+side:aw*fw}
   for g in list(v.groups):o.vertex_groups[g.group].remove([v.index])
   for name,w in ws.items():
    if w>1e-7:
     g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name);g.add([v.index],w,'REPLACE')
def count():
 total=0
 for name,f in [('VOY_Run',3),('VOY_Walk',20),('NPC_WaveHello_Hold',39),('NPC_CarryBoth_Hold',10),('NPC_HandOnChest_Hold',34),('NPC_OfferBothHands_Hold',11)]:
  r.animation_data.action=bpy.data.actions[name];s.frame_set(f);ob=objs[0].evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.to_mesh();m.calc_loop_triangles();vs=[v.co.copy() for v in m.vertices];ts=[tuple(t.vertices) for t in m.loop_triangles];tree=BVHTree.FromPolygons(vs,ts,all_triangles=True)
  total+=sum(1 for i,j in tree.overlap(tree) if i<j and not set(ts[i]).intersection(ts[j]));ob.to_mesh_clear()
 return total
best=None
for a,b,gate in [(a,b,0) for a in (.5,.65,.8,.95) for b in (1.45,1.6,1.75)]:
 assign(a,b,gate);n=count();print((a,b,gate),n,flush=True)
 if best is None or n<best[0]:best=(n,a,b,gate)
assign(*best[1:]);print('BEST',best)
r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_PlushWeights.blend')


