import bpy, json
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
def curves(a):
    return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves]
result={'rig':rig.name,'fps':bpy.context.scene.render.fps,'bones':[{'name':b.name,'head':list(b.head_local),'tail':list(b.tail_local)} for b in rig.data.bones],
 'actions':[{'name':a.name,'range':list(a.frame_range),'curves':len(curves(a))} for a in bpy.data.actions],
 'objects':[{'name':o.name,'type':o.type,'scale':list(o.scale),'dimensions':list(o.dimensions)} for o in bpy.data.objects]}
with open('C:/Users/Ragon/Voyage/Logs/BlenderCharacter.json','w') as f: json.dump(result,f,indent=2)
