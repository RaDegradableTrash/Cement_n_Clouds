import sys
sys.path.insert(0,'C:/Users/Ragon/Voyage/Tools')
from character_anim_io import *
for source,dest in [('Idle','Walk'),('Walk','Run'),('Run','Walk')]:
    name='VOY_'+source+'To'+dest
    a=bpy.data.actions.get(name)
    if a:
        count=int(a.frame_range[1]);start=sample(bpy.data.actions['VOY_'+source],1);end=sample(bpy.data.actions['VOY_'+dest],1)
        bake(name,tween(start,end,count))
r.animation_data.action=bpy.data.actions['VOY_Run'];s.frame_start=1;s.frame_end=25;s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend')
exec(compile(open('C:/Users/Ragon/Voyage/Tools/export_character_full.py').read(),'export_character_full.py','exec'))