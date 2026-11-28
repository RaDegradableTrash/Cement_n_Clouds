import bpy
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
r.animation_data.action=bpy.data.actions['ALL_Preview_Nightwalk'];s.frame_start=1;s.frame_end=int(r.animation_data.action.frame_range[1]);s.frame_set(1)
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_perspective='CAMERA'
   area.spaces.active.overlay.show_overlays=False
   area.spaces.active.shading.color_type='MATERIAL'
   area.spaces.active.shading.show_specular_highlight=False
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Nightwalk.blend')
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_Rigged.blend',copy=True)
