import bpy
r=bpy.data.objects['Voyage_Rig']
for b in r.data.bones:print(b.name,tuple(round(v,3) for v in b.head_local),tuple(round(v,3) for v in b.tail_local))
for o in bpy.data.objects:
 if o.type=='MESH':print('MESH',o.name,len(o.data.vertices),[(m.name,m.type) for m in o.modifiers])
