"""Read-only rig/action baseline. Run in a fresh Blender process per file."""
import bpy, hashlib, json, sys, struct
from pathlib import Path

out = Path(sys.argv[sys.argv.index('--') + 1])
def digest(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, separators=(',', ':'), default=list).encode()).hexdigest()
def props(obj):
    result = {}
    for p in obj.bl_rna.properties:
        if p.identifier == 'rna_type' or p.type in {'POINTER', 'COLLECTION'}: continue
        try:
            v = getattr(obj, p.identifier)
            if p.is_array: v = list(v)
            if isinstance(v, set): v = sorted(v)
            result[p.identifier] = v
        except Exception: pass
    return result
def settings(obj):
    result=props(obj)
    for p in obj.bl_rna.properties:
        if p.identifier=='rna_type' or p.type!='POINTER': continue
        value=getattr(obj,p.identifier,None)
        if value is not None and isinstance(value,bpy.types.ID):
            result[p.identifier]={'type':value.bl_rna.identifier,'name':value.name_full}
    return result
rig = bpy.data.objects['Voyage_Rig']; scene = bpy.context.scene
report = {'source': bpy.data.filepath, 'file_sha256': hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(), 'bones': {}, 'actions': {}, 'samples': {}, 'scene': {'fps':scene.render.fps, 'fps_base':scene.render.fps_base, 'start':scene.frame_start,'end':scene.frame_end,'markers':[(m.name,m.frame) for m in scene.timeline_markers]}}
report['schema']=2
report['protected_meshes']={}
for obj in bpy.data.objects:
    if obj.type!='MESH' or obj.name.startswith('Wear_'): continue
    mesh=obj.data
    record={'vertices':[tuple(v.co) for v in mesh.vertices],
            'faces':[(tuple(p.vertices),p.material_index,p.use_smooth) for p in mesh.polygons],
            'groups':[g.name for g in obj.vertex_groups],
            'weights':[[(g.group,g.weight) for g in v.groups] for v in mesh.vertices],
            'modifiers':[settings(m) for m in obj.modifiers],
            'parent':obj.parent.name if obj.parent else None,
            'matrix_basis':[list(row) for row in obj.matrix_basis],
            'matrix_parent_inverse':[list(row) for row in obj.matrix_parent_inverse],
            'shape_keys':{k.name:[tuple(p.co) for p in k.data] for k in mesh.shape_keys.key_blocks} if mesh.shape_keys else {}}
    report['protected_meshes'][obj.name]=digest(record)
report['rig_object']={'matrix_basis':[list(row) for row in rig.matrix_basis],
                      'matrix_parent_inverse':[list(row) for row in rig.matrix_parent_inverse],
                      'parent':rig.parent.name if rig.parent else None,
                      'constraints':[settings(c) for c in rig.constraints]}
for b in rig.data.bones:
    report['bones'][b.name] = {'parent': b.parent.name if b.parent else None, 'head':list(b.head_local), 'tail':list(b.tail_local), 'matrix':[list(v) for v in b.matrix_local], 'settings':props(b), 'pose_settings':props(rig.pose.bones[b.name]), 'constraints':[settings(c) for c in rig.pose.bones[b.name].constraints]}
for action in bpy.data.actions:
    channels=[]
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    channels.append({'layer':layer.name,'slot':bag.slot_handle,'curve':props(fc),'keys':[props(k) for k in fc.keyframe_points],'samples':[props(k) for k in fc.sampled_points],'modifiers':[props(m) for m in fc.modifiers]})
    report['actions'][action.name]={'hash':digest(channels),'channels':len(channels),'range':list(action.frame_range)}
# Skip mesh evaluation only in this disposable process; never save it.
for obj in bpy.data.objects:
    if obj.type=='MESH':
        for mod in obj.modifiers: mod.show_viewport=False
rig.data.pose_position='POSE'
for action in bpy.data.actions:
    rig.animation_data.action=action
    hashes={b.name:hashlib.sha256() for b in rig.pose.bones}
    count=0
    for frame in range(int(action.frame_range[0]),int(action.frame_range[1])+1):
        scene.frame_set(frame)
        for bone in rig.pose.bones:
            hashes[bone.name].update(struct.pack('<16d',*(v for row in bone.matrix for v in row)))
        count+=1
    report['samples'][action.name]={'frames':count,'bones':{k:v.hexdigest() for k,v in hashes.items()}}
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2,default=list),encoding='utf-8')
print('BASELINE',out,'bones',len(report['bones']),'actions',len(report['actions']),'frames',sum(x['frames'] for x in report['samples'].values()),flush=True)
