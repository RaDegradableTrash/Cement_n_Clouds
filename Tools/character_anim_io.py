import bpy
from mathutils import Vector, Quaternion
r = bpy.data.objects['Voyage_Rig']
s = bpy.context.scene
bones = list(r.pose.bones)
def read():
    return {b.name:(b.location.copy(),b.rotation_quaternion.copy(),b.scale.copy()) for b in bones}
def put(p):
    for b in bones:
        b.rotation_mode='QUATERNION'; b.location,b.rotation_quaternion,b.scale=p[b.name]
def sample(a,f):
    r.animation_data.action=a;s.frame_set(f);return read()
def clone(p):return {n:tuple(v.copy() for v in values) for n,values in p.items()}
def axis(p,n,v,degrees):
    import math
    loc,q,scale=p[n]
    local=r.data.bones[n].matrix_local.to_quaternion().inverted() @ Vector(v)
    p[n]=(loc,Quaternion(local,math.radians(degrees)) @ q,scale)
def blend(a,b,t):return {n:(a[n][0].lerp(b[n][0],t),a[n][1].slerp(b[n][1],t),a[n][2].lerp(b[n][2],t)) for n in a}
def tween(a,b,count):return [blend(a,b,(i/(count-1))**2*(3-2*i/(count-1))) for i in range(count)]
def bake(name,poses):
    old=bpy.data.actions.get(name)
    if old:bpy.data.actions.remove(old)
    a=bpy.data.actions.new(name);a.use_fake_user=True;r.animation_data.action=a
    for f,p in enumerate(poses,1):
        put(p)
        for b in bones:
            for prop in ('location','rotation_quaternion','scale'):b.keyframe_insert(prop,frame=f,group=b.name)
    for layer in a.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:k.interpolation='LINEAR'
    return a
