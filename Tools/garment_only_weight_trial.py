"""Pose-preserving clothing weight/volume trial, never edits the rig."""
import bpy
from pathlib import Path
r=bpy.data.objects['Voyage_Rig'];s=bpy.context.scene
original_action=r.animation_data.action;original_frame=s.frame_current
def smooth(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
for o in [bpy.data.objects['Wear_LooseJacket'],bpy.data.objects['Wear_TShirt']]:
    for m in o.modifiers:
        if m.type=='ARMATURE':m.use_deform_preserve_volume=True
    for v in o.data.vertices:
        p=v.co;ax=abs(p.x);side='R' if p.x>0 else 'L'
        # Keep the lower armpit on the torso; transition through the shoulder cap.
        gate=smooth(2.40,2.90,p.z)
        gate=gate+(1-gate)*smooth(.90,1.12,ax)
        aw=smooth(.47,.93,ax)*gate
        # Broader elbow sharing, with a wrist region following the forearm.
        fw=smooth(.94,1.54,ax)
        ch=smooth(2.28,2.70,p.z);hp=1-smooth(1.95,2.24,p.z)
        weights={'Chest':(1-aw)*ch,'Spine':(1-aw)*(1-ch)*(1-hp),'Hips':(1-aw)*(1-ch)*hp,'UpperArm.'+side:aw*(1-fw),'Forearm.'+side:aw*fw}
        for g in list(v.groups):o.vertex_groups[g.group].remove([v.index])
        for name,w in weights.items():
            if w>1e-7:
                g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name);g.add([v.index],w,'REPLACE')
r.animation_data.action=original_action;s.frame_set(original_frame)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/Ragon/Documents/Blender/VoyageLullaby_GarmentWeightTrial.blend')
source=Path('Tools/render_clothing_review.py').read_text().replace("/Logs/'+action", "/Logs/WeightTrial_'+action")
exec(compile(source,'review','exec'))
