"""Export only the origin character. Never saves changes to the source blend."""
import bpy
import json
from pathlib import Path
from mathutils import Matrix, Vector

root = Path(__file__).resolve().parents[2]
destination = root / 'Assets/PlayerCharacter/PlayerCharacter.fbx'
destination.parent.mkdir(parents=True, exist_ok=True)
rig = min((o for o in bpy.data.objects if o.type == 'ARMATURE'),
          key=lambda o: o.matrix_world.translation.length)
assert rig.matrix_world.translation.length < .1
meshes = [o for o in rig.children_recursive if o.type == 'MESH' and not o.hide_get() and not o.hide_render]
assert {o.name for o in meshes} == {'Body', 'Clothes', 'Head', 'Hair_Back', 'Hair_Front',
                                     'Circle.001', 'Eyebrows', 'UpperLidLine'}
assert not any(m.type == 'MIRROR' for o in meshes for m in o.modifiers)
rig.animation_data.action = None
for track in rig.animation_data.nla_tracks:
    track.mute = True
for bone in rig.pose.bones:
    bone.matrix_basis.identity()
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()


def bake_surface(obj):
    """Evaluate static surface modifiers separately for each shape, retaining skin weights."""
    old_keys = obj.data.shape_keys
    settings = [(k.name, k.relative_key.name) for k in old_keys.key_blocks] if old_keys else []
    coords = [[v.co.copy() for v in k.data] for k in old_keys.key_blocks] if old_keys else [[v.co.copy() for v in obj.data.vertices]]
    results = []
    for positions in coords:
        temp = obj.copy()
        temp.data = obj.data.copy()
        bpy.context.scene.collection.objects.link(temp)
        temp.hide_set(False)
        if temp.data.shape_keys:
            temp.shape_key_clear()
        for vertex, co in zip(temp.data.vertices, positions):
            vertex.co = co
        bpy.context.view_layer.objects.active = temp
        for mod in list(temp.modifiers):
            if mod.type in {'ARMATURE', 'COLLISION'} or not mod.show_viewport:
                temp.modifiers.remove(mod)
            else:
                bpy.ops.object.modifier_apply(modifier=mod.name)
        results.append(temp.data)
        bpy.data.objects.remove(temp, do_unlink=True)
    topology = [tuple(p.vertices) for p in results[0].polygons]
    assert all([tuple(p.vertices) for p in m.polygons] == topology for m in results), obj.name
    obj.data = results[0]
    for mod in list(obj.modifiers):
        if mod.type != 'ARMATURE':
            obj.modifiers.remove(mod)
    for mesh, (name, _) in zip(results, settings):
        key = obj.shape_key_add(name=name, from_mix=False)
        for v, source in zip(key.data, mesh.vertices):
            v.co = source.co
    for name, relative in settings:
        obj.data.shape_keys.key_blocks[name].relative_key = obj.data.shape_keys.key_blocks[relative]
    # Preserve the clothing clearance driver. Blink is exclusively runtime-controlled.
    if obj.name == 'Clothes' and old_keys and old_keys.animation_data:
        for source in old_keys.animation_data.drivers:
            curve = obj.data.shape_keys.driver_add(source.data_path)
            curve.driver.type = source.driver.type
            curve.driver.expression = source.driver.expression
            for old in source.driver.variables:
                variable = curve.driver.variables.new()
                variable.name, variable.type = old.name, old.type
                for target, original in zip(variable.targets, old.targets):
                    for attribute in ('id', 'bone_target', 'data_path', 'transform_type', 'transform_space', 'rotation_mode'):
                        try:
                            setattr(target, attribute, getattr(original, attribute))
                        except (TypeError, AttributeError):
                            pass
    for mesh in results[1:]:
        bpy.data.meshes.remove(mesh)


for obj in meshes:
    bake_surface(obj)

