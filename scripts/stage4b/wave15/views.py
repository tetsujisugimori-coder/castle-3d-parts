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
    sh=s.display.shading;sh.light='STUDIO';sh.studiolight_rotate_z=.5;sh.color_type='MATERIAL'
    sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='WORLD'
    if s.world is None:s.world=bpy.data.worlds.new('Neutral backdrop')
    s.world.color=(.84,.866,.884)
    s.render.resolution_x=1200 if detail else 930
    s.render.resolution_y=950 if detail else 910
    s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
    s.render.filepath=str(out/(label+'.png'))
    bpy.ops.render.render(write_still=True)

target=(0,0,3.55); oblique=(7,-10,5.5)
for stem,tag in (('cover-one','board'),('study-thatch','thatch'),('study-tile','tile')):
    render(stem,'material-'+tag,(0,0,3.65),oblique,8.95)
for stem,tag in (('cover-one','verge-150'),('study-verge-flush','verge-0'),('study-verge-wide','verge-432_5')):
    render(stem,tag,target,oblique,8.5)
render('cover-one','one-front',target,(0,-14,0),8.25)
render('cover-one','one-side',target,(14,0,0),8.25)
render('cover-two','two-full',(0,1.05,3.55),(7,-10,5.5),9.30)
render('cover-slope','slope-full',target,oblique,8.5)
render('cover-one','internal',target,oblique,8.5,hide=finishing)
render('study-exploded','roof-exploded',(0,0,6.95),(6,-10,5),4.7,True)
render('cover-one','ridge',(0,-1.03,6.77),(.6,-4,2),1.30,True)
render('cover-one','eave',(1.46,-.60,5.94),(3,-3,-.4),1.48,True)
render('cover-one','verge',(1.03,-1.23,6.31),(2,-4,.95),1.78,True)
