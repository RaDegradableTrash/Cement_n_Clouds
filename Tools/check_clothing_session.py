import bpy,hashlib,json
def digest(value):return hashlib.sha256(repr(value).encode()).hexdigest()
def snapshot():
 result={}
 for o in bpy.data.objects:
  if o.type=='MESH':result['mesh:'+o.name]=digest([tuple(v.co) for v in o.data.vertices])
  if o.type=='ARMATURE':result['rig:'+o.name]=digest([(b.name,tuple(b.head_local),tuple(b.tail_local),tuple(tuple(row) for row in b.matrix_local)) for b in o.data.bones])
 for a in bpy.data.actions:
  result['action:'+a.name]=digest([(fc.data_path,fc.array_index,[(tuple(k.co),k.interpolation) for k in fc.keyframe_points]) for layer in a.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves])
 return result
before=snapshot()
bpy.ops.wm.open_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_UserSessionBeforeBlockClothes.blend')
after=snapshot();changes=[k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)]
print('SESSION_DATA_CHANGES',changes)
json.dump(changes,open('Logs/BlockSessionChanges.json','w'))
