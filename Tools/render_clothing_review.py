import bpy, math
from mathutils import Vector
scene=bpy.context.scene;rig=bpy.data.objects['Voyage_Rig']
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.single_color=(.48,.62,.72)
scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
scene.display.shading.background_type='WORLD';scene.world.color=(.13,.13,.13)
cam=bpy.data.objects['Camera'];scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=7.5
cam.location=(9,11,5.5);cam.rotation_euler=(Vector((0,-.65,2.8))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=700;scene.render.resolution_y=800;scene.render.resolution_percentage=100
for action,frame in [('VOY_Idle',1),('VOY_Run',7),('VOY_JumpRise_LeadL',6),('NPC_WaveHello_Hold',8)]:
    rig.animation_data.action=bpy.data.actions[action];scene.frame_set(frame)
    scene.render.filepath='C:/Users/Ragon/Voyage/Logs/'+action+'.png'
    bpy.ops.render.render(write_still=True)

