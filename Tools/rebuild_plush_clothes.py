"""Plush, closed-volume jacket: no nested sleeve walls or overlapping shirt shell."""
import bpy,bmesh,math,json
from mathutils import Vector
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
r.data.pose_position='REST';bpy.context.view_layer.update()
for name in ('Wear_TShirt','Wear_LooseJacket'):
 o=bpy.data.objects.get(name)
 if o:bpy.data.objects.remove(o,do_unlink=True)
verts=[];faces=[]
def rings(rows,axis='Z',sign=1,n=40):
 start=len(verts)
 for center,ra,rb in rows:
  for j in range(n):
   a=j*math.tau/n;c=Vector(center)
   if axis=='Z':c+=Vector((ra*math.copysign(abs(math.cos(a))**.78,math.cos(a)),rb*math.copysign(abs(math.sin(a))**.78,math.sin(a)),0))
   else:
    # Give the sleeve an asymmetric section: puff outside, clearance inside.
    # A circular tube forces the relaxed arm away from a thick coat body.
    inner=max(0,min(1,(1.70-abs(center[0]))/.25))
    c+=Vector((0,ra*math.cos(a),rb*math.sin(a)*(1-.38*inner*max(0,-math.sin(a)))))
   verts.append(tuple(c))
 for i in range(len(rows)-1):
  for j in range(n):
   a=start+i*n+j;b=start+i*n+(j+1)%n;faces.append((a,b,b+n,a+n))
 faces.append(tuple(start+j for j in reversed(range(n))))
 faces.append(tuple(start+(len(rows)-1)*n+j for j in range(n)))
# Plump body, rounded lower hem and small neckline; the body is fully enclosed.
rows=[]
for z,rx,ry in [(1.63,.76,.56),(1.68,.83,.62),(1.79,.85,.64),(1.84,.83,.62),(1.91,.91,.68),(2.10,.94,.70),(2.40,.92,.69),(2.70,.88,.65),(2.98,.84,.61),(3.16,.73,.53),(3.28,.51,.39),(3.40,.29,.25),(3.53,.27,.24)]:
 rows.append(((0,-.65,z),rx*(.82 if z<=3.16 else 1),ry))
rings(rows)
for sign in (-1,1):
 rows=[]
 # Inflated shoulder, rounded elbow, taper to a snug plush cuff at the wrist.
 for x,rad in [(.33,.36),(.48,.44),(.65,.46),(.84,.47),(1.04,.48),(1.25,.48),(1.43,.45),(1.57,.40),(1.65,.32),(1.70,.28),(1.78,.28),(1.82,.26)]:
  z=3.145-.128*x;y=-.65
  rows.append(((sign*x,y,z),rad,rad))
 rings(rows,'X',sign)
# A thick rolled hood/collar, with its own silhouette above the shoulder mass.
start=len(verts);major=48;minor=16
for j in range(major):
 a=j*math.tau/major
 for k in range(minor):
  b=k*math.tau/minor
  verts.append(((.43+.15*math.cos(b))*math.cos(a),-.65+(.34+.15*math.cos(b))*math.sin(a),3.29-.10*math.sin(a)+.15*math.sin(b)))
for j in range(major):
 for k in range(minor):
  faces.append((start+j*minor+k,start+((j+1)%major)*minor+k,start+((j+1)%major)*minor+(k+1)%minor,start+j*minor+(k+1)%minor))
mesh=bpy.data.meshes.new('Plush unified coat');mesh.from_pydata(verts,[],faces);mesh.update()
o=bpy.data.objects.new('Wear_LooseJacket',mesh);bpy.context.collection.objects.link(o)
bpy.context.view_layer.objects.active=o;o.select_set(True)
bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
rem=o.modifiers.new('Fuse sewn volumes','REMESH');rem.mode='VOXEL';rem.voxel_size=.038;rem.use_smooth_shade=True;bpy.ops.object.modifier_apply(modifier=rem.name)
bm=bmesh.new();bm.from_mesh(o.data)
for _ in range(5):bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.45,use_axis_x=True,use_axis_y=True,use_axis_z=True)
# Exact panel borders, sharing the coat surface instead of interpenetrating shells.
for co,no in [((0,0,2.33),(1,0,-.44)),((0,0,2.33),(1,0,.44)),((0,0,2.34),(0,0,1)),((0,0,3.18),(0,0,1)),((0,0,1.85),(0,0,1)),((1.68,0,0),(1,0,0)),((-1.68,0,0),(1,0,0))]:
 bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=co,plane_no=no)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
