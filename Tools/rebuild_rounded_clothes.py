"""Clean casual shirt and loose open jacket, authored in the bind pose."""
import bpy,bmesh,math,json
from mathutils import Vector
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
r.data.pose_position='REST';bpy.context.view_layer.update()
body=bpy.data.objects['Plane.001']
for o in list(bpy.data.objects):
    if o.name.startswith('Wear_') and o.name not in ('Wear_Trousers','Wear_Boots','Wear_Soles'):
        bpy.data.objects.remove(o,do_unlink=True)
def mat(name,color):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
    m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.88
    return m
shirtmat=mat('Casual_TShirt',(.83,.83,.83));coatmat=mat('Casual_Jacket',(.16,.16,.16))
pantsmat=mat('Casual_Pants',(.095,.095,.095));shoemat=mat('Casual_Shoes',(.12,.12,.12))
for name,material in [('Wear_Trousers',pantsmat),('Wear_Boots',shoemat),('Wear_Soles',shoemat)]:
    o=bpy.data.objects[name];o.data.materials.clear();o.data.materials.append(material)
base=body.copy();base.data=body.data.copy();bpy.context.collection.objects.link(base);base.name='GarmentBindBase'
bpy.ops.object.select_all(action='DESELECT');base.select_set(True);bpy.context.view_layer.objects.active=base
for mod in list(base.modifiers):
    if mod.type=='ARMATURE':base.modifiers.remove(mod)
    else:
        try:bpy.ops.object.modifier_apply(modifier=mod.name)
        except RuntimeError:base.modifiers.remove(mod)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
sub=base.modifiers.new('Construction loops','SUBSURF');sub.subdivision_type='SIMPLE';sub.levels=1;bpy.ops.object.modifier_apply(modifier=sub.name)

