"""Stage one: less folded, outward arms and restrained vertical breathing.
Run on BeforeFullRevision20261010.blend; keeps meshes and existing actions.
"""
import bpy, math, json
from mathutils import Vector, Quaternion

r = bpy.data.objects['Voyage_Rig']
s = bpy.context.scene
bones = list(r.pose.bones)
if r.get('full_revision_stage1'):
    raise RuntimeError('Use the BeforeFullRevision20261010 baseline')

def read():
    return {b.name: (b.location.copy(), b.rotation_quaternion.copy(), b.scale.copy()) for b in bones}

def put(p):
    for b in bones:
        b.rotation_mode = 'QUATERNION'
        b.location, b.rotation_quaternion, b.scale = p[b.name]

def sample(a, f):
    r.animation_data.action = a
    s.frame_set(f)
    return read()

def blend(a, b, t):
    return {n: (a[n][0].lerp(b[n][0], t), a[n][1].slerp(b[n][1], t), a[n][2].lerp(b[n][2], t)) for n in a}

def bake(name, poses):
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    a = bpy.data.actions.new(name)
    a.use_fake_user = True
    r.animation_data.action = a
    for f, p in enumerate(poses, 1):
        put(p)
        for b in bones:
            for prop in ('location', 'rotation_quaternion', 'scale'):
                b.keyframe_insert(prop, frame=f, group=b.name)
    for layer in a.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def aim(name, direction):
    b = r.pose.bones[name]
    matrix = b.matrix.copy()
    position = matrix.translation.copy()
    matrix = (b.tail-b.head).normalized().rotation_difference(direction.normalized()).to_matrix().to_4x4() @ matrix
    matrix.translation = position
    b.matrix = matrix
    bpy.context.view_layer.update()

data = {a.name: [sample(a, f) for f in range(1, int(a.frame_range[1])+1)]
        for a in list(bpy.data.actions) if 'Preview' not in a.name}
metrics = {}
for name, poses in list(data.items()):
    if name.startswith('PHASE_'): continue
    angles = []
    for i, p in enumerate(poses):
        phase = i / max(1, len(poses)-1) * math.tau
        loc, rot, scale = p['Chest']
        # Bone-local Y follows the torso's vertical axis. No lateral inflation.
        p['Chest'] = (loc, rot, Vector((1, 1 + .006*math.sin(phase), 1)))
        if name in ('VOY_Walk', 'VOY_Run'):
            r.animation_data.action = None
            put(p)
            bpy.context.view_layer.update()
            for side, sign, offset in [('L', -1, 0), ('R', 1, math.pi)]:
                ph = phase + offset
                angle = math.radians((-15 if name == 'VOY_Run' else -8) + (48 if name == 'VOY_Run' else 40)*math.cos(ph))
                upper = Vector((sign*.34, math.sin(angle), -math.cos(angle))).normalized()
                # Bend in the forward plane, with an exact 30..60 degree flexion.
                axis = upper.cross(Vector((0, 1, 0))).normalized()
                bend = 45 + 15*math.sin(ph-.4)
                fore = Quaternion(axis, math.radians(bend)) @ upper
                aim('UpperArm.'+side, upper)
                aim('Forearm.'+side, fore)
                angles.append(math.degrees(upper.angle(fore)))
            posed = read()
            for side in ('L', 'R'):
                for prefix in ('UpperArm.', 'Forearm.'):
                    p[prefix+side] = posed[prefix+side]
    if angles: metrics[name] = {'elbow_flexion_min': min(angles), 'elbow_flexion_max': max(angles)}
    bake(name, poses)

for name, old in list(data.items()):
    if not name.startswith('PHASE_'): continue
    _, gait, frame, _, target = name.split('_')
    start, end = data['VOY_'+gait][int(frame)], old[-1]
    if target in ('Walk', 'Run'):
        end = data['VOY_'+target][round(int(frame)/(len(data['VOY_'+gait])-1)*(len(data['VOY_'+target])-1))]
    poses = [blend(start, end, (i/(len(old)-1))**2*(3-2*i/(len(old)-1))) for i in range(len(old))]
    data[name] = poses
    bake(name, poses)

r['full_revision_stage1'] = True
r.animation_data.action = bpy.data.actions['VOY_Run']
s.frame_start, s.frame_end = 1, 25
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
with open('C:/Users/Ragon/Voyage/Logs/CharacterStage1.json', 'w') as f: json.dump(metrics, f, indent=2)
print('CHARACTER STAGE ONE SAVED')
