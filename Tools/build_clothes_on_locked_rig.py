"""Garment-only candidate on the verified before-first-clothing baseline."""
import bpy
from pathlib import Path
assert Path(bpy.data.filepath).name=='VoyageLullaby_BeforeFirstClothing_LOCKED.blend'
rig=bpy.data.objects['Voyage_Rig'];scene=bpy.context.scene
original_action=rig.animation_data.action;original_frame=scene.frame_current
original_pose=rig.data.pose_position
for name,color in [('Casual_Jacket',(.24,.24,.24,1)),('Casual_TShirt',(.82,.82,.82,1)),('Casual_Shoes',(.08,.08,.08,1))]:
    material=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color=color
# Reuse only the garment construction section, before any body mask or save.
source=Path('Tools/rebuild_plush_clothes.py').read_text().split("body=bpy.data.objects['Plane.001']")[0]
source=source.replace("rx*(.82 if z<=3.16 else 1)","rx*(.76 if z<=3.16 else 1)")
source=source.replace("rows.append(((sign*x,y,z),rad,rad))","rows.append(((sign*x,y,z),rad*.92,rad*.92))")
exec(compile(source,'garment_geometry_only','exec'))
weights=Path('Tools/garment_only_weight_trial.py').read_text().split('r.animation_data.action=original_action;s.frame_set(original_frame)')[0]
weights=weights.replace('m.use_deform_preserve_volume=True','m.use_deform_preserve_volume=False')
exec(compile(weights,'clothing_weights_only','exec'))
original_objects=set(bpy.data.objects);original_actions=set(bpy.data.actions)
with bpy.data.libraries.load('C:/Users/Ragon/Documents/Blender/VoyageLullaby_VolumeGarments.blend',link=False) as (src,dst):
    dst.objects=['Wear_Trousers','Wear_Boots']
for obj in dst.objects:
    bpy.context.collection.objects.link(obj);obj.parent=rig
    for mod in obj.modifiers:
        if mod.type=='ARMATURE':mod.object=rig
for obj in list(bpy.data.objects):
    if obj not in original_objects and obj not in dst.objects:bpy.data.objects.remove(obj,do_unlink=True)
for a in list(bpy.data.actions):
    if a not in original_actions:bpy.data.actions.remove(a)
# Spatially fit garment weights to the actual original skin, not horizontal X bands.
from mathutils.kdtree import KDTree
reference=bpy.data.objects['Plane.001'].copy();reference.data=reference.data.copy();bpy.context.collection.objects.link(reference)
bpy.context.view_layer.objects.active=reference
for mod in list(reference.modifiers):
    if mod.type in {'ARMATURE','CORRECTIVE_SMOOTH'}:reference.modifiers.remove(mod)
    else:bpy.ops.object.modifier_apply(modifier=mod.name)
sub=reference.modifiers.new('Transfer sample density','SUBSURF');sub.levels=2;sub.subdivision_type='SIMPLE';bpy.ops.object.modifier_apply(modifier=sub.name)
tree=KDTree(len(reference.data.vertices))
for v in reference.data.vertices:tree.insert(reference.matrix_world@v.co,v.index)
tree.balance()
for obj in [bpy.data.objects['Wear_LooseJacket'],bpy.data.objects['Wear_TShirt']]:
    for v in obj.data.vertices:
        nearest=tree.find_n(obj.matrix_world@v.co,4);ws={};total=0
        for co,index,distance in nearest:
            influence=1/max(distance,.0001)**3;total+=influence
            for g in reference.data.vertices[index].groups:
                name=reference.vertex_groups[g.group].name
                if name in rig.data.bones:ws[name]=ws.get(name,0)+g.weight*influence
        total=sum(ws.values())
        for g in list(v.groups):obj.vertex_groups[g.group].remove([v.index])
        for name,w in ws.items():
            group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name);group.add([v.index],w/total,'REPLACE')
bpy.data.objects.remove(reference,do_unlink=True)
rig.animation_data.action=original_action
rig.data.pose_position=original_pose
scene.frame_set(original_frame)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_GarmentOnlyCandidate.blend')
# Render in memory after saving; do not change the preserved scene timeline.
review=Path('Tools/render_clothing_review.py').read_text().replace("'/Logs/'","'/Logs/'")
review=review.replace("/Logs/'+action", "/Logs/LockedRig_'+action")
exec(compile(review,'garment_review','exec'))
