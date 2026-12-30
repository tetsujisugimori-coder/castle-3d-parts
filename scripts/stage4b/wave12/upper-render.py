"""Render existing fixed Blender assets, without editing them."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

src,dst=(Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:])
dst.mkdir(exist_ok=True,parents=True)

def scene(stem):
    bpy.ops.wm.open_mainfile(filepath=str(src/(stem+'.blend')))
    s=bpy.context.scene
    s.render.engine='CYCLES'
    s.cycles.samples=24
    s.cycles.use_denoising=False
    s.render.resolution_x=1200
    s.render.resolution_y=940
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.view_settings.view_transform='AgX'
    s.world=bpy.data.worlds.new('Workshop daylight')
    s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(.39,.49,.63,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.55
    return s

def aim(name,p,target):
    l=bpy.data.lights.new(name,'AREA')
    l.energy=1100 if name=='Key' else 450
    l.shape='DISK'; l.size=6
    o=bpy.data.objects.new(name,l)
    bpy.context.scene.collection.objects.link(o)
    o.location=p
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

def shot(stem,name,p,target,size,mode=None):
    s=scene(stem)
    for o in list(s.objects):
        if o.type!='MESH': continue
        if mode=='upper' and not o.name.startswith('Upper'):
            o.hide_render=True
        elif mode=='explode':
            if o.name.startswith('UpperGirder'):
                o.location.z+=1.22
                o.location.x+=-.15 if o.name.endswith('_W') else .15
            elif o.name.startswith('UpperBeam'): o.location.z+=.80
            elif o.name.startswith('UpperPost'): o.location.z+=.38
            elif o.name.startswith('Floor'): o.location.z+=.14
        elif mode=='joint':
            if o.name not in ('UpperPost_SW','Floor_01','Beam_S','Post_SW','Joist_W'):
                o.hide_render=True
            elif o.name=='UpperPost_SW':
                o.location.z+=.105
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.135 if stem.endswith('-slope') else -.035))
    ground=bpy.context.object
    mat=bpy.data.materials.new('Slate surface');mat.use_nodes=True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.135,.178,.226,1)
    mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
    ground.data.materials.append(mat)
    c=bpy.data.cameras.new(name); c.type='ORTHO'; c.ortho_scale=size
    camera=bpy.data.objects.new(name,c); s.collection.objects.link(camera)
    camera.location=p; camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    s.camera=camera
    aim('Key',(-5,-4,9),(0,0,3.2));aim('Fill',(4,5,7),(0,0,3.5))
    s.render.filepath=str(dst/(name+'.png'))
    bpy.ops.render.render(write_still=True)

shot('upper-two','01-two-bay-complete',(8,-11,9),(0,1.05,2.90),9.75)
shot('upper-one','02-upper-frame-only',(6,-8,8),(0,0,4.58),5.18,'upper')
shot('upper-one','03-one-bay-exploded',(7,-10,9),(0,0,3.50),10.00,'explode')
shot('upper-one','04-direct-post-floor-joint',(-3.3,-3.1,5.65),(-1.015,-1.08,3.28),.82,'joint')
shot('upper-slope','05-120mm-support-difference',(7,-9,8),(0,0,2.86),9.25)
