import bpy,math
from mathutils import Vector
exec(compile(open('Tools/render_clothing_review.py').read().split('for action,frame')[0],'setup','exec'))
for name,frame in [('NPC_HandOnChest_Hold',11),('NPC_CarryBoth_Hold',33),('NPC_WaveHello_Hold',40),('VOY_Idle',40)]:
 rig.animation_data.action=bpy.data.actions[name];scene.frame_set(frame)
 for view,loc in [('front',(0,12,4.5)),('side',(12,0,4.5)),('back',(4,-12,4.5))]:
  cam.location=loc;cam.rotation_euler=(Vector((0,-.65,2.8))-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath='C:/Users/Ragon/Voyage/Logs/Plush_'+name+'_'+view+'.png';bpy.ops.render.render(write_still=True)