def garment(name,hem,sleeve,offset,material,open_front=False):
    o=base.copy();o.data=base.data.copy();bpy.context.collection.objects.link(o);o.name=name
    bm=bmesh.new();bm.from_mesh(o.data)
    # Slice geometry before trimming. Every visible edge is a continuous loop,
    # rather than a staircase of faces selected by their centers.
    cuts=[((0,0,hem),(0,0,1)),((sleeve,0,0),(1,0,0)),((-sleeve,0,0),(1,0,0)),
          ((.38,0,0),(1,0,0)),((-.38,0,0),(1,0,0)),((0,0,3.13),(0,0,1))]
    if open_front:cuts += [((.28,0,0),(1,0,0)),((-.28,0,0),(1,0,0)),((0,-.60,0),(0,1,0))]
    for co,no in cuts:bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=co,plane_no=no)
    def remove(f):
        p=f.calc_center_median()
        return p.z<hem-.00001 or abs(p.x)>sleeve+.00001 or (abs(p.x)<.38 and p.z>3.13) or (open_front and abs(p.x)<.28 and p.y>-.60)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if remove(f)],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    for _ in range(5):
        bmesh.ops.smooth_vert(bm,verts=[v for v in bm.verts if not v.is_boundary],factor=.4,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        p=v.co.copy();v.co += v.normal*offset
        if not open_front and v.is_boundary and abs(p.x)<.40 and p.z>3.10:
            a=math.atan2(p.y+.65,p.x)
            v.co=Vector((.43*math.cos(a),-.65+.37*math.sin(a),3.20-.14*max(0,math.sin(a))))
        if open_front:
            # Extra width below the armhole; the long hem hangs from the waist.
            torso=max(0,min(1,(2.72-p.z)/.58))
            v.co.x += (.19*torso)*(1 if p.x>0 else -1)
            v.co.y += .14*torso*(1 if p.y>-.65 else -1)
            v.co.z -= .22*max(0,min(1,(2.30-p.z)/.46))
        if v.is_boundary and abs(p.z-hem)<.002:v.co.z=hem-(.22 if open_front else 0)
    for _ in range(12):
        bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.45,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
    o.data.materials.clear();o.data.materials.append(material)
    smooth=o.modifiers.new('Tailored surface','SUBSURF');smooth.levels=2;smooth.render_levels=2
    thickness=o.modifiers.new('Fabric edge','SOLIDIFY');thickness.thickness=.16 if open_front else .055;thickness.offset=1;thickness.use_even_offset=False
    bevel=o.modifiers.new('Soft rounded fabric edges','SUBSURF');bevel.levels=1;bevel.render_levels=1
    arm=o.modifiers.new('Garment skin','ARMATURE');arm.object=r;arm.use_deform_preserve_volume=True
    for face in o.data.polygons:face.use_smooth=True
    if open_front:
        for v in o.data.vertices:
            w=max(0,min(.38,(2.25-v.co.z)*.65))
            if not w:continue
            for g in list(v.groups):o.vertex_groups[g.group].add([v.index],g.weight*(1-w),'REPLACE')
            group=o.vertex_groups.get('CoatHem.'+('L' if v.co.x<0 else 'R')) or o.vertex_groups.new(name='CoatHem.'+('L' if v.co.x<0 else 'R'))
            group.add([v.index],w,'REPLACE')
    # Broad smooth weight transitions prevent the padded shoulder from creasing.
    neighbors=[set() for v in o.data.vertices]
    for e in o.data.edges:
        a,b=e.vertices;neighbors[a].add(b);neighbors[b].add(a)
    weights=[{g.group:g.weight for g in v.groups} for v in o.data.vertices]
    for _ in range(24):
        result=[]
        for i,w in enumerate(weights):
            adjacent=neighbors[i]
            out={k:v*.5 for k,v in w.items()}
            for j in adjacent:
                for k,v in weights[j].items():out[k]=out.get(k,0)+v*.5/max(1,len(adjacent))
            result.append(out)
        weights=result
    for i,w in enumerate(weights):
        for g in list(o.data.vertices[i].groups):o.vertex_groups[g.group].remove([i])
        total=sum(w.values())
        for k,v in w.items():
            if v>.00001:o.vertex_groups[k].add([i],v/total,'REPLACE')
    if open_front:
        for v in o.data.vertices:
            p=v.co;ax=abs(p.x)
            if p.z<2.60:continue
            armw=max(0,min(1,(ax-.30)/.75));armw=armw*armw*(3-2*armw)
            fw=max(0,min(1,(ax-1.05)/.62));fw=fw*fw*(3-2*fw)
            suffix='R' if p.x>0 else 'L'
            for g in list(v.groups):o.vertex_groups[g.group].remove([v.index])
            for name,w in [('Chest',1-armw),('UpperArm.'+suffix,armw*(1-fw)),('Forearm.'+suffix,armw*fw)]:
                if w>0:
                    g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name);g.add([v.index],w,'REPLACE')
    return o
garment('Wear_TShirt',1.79,.82,.15,shirtmat)
garment('Wear_LooseJacket',1.85,1.69,.30,coatmat,True)
bpy.data.objects.remove(base,do_unlink=True)
# Keep the editable body, but hide surfaces covered by clothing.
group=body.vertex_groups.get('ClothingVisibleBody') or body.vertex_groups.new(name='ClothingVisibleBody')
for v in body.data.vertices:
    p=body.matrix_world @ v.co
    visible = p.z<1.68 or p.z>3.04 or abs(p.x)>1.62
    group.add([v.index],1.0 if visible else 0.0,'REPLACE')
mask=body.modifiers.get('Covered torso visibility') or body.modifiers.new('Covered torso visibility','MASK')
mask.vertex_group=group.name
bpy.context.view_layer.objects.active=body
bpy.ops.object.modifier_move_to_index(modifier=mask.name,index=len(body.modifiers)-1)

r.data.pose_position='POSE';r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_RoundedCandidate.blend')
exec(compile(open('C:/Users/Ragon/Voyage/Tools/render_clothing_review.py').read(),'render_clothing_review.py','exec'))





