"""Comparison, sections and evidence stills from the generated Blender/CAD assets."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(exist_ok=True,parents=True)
finishing=('Deck_', 'CoverBoards_', 'RoofCap','Verge_')
def render(stem,label,target,offset,scale,detail=False,hide=(),cull=None):
    bpy.ops.wm.open_mainfile(filepath=str(src/(stem+'.blend')))
    s=bpy.context.scene
    for o in s.objects:
        if o.type!='MESH':continue
        if o.name.startswith(hide): o.hide_render=True
        if cull is not None and not cull(o):o.hide_render=True
    c=bpy.data.cameras.new('Verified CAD camera')
    o=bpy.data.objects.new('CAD orthographic',c);s.collection.objects.link(o)
    o.location=Vector(target)+Vector(offset)
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    c.type='ORTHO'; c.ortho_scale=scale;s.camera=o
    s.render.engine='BLENDER_WORKBENCH'
    sh=s.display.shading;sh.light='STUDIO';sh.studiolight_rotate_z=.5;sh.color_type='VERTEX' if stem=='study-hybrid' else 'MATERIAL'
    sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='WORLD'
    if s.world is None:s.world=bpy.data.worlds.new('Neutral backdrop')
    s.world.color=(.84,.866,.884)
    s.render.resolution_x=1200 if detail else 930
    s.render.resolution_y=950 if detail else 910
    s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
    s.render.filepath=str(out/(label+'.png'))
    bpy.ops.render.render(write_still=True)


target=(0,0,3.4); oblique=(8,-12,6)
common=(target,oblique,8.65)
for stem,n in [('wall-one','w1-board'),('study-truewall','w2-truewall'),('study-hybrid','w3-hybrid'),
               ('study-opening-minimal','opening-minimal'),('study-opening-shift','opening-shift')]:
    render(stem,n,*common)
for stem,n in [('wall-one','whole-oblique'),('wall-two','two-bay'),('wall-slope','step-120')]:
    render(stem,n,(0,1.05 if n=='two-bay' else 0,3.4),oblique,9.35 if n=='two-bay' else 8.65)
for v,offset in [('front',(0,-14,0)),('back',(0,14,0)),('east',(14,0,0)),('west',(-14,0,0))]:
    render('wall-one','whole-'+v,target,offset,8.4)
render('wall-one','structure-no-skin',*common,hide=finishing+('Wall',))
render('study-wall-exploded','wall-layers-exploded',target,oblique,8,True)
render('wall-one','gable-detail',(0,-1.1,6.28),(3,-9,1.9),3.45,True,hide=finishing)
render('wall-one','opening-detail',(1.12,0,4.5),(5,1,.75),2.30,True)
render('wall-one','door-detail',(0,-1.14,1.03),(1,-5,.3),2.75,True)
for s in ('wall-one','study-through-post','study-brace','study-nuki'):
    render(s,'support-'+s,(0,0,3.8),(10,-7,3),7.95,True,hide=('WallSkin','WallEave','WallGable')+finishing)