# Split eyes without changing their shapes, materials or head-bone attachment.
eye = bpy.data.objects['Circle.001']
# These eye patches have no Hair_Height_Gradient attribute: Blender evaluates
# its factor as zero. Resolve the ramp into an explicit export-only material.
eye_colors = {}
for slot in eye.material_slots:
    original = slot.material
    ramps = [n for n in original.node_tree.nodes if n.type == 'VALTORGB']
    principled = next((n for n in original.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    color = tuple(ramps[0].color_ramp.evaluate(0)) if ramps else tuple(principled.inputs['Base Color'].default_value)
    material = bpy.data.materials.new('PlayerEye_' + original.name)
    material.diffuse_color = color
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Roughness'].default_value = .7
    slot.material = material
    eye_colors[material.name] = color
for sign, name in ((-1, 'EyeLeft'), (1, 'EyeRight')):
    indices = [v.index for v in eye.data.vertices if sign * (eye.matrix_world @ v.co).x > 0]
    mapping = {old: new for new, old in enumerate(indices)}
    polygons = [p for p in eye.data.polygons if all(i in mapping for i in p.vertices)]
    assert polygons and len(indices) * 2 == len(eye.data.vertices)
    center = sum((eye.data.vertices[i].co for i in indices), Vector()) / len(indices)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([eye.data.vertices[i].co-center for i in indices], [],
                     [[mapping[i] for i in p.vertices] for p in polygons])
    for material in eye.data.materials:
        mesh.materials.append(material)
    for polygon, source in zip(mesh.polygons, polygons):
        polygon.material_index = source.material_index
        polygon.use_smooth = source.use_smooth
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent, obj.parent_type, obj.parent_bone = eye.parent, eye.parent_type, eye.parent_bone
    obj.matrix_world = eye.matrix_world @ Matrix.Translation(center)
    for source in eye.data.shape_keys.key_blocks:
        key = obj.shape_key_add(name=source.name, from_mix=False)
        for vertex, index in zip(key.data, indices):
            vertex.co = source.data[index].co - center
    meshes.append(obj)
meshes.remove(eye)
eye.hide_set(True)

# Bone-parented unskinned blend-shape objects can acquire a different FBX bone
# axis correction than their parent. Export explicit rigid skinning instead.
for obj in meshes:
    if obj.name not in {'EyeLeft', 'EyeRight', 'Eyebrows', 'UpperLidLine'}:
        continue
    transform = rig.matrix_world.inverted() @ obj.matrix_world
    for key in obj.data.shape_keys.key_blocks:
        for vertex in key.data:
            vertex.co = transform @ vertex.co
    for vertex, basis in zip(obj.data.vertices, obj.data.shape_keys.key_blocks[0].data):
        vertex.co = basis.co
    obj.parent = rig
    obj.parent_type = 'OBJECT'
    obj.parent_bone = ''
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Identity(4)
    group = obj.vertex_groups.new(name='Head')
    group.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    modifier = obj.modifiers.new('Head Skin', 'ARMATURE')
    modifier.object = rig

bpy.ops.object.select_all(action='DESELECT')
for obj in [rig, *meshes]:
    obj.select_set(True)
bpy.context.view_layer.objects.active = rig
# Preview and duplicate action copies are not locomotion clips.
for action in list(bpy.data.actions):
    if 'Preview' in action.name or action.name.endswith('.001'):
        bpy.data.actions.remove(action)
report = dict(source=bpy.data.filepath, rig=rig.name,
              eye_colors=eye_colors,
              objects=[dict(name=o.name, vertices=len(o.data.vertices),
                            keys=[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []) for o in meshes],
              actions=[a.name for a in bpy.data.actions])
(destination.parent / 'export-report.json').write_text(json.dumps(report, indent=2))
bpy.ops.export_scene.fbx(filepath=str(destination), use_selection=True,
    object_types={'ARMATURE', 'MESH'}, use_mesh_modifiers=False, add_leaf_bones=False,
    bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0,
    axis_forward='-Z', axis_up='Y', path_mode='AUTO')
print('PLAYER_EXPORT_COMPLETE', str(destination))
