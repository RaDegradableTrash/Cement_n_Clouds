import bpy,math
from mathutils import Vector
r=bpy.data.objects['Voyage_Rig'];r.animation_data.action=bpy.data.actions['NPC_HandOnChest_Hold'];bpy.context.scene.frame_set(30)
u=r.pose.bones['UpperArm.R'];f=r.pose.bones['Forearm.R'];a=u.head;b=u.tail;c=f.tail+(f.tail-f.head).normalized()*.075
for t in [i/8 for i in range(9)]:
 d=2*((b-a)*(1-t)+(c-b)*t)+Vector((.25*math.pi*math.cos(math.pi*t),0,0));dd=2*(c-2*b+a)+Vector((-.25*math.pi**2*math.sin(math.pi*t),0,0));R=d.length**3/max(1e-9,d.cross(dd).length);print(t,R)