coatmat=bpy.data.materials['Casual_Jacket'];shirtmat=bpy.data.materials['Casual_TShirt']
coatmat.diffuse_color=(.24,.24,.24,1);shirtmat.diffuse_color=(.82,.82,.82,1)
o.data.materials.append(coatmat);o.data.materials.append(shirtmat)
o.data.materials.append(bpy.data.materials['Casual_Shoes'])
# Recess the inner shirt and raise broad lapels directly in the sewn surface.
for v in o.data.vertices:
 p=v.co
 if p.y>-.25 and 2.30<p.z<3.22:
  edge=.44*(p.z-2.33);dist=abs(p.x)-edge
  front=max(0,min(1,(p.y+.25)/.22))
  p.y+=front*(.12*math.exp(-((dist-.10)/.10)**2)-.045*(1-max(0,min(1,dist/.08))))
o.data.update()
for p in o.data.polygons:
 p.use_smooth=True;c=p.center
 p.material_index=1 if abs(c.x)<.44*(c.z-2.33)+.00001 and c.y>-.25 and 2.34<c.z<3.18 else (2 if c.z<1.85 or abs(c.x)>1.68 else 0)
# Weight every point by smooth anatomical fields; no discontinuity at the armpit.
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
for v in o.data.vertices:
 p=v.co;ax=abs(p.x);side='R' if p.x>0 else 'L'
 armw=smooth(.38,.82,ax)*smooth(2.35,2.65,p.z)
 fore=smooth(1.08,1.48,ax)
 chest=smooth(2.28,2.70,p.z);hips=1-smooth(1.95,2.24,p.z)
 weights={'Chest':(1-armw)*chest,'Spine':(1-armw)*(1-chest)*(1-hips),'Hips':(1-armw)*(1-chest)*hips,'UpperArm.'+side:armw*(1-fore),'Forearm.'+side:armw*fore}
 for name,w in weights.items():
  if w>1e-7:
   g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name);g.add([v.index],w,'REPLACE')
# Split only by material; both edges retain identical position and weights.
shirt=o.copy();shirt.data=o.data.copy();bpy.context.collection.objects.link(shirt);shirt.name='Wear_TShirt'
for obj,keep in [(o,0),(shirt,1)]:
 bm=bmesh.new();bm.from_mesh(obj.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if (f.material_index==1)!=(keep==1)],context='FACES')
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bm.to_mesh(obj.data);bm.free()
 if keep==1:
  obj.data.materials.clear();obj.data.materials.append(shirtmat)
  for p in obj.data.polygons:p.material_index=0
 arm=obj.modifiers.new('Plush skin','ARMATURE');arm.object=r;arm.use_deform_preserve_volume=False
 obj.parent=r
body=bpy.data.objects['Plane.001'];g=body.vertex_groups.get('ClothingVisibleBody') or body.vertex_groups.new(name='ClothingVisibleBody')
for v in body.data.vertices:
 p=body.matrix_world@v.co
 visible=p.z<1.65 or abs(p.x)>1.69
 g.add([v.index],1.0 if visible else 0.0,'REPLACE')
mask=body.modifiers.get('Covered torso visibility') or body.modifiers.new('Covered torso visibility','MASK');mask.vertex_group=g.name
r.data.pose_position='POSE';r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_PlushCandidate.blend')
exec(compile(open('Tools/render_clothing_review.py').read(),'render','exec'))



