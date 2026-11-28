import bpy,json
r=bpy.data.objects['Voyage_Rig'];r.data.pose_position='REST';bpy.context.view_layer.update()
o=bpy.data.objects['Plane.001'];mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
vs=[o.matrix_world@v.co for v in mesh.vertices]
report={'bounds':[[min(v[i] for v in vs),max(v[i] for v in vs)] for i in range(3)],'slices':{}}
for z in [.1,.4,.8,1.2,1.7,2,2.3,2.6,2.9,3.1,3.3]:
    section=[v for v in vs if abs(v.z-z)<.08]
    if section:report['slices'][z]=[[min(v[i] for v in section),max(v[i] for v in section)] for i in range(3)]
with open('C:/Users/Ragon/Voyage/Logs/BodyRest.json','w') as f:json.dump(report,f,indent=2)
