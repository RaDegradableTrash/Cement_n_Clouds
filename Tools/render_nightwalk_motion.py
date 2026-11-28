import bpy
from pathlib import Path
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
r.animation_data.action=bpy.data.actions['ALL_Preview_Nightwalk']
s.frame_start=1;s.frame_end=int(r.animation_data.action.frame_range[1])
s.render.resolution_x=640;s.render.resolution_y=720
s.render.image_settings.media_type='VIDEO';s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='MEDIUM';s.render.filepath='C:/Users/Ragon/Voyage/Logs/Nightwalk_Motion.mp4'
bpy.ops.render.render(animation=True)
