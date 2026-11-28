import bpy,math,json
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene;objs=[bpy.data.objects[n] for n in ('Wear_LooseJacket','Wear_TShirt')]
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
cache={}
for o in objs:
 cache[o.name]=[]
 for v in o.data.vertices:
  w=[(g.group,g.weight) for g in v.groups if o.vertex_groups[g.group].name.startswith('SleeveFlex')];total=sum(g[1] for g in w)
  cache[o.name].append([(k,val/total) for k,val in w] if total else [])
def assign(a,b,z):
 for o in objs:
  for v,w in zip(o.data.vertices,cache[o.name]):
   if not w:continue
   p=v.co;ax=abs(p.x);gate=smooth(z,3.0,p.z);gate+=(1-gate)*smooth(.65,1.05,ax);aw=smooth(a,b,ax)*gate;ch=smooth(2.28,2.7,p.z);hp=1-smooth(1.95,2.24,p.z)
   for g in list(v.groups):o.vertex_groups[g.group].remove([v.index])
   for name,val in [('Chest',(1-aw)*ch),('Spine',(1-aw)*(1-ch)*(1-hp)),('Hips',(1-aw)*(1-ch)*hp)]:
    o.vertex_groups[name].add([v.index],val,'REPLACE')
   for k,val in w:o.vertex_groups[k].add([v.index],val*aw,'REPLACE')
def count():
 total=0
 for name,f in [('NPC_HandOnChest_Hold',3),('NPC_HandOnChest_Hold',30),('VOY_Idle',40),('VOY_Run',19),('NPC_WaveHello_Hold',39)]:
  r.animation_data.action=bpy.data.actions[name];s.frame_set(f);ob=objs[0].evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.to_mesh();m.calc_loop_triangles();vs=[v.co.copy() for v in m.vertices];ts=[tuple(t.vertices) for t in m.loop_triangles];tree=BVHTree.FromPolygons(vs,ts,all_triangles=True);total+=sum(1 for i,j in tree.overlap(tree) if i<j and not set(ts[i]).intersection(ts[j]));ob.to_mesh_clear()
 return total
best=None
for a in (0,.1,.2,.3):
 for b in (.8,1.0,1.2):
  for z in (1.8,2.1,2.4):
   assign(a,b,z);n=count()
   if best is None or n<best[0]:best=(n,a,b,z);print('BEST',best,flush=True)
assign(*best[1:]);json.dump(best,open('Logs/PlushShoulderFit.json','w'))
r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_PlushFinal.blend')
