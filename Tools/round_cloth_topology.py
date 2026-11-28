import bpy,bmesh
from mathutils.kdtree import KDTree
r=bpy.data.objects['Voyage_Rig'];r.data.pose_position='REST';bpy.context.view_layer.update()
for name in ('Wear_LooseJacket',):
 o=bpy.data.objects[name];bpy.context.view_layer.objects.active=o
 for m in list(o.modifiers):
  if m.type=='ARMATURE':break
  bpy.ops.object.modifier_apply(modifier=m.name)
 kd=KDTree(len(o.data.vertices));old=[]
 for v in o.data.vertices:
  kd.insert(v.co,v.index);old.append({g.group:g.weight for g in v.groups})
 kd.balance()
 rem=o.modifiers.new('Uniform padded fabric','REMESH');rem.mode='VOXEL';rem.voxel_size=.045;rem.use_smooth_shade=True
 bpy.ops.object.modifier_move_to_index(modifier=rem.name,index=0);bpy.ops.object.modifier_apply(modifier=rem.name)
 bm=bmesh.new();bm.from_mesh(o.data)
 for _ in range(4):bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.4,use_axis_x=True,use_axis_y=True,use_axis_z=True)
 bm.to_mesh(o.data);bm.free()
 for v in o.data.vertices:
  weights={}
  for co,index,dist in kd.find_n(v.co,6):
   for k,w in old[index].items():weights[k]=weights.get(k,0)+w/max(.005,dist)**2
  total=sum(weights.values())
  for k,w in weights.items():
   if w/total>.0001:o.vertex_groups[k].add([v.index],w/total,'REPLACE')
 for p in o.data.polygons:p.use_smooth=True
 print('PADDED MESH',name,len(o.data.vertices))
r.data.pose_position='POSE';r.animation_data.action=bpy.data.actions['VOY_Idle'];bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_PaddedCandidate.blend')
exec(compile(open('Tools/render_clothing_review.py').read(),'render','exec'))

