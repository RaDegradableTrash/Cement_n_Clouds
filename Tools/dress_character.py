import bpy,bmesh,math,json
from mathutils import Vector
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
if r.get('template_clothing_revision'):raise RuntimeError('Already dressed')
r.data.pose_position='REST';bpy.context.view_layer.update()
body=bpy.data.objects['Plane.001']
def material(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=.78
    return m
skin=material('Template_Skin',(.69,.55,.40));shirt=material('Template_Inner',(.72,.75,.68))
coat=material('Template_Coat',(.13,.28,.27));pants=material('Template_Trousers',(.15,.19,.23))
boot=material('Template_Boots',(.16,.12,.09));trim=material('Template_Trim',(.48,.40,.24));metal=material('Template_Buckle',(.66,.46,.18))
for o in [body,bpy.data.objects['Plane']]:o.data.materials.clear();o.data.materials.append(skin)
base=body.copy();base.data=body.data.copy();bpy.context.collection.objects.link(base);base.name='ClothingWorkBase'
bpy.ops.object.select_all(action='DESELECT');base.select_set(True);bpy.context.view_layer.objects.active=base
for m in list(base.modifiers):
    if m.type=='ARMATURE':base.modifiers.remove(m)
    else:
        try:bpy.ops.object.modifier_apply(modifier=m.name)
        except RuntimeError:base.modifiers.remove(m)
sub=base.modifiers.new('Cutting resolution','SUBSURF');sub.subdivision_type='SIMPLE';sub.levels=2
bpy.ops.object.modifier_apply(modifier=sub.name)
created=[]
def shell(name,keep,offset,mat):
    o=base.copy();o.data=base.data.copy();bpy.context.collection.objects.link(o);o.name=name
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if not keep(o.matrix_world@f.calc_center_median())],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.normal_update()
    for v in bm.verts:v.co+=v.normal*(offset/o.scale.x)
    bm.to_mesh(o.data);bm.free();o.data.update()
    o.data.materials.clear();o.data.materials.append(mat)
    thickness=o.modifiers.new('Real edge thickness','SOLIDIFY');thickness.thickness=.035/o.scale.x;thickness.offset=0
    arm=o.modifiers.new('Clothing skin','ARMATURE');arm.object=r;arm.use_deform_preserve_volume=True
    for p in o.data.polygons:p.use_smooth=True
    created.append(o);return o
shell('Wear_Inner',lambda p:p.z>1.8 and abs(p.x)<1.72,.03,shirt)
shell('Wear_Trousers',lambda p:.28<p.z<1.96,.032,pants)
jacket=shell('Wear_ShortCoat',lambda p:p.z>2.04 and abs(p.x)<1.48 and not(abs(p.x)<.24 and p.y>-.62),.095,coat)
shell('Wear_Collar',lambda p:p.z>3.15 and abs(p.x)<.67,.13,trim)
shell('Wear_Cuffs',lambda p:1.39<abs(p.x)<1.63,.105,trim)
shell('Wear_Boots',lambda p:p.z<.48,.065,boot)
shell('Wear_BootRims',lambda p:.35<p.z<.50,.095,trim)
shell('Wear_Soles',lambda p:p.z<.03,.082,boot)
# A single hard buckle follows the pelvis without soft skinning.
bpy.ops.mesh.primitive_cube_add(size=1,location=(.30,-.12,2.07))
buckle=bpy.context.object;buckle.name='Wear_Buckle';buckle.scale=(.20,.08,.16)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bevel=buckle.modifiers.new('Rounded edges','BEVEL');bevel.width=.025;bevel.segments=2
bpy.ops.object.modifier_apply(modifier=bevel.name)
buckle.data.materials.append(metal);vg=buckle.vertex_groups.new(name='Spine');vg.add(list(range(len(buckle.data.vertices))),1,'REPLACE')
arm=buckle.modifiers.new('Rigid attachment','ARMATURE');arm.object=r;created.append(buckle)
# Two light hem bones, roots fixed to the torso. Body remains intact for later outfits.
bpy.context.view_layer.objects.active=r;bpy.ops.object.mode_set(mode='EDIT')
for side,sign in [('L',-1),('R',1)]:
    b=r.data.edit_bones.new('CoatHem.'+side);b.head=(sign*.43,-.65,2.35);b.tail=(sign*.52,-.65,2.02);b.parent=r.data.edit_bones['Spine'];b.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT')
for v in jacket.data.vertices:
    p=jacket.matrix_world@v.co
    influence=max(0,min(.32,(2.34-p.z)*1.05))
    if influence<=0:continue
    old=[(jacket.vertex_groups[g.group],g.weight) for g in v.groups]
    for g,w in old:g.add([v.index],w*(1-influence),'REPLACE')
    name='CoatHem.'+('L' if p.x<0 else 'R');vg=jacket.vertex_groups.get(name) or jacket.vertex_groups.new(name=name);vg.add([v.index],influence,'REPLACE')
# Small delayed hem sway in authored clips. Matching phase curves start at the
# exact source phase, retaining the all-frame transition invariant.
def hem_value(name,f,count,sign):
    if name.startswith('PHASE_') or name.startswith('JUMP_'):
        parts=name.split('_');gait=parts[1];start=int(parts[2]);n=32 if gait=='Walk' else 24
        initial=.045*math.sin(start/n*math.tau-.6+sign*.2)
        return initial*(1-(f-1)/max(1,count-1))
    amplitude=.045 if name in ['VOY_Run','VOY_Walk'] else .015
    return amplitude*math.sin((f-1)/max(1,count-1)*math.tau-.6+sign*.2)
for action in list(bpy.data.actions):
    r.animation_data.action=action;count=int(action.frame_range[1])
    for side,sign in [('L',-1),('R',1)]:
        b=r.pose.bones['CoatHem.'+side];b.rotation_mode='XYZ'
        for f in range(1,count+1):
            b.rotation_euler=(hem_value(action.name,f,count,sign),0,0);b.keyframe_insert('rotation_euler',frame=f,group=b.name)
bpy.data.objects.remove(base,do_unlink=True)
r.data.pose_position='POSE';r.animation_data.action=bpy.data.actions['VOY_Idle'];s.frame_set(1)
r['template_clothing_revision']=True
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
with open('C:/Users/Ragon/Voyage/Logs/ClothingAuthoring.json','w') as f:json.dump({'meshes':[{'name':o.name,'vertices':len(o.data.vertices)} for o in created],'hem_bones':['CoatHem.L','CoatHem.R'],'body_preserved':True},f,indent=2)
print('CLOTHING SAVED')
