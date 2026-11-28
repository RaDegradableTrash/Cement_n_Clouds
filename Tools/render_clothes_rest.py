import bpy
exec(compile(open('Tools/render_clothing_review.py').read().split('for action,frame')[0],'render','exec'))
rig.data.pose_position='REST';scene.render.filepath='C:/Users/Ragon/Voyage/Logs/ClothesRest.png';bpy.ops.render.render(write_still=True)
