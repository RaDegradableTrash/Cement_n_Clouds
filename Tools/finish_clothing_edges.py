import bpy,bmesh
spec={
 'Wear_Inner':[('z',1.8),('x',1.72)], 'Wear_Trousers':[('z',.28),('z',1.96)],
 'Wear_ShortCoat':[('z',2.04),('x',1.48),('front',.24)],
 'Wear_Collar':[('z',3.15),('x',.67)], 'Wear_Cuffs':[('x',1.39),('x',1.63)],
 'Wear_Boots':[('z',.48)], 'Wear_BootRims':[('z',.35),('z',.50)], 'Wear_Soles':[('z',.03)]}
for name,cuts in spec.items():
    o=bpy.data.objects[name];bm=bmesh.new();bm.from_mesh(o.data);inv=o.matrix_world.inverted()
    for v in bm.verts:
        if not v.is_boundary:continue
        p=o.matrix_world@v.co
        candidates=[(axis,value) for axis,value in cuts if axis!='front' or p.y>-.68 and abs(p.x)<.45]
        axis,value=min(candidates,key=lambda a:abs((p.z if a[0]=='z' else abs(p.x))-a[1]))
        if axis=='z':p.z=value
        else:p.x=value*(1 if p.x>=0 else -1)
        v.co=inv@p
    bm.normal_update();bm.to_mesh(o.data);bm.free();o.data.update()
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
