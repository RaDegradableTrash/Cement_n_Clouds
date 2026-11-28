"""Build rounded clothing geometry on untouched original character skin."""
import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector
assert 'BeforeFirstClothing_LOCKED' in bpy.data.filepath
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
action=r.animation_data.action;frame=s.frame_current;pose=r.data.pose_position
r.data.pose_position='REST';bpy.context.view_layer.update()
body=bpy.data.objects['Plane.001']
materials={}
for name,col in [('Casual_Jacket',.22),('Casual_TShirt',.82),('Casual_Trousers',.11),('Casual_Shoes',.075)]:
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=(col,col,col,1);materials[name]=m
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def garment(name,keep,kind,material):
 o=body.copy();o.data=body.data.copy();bpy.context.collection.objects.link(o);o.name=name
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 for m in list(o.modifiers):
  if m.type=='ARMATURE' or m.type=='CORRECTIVE_SMOOTH':o.modifiers.remove(m)
  else:bpy.ops.object.modifier_apply(modifier=m.name)
 sub=o.modifiers.new('Garment topology','SUBSURF');sub.levels=2;sub.subdivision_type='SIMPLE';bpy.ops.object.modifier_apply(modifier=sub.name)
 bm=bmesh.new();bm.from_mesh(o.data)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if not keep(o.matrix_world@f.calc_center_median())],context='FACES')
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bm.normal_update()
 # Sculpt a full outer silhouette; thickness below only closes the exposed rims.
 inv=o.matrix_world.inverted().to_3x3()
 for v in bm.verts:
  p=o.matrix_world@v.co;n=(o.matrix_world.to_3x3().inverted().transposed()@v.normal).normalized()
  if kind=='coat':
   arm=smooth(.65,1.05,abs(p.x));cuff=smooth(1.50,1.73,abs(p.x))
   offset=(.20*(1-arm)+(.20-.10*cuff)*arm)
   # Inner armpit remains a soft shallow gusset rather than inflated into the torso.
   offset*=1-.55*arm*max(0,-n.z)*(1-cuff)
   v.co+=inv@(n*offset)
  else:v.co+=inv@(n*(.095 if kind=='pants' else .13))
 for _ in range(3):bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.18,use_axis_x=True,use_axis_y=True,use_axis_z=True)
 bm.to_mesh(o.data);bm.free();o.data.update()
 o.data.materials.clear();o.data.materials.append(materials[material])
 if kind=='coat':
  o.data.materials.append(materials['Casual_TShirt']);o.data.materials.append(materials['Casual_Shoes'])
  for p in o.data.polygons:
   c=o.matrix_world@p.center
   p.material_index=1 if c.y>-.24 and 2.22<c.z<3.19 and abs(c.x)<.43*(c.z-2.15) else (2 if abs(c.x)>1.61 or c.z<1.85 else 0)
 for p in o.data.polygons:p.use_smooth=True
 sub=o.modifiers.new('Round silhouette','SUBSURF');sub.levels=1;bpy.ops.object.modifier_apply(modifier=sub.name)
 rim=o.modifiers.new('Closed soft edges','SOLIDIFY');rim.thickness=.065/max(o.scale);rim.offset=-1;bpy.ops.object.modifier_apply(modifier=rim.name)
 arm=o.modifiers.new('Original skeleton skin','ARMATURE');arm.object=r;arm.use_deform_preserve_volume=False
 return o
garment('Wear_LooseJacket',lambda p:p.z>1.72 and abs(p.x)<1.76,'coat','Casual_Jacket')
garment('Wear_Trousers',lambda p:.30<p.z<1.88,'pants','Casual_Trousers')
garment('Wear_Boots',lambda p:p.z<.43,'boots','Casual_Shoes')
r.data.pose_position=pose;r.animation_data.action=action;s.frame_set(frame)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_VolumeGarments.blend')
source=Path('Tools/render_clothing_review.py').read_text().replace("/Logs/'+action","/Logs/VolumeGarment_'+action")
exec(compile(source,'review','exec'))
