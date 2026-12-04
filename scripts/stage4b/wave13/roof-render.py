"""Evidence diagrams from the untouched fixed CAD-derived Blender model."""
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
    s.cycles.samples=20
    s.cycles.use_denoising=False
    s.render.resolution_x=1150
    s.render.resolution_y=880
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.view_settings.view_transform='AgX'
    s.world=bpy.data.worlds.new('Workshop daylight')
    s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(.51,.58,.67,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.60
    return s

def aim(name,p,target):
    l=bpy.data.lights.new(name,'AREA')
    l.energy=1650 if name=='Key' else 1200;l.shape='DISK';l.size=7
    o=bpy.data.objects.new(name,l)
    bpy.context.scene.collection.objects.link(o)
    o.location=p;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

def shot(stem,name,p,target,size,mode='full'):
    s=scene(stem)
    for o in list(s.objects):
        if o.type!='MESH': continue
        if mode in ['exploded','roof'] and not o.name.startswith(('Roof','RidgePost','UpperGirder')): o.hide_render=True
        if mode=='exploded':
            if o.name.startswith('RoofRidge'): o.location.z+=1.30
            if o.name.startswith('RoofPurlin'):
                o.location.z+=1.04;o.location.x+=-.30 if o.name.endswith('_W') else .30
            if o.name.startswith(('RoofPost','RidgePost')): o.location.z+=.53
            if o.name.startswith('RoofBeam'): o.location.z+=.23
        if mode=='detail' and o.name not in ('RoofBeam_S','RoofPost_W_S','RidgePost_S','RoofPurlin_W','RoofRidge','UpperGirder_W'):
            o.hide_render=True
    if mode=='full':
        bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.13 if stem.endswith('-slope') else -.02))
        o=bpy.context.object;m=bpy.data.materials.new('Slate');m.use_nodes=True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.13,.17,.23,1)
        m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.91
        o.data.materials.append(m)
    c=bpy.data.cameras.new(name);c.type='ORTHO';c.ortho_scale=size
    cam=bpy.data.objects.new(name,c);s.collection.objects.link(cam)
    cam.location=p;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    s.camera=cam
    aim('Key',(-5,-5,10),(0,0,4.2));aim('Fill',(5,4,10),(0,0,4.5))
    s.render.filepath=str(dst/(name+'.png'))
    bpy.ops.render.render(write_still=True)

shot('roof-one','01-one-complete',(8,-11,9),(0,0,3.3),10.15)
shot('roof-two','02-two-complete',(9,-11,9),(0,1.05,3.3),10.4)
shot('roof-slope','03-slope120-complete',(8,-11,8),(0,0,3.2),10.15)
shot('roof-one','04-roof-exploded',(6,-8,9),(0,0,6.6),5.45,'exploded')
shot('roof-one','05-roof-seat-detail',(-2.3,-3.1,7.9),(-.55,-.96,6.15),3.2,'detail')
shot('study-r2','06-R2-inboard-purlins',(6,-8,8),(0,0,6.1),4.2,'roof')
shot('study-r3','07-R3-bracing-comparator',(6,-8,8),(0,0,6.1),4.2,'roof')
