"""Reverse only dress_character.py additions in its earliest surviving output."""
import bpy,json,hashlib
from pathlib import Path
root=Path('C:/Users/Ragon/Documents/Blender')
assert Path(bpy.data.filepath).name=='VoyageLullaby_BeforeStrideRecovery.blend'
r=bpy.data.objects['Voyage_Rig']
assert r.get('template_clothing_revision') and not r.get('stride_recovery_revision')
def sha(data):return hashlib.sha256(repr(data).encode()).hexdigest()
def character_data():
    bones=[(b.name,b.parent.name if b.parent else None,tuple(b.head_local),tuple(b.tail_local),tuple(tuple(row) for row in b.matrix_local)) for b in r.data.bones if not b.name.startswith('CoatHem.')]
    actions={a.name:sha([(fc.data_path,fc.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in fc.keyframe_points]) for l in a.layers for s in l.strips for bag in s.channelbags for fc in bag.fcurves if 'CoatHem.' not in fc.data_path]) for a in bpy.data.actions}
    meshes={o.name:sha(([tuple(v.co) for v in o.data.vertices],[[tuple((g.group,g.weight)) for g in v.groups] for v in o.data.vertices])) for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith('Wear_')}
    return {'bones':sha(bones),'actions':actions,'meshes':meshes}
before=character_data()
for a in bpy.data.actions:
    for layer in a.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in list(bag.fcurves):
                    if 'pose.bones["CoatHem.' in fc.data_path:bag.fcurves.remove(fc)
for obj in list(bpy.data.objects):
    if obj.name.startswith('Wear_'):bpy.data.objects.remove(obj,do_unlink=True)
bpy.context.view_layer.objects.active=r
bpy.ops.object.mode_set(mode='EDIT')
for name in ('CoatHem.L','CoatHem.R'):r.data.edit_bones.remove(r.data.edit_bones[name])
bpy.ops.object.mode_set(mode='OBJECT')
del r['template_clothing_revision']
# First clothing pass replaced these material slots; original bare model had none.
with bpy.data.libraries.load(str(root/'VoyageLullaby_BeforeFullRevision20261010.blend'),link=False) as (source,target):
    target.meshes=['Plane','Plane.001']
for mesh,name in zip(target.meshes,['Plane','Plane.001']):
    if mesh:
        obj=bpy.data.objects[name];obj.data.materials.clear()
        for material in mesh.materials:obj.data.materials.append(material)
        bpy.data.meshes.remove(mesh)
after=character_data()
assert before==after,'Original character data changed during clothing removal'
assert len(r.data.bones)==22
out=root/'VoyageLullaby_BeforeFirstClothing_LOCKED.blend'
assert not out.exists(),'Never overwrite locked baseline'
bpy.ops.wm.save_as_mainfile(filepath=str(out))
Path('Logs/BeforeFirstClothing_Restoration.json').write_text(json.dumps({'source':'VoyageLullaby_BeforeStrideRecovery.blend','output':str(out),'original_character_data_unchanged':before==after,'bone_count':len(r.data.bones),'action_count':len(bpy.data.actions),'hashes':after},indent=2))
print('RESTORED FIRST-CLOTHING BASELINE',flush=True)
