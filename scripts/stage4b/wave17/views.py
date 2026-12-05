"""Fixed orthographic views built from the verified native-CAD/Blender assets."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
src,out=map(Path,sys.argv[sys.argv.index('--')+1:]);out.mkdir(parents=True,exist_ok=True)
def render(stem, name, vector, target=(0,0,3.25), scale=8.2, hide=()):
    bpy.ops.wm.open_mainfile(filepath=str(src/(stem+'.blend')))
    s=bpy.context.scene
    for o in s.objects:
        if o.name.startswith(hide):o.hide_render=True
    c=bpy.data.cameras.new('CAD evidence');o=bpy.data.objects.new('camera',c);s.collection.objects.link(o)
    o.location=Vector(target)+Vector(vector);o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    c.type='ORTHO';c.ortho_scale=scale;s.camera=o
    s.render.engine='BLENDER_WORKBENCH'
    h=s.display.shading;h.light='STUDIO';h.color_type='MATERIAL';h.show_shadows=True
    h.show_cavity=True;h.cavity_type='BOTH';h.background_type='WORLD'
    if s.world is None:s.world=bpy.data.worlds.new('neutral')
    s.world.color=(.77,.82,.84)
    s.render.resolution_x=1080;s.render.resolution_y=880;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
for tag,vector in [('south',(0,-11,0)),('north',(0,11,0)),('east',(11,0,0)),('west',(-11,0,0)),('oblique',(7,-9,5))]:
    render('ladder-one','whole-'+tag,vector)
hide=('Wall','Cover','Deck','Verge','RoofCap')
for s in ('ladder-one','study-minimal','study-steep','study-stair'):
    render(s,'comparison-'+s,(7,-9,4),hide=hide)
render('study-section','section-route',(12,-2,0),(.35,.32,2.48),5.5)
render('study-section','section-route-full',(11,-5,1),(.35,.32,2.47),7.05)
render('study-exploded','exploded',(7,-8,5),(.4,.4,1.75),5.1)
render('ladder-kit-one','mounting-detail',(-4,5,3),(.48,.55,3.12),1.65)
render('ladder-two','two-bay',(7,-9,5),(0,1,3.4),9.1,hide)
render('ladder-slope','step-120',(7,-9,5),(0,0,3.25),8.5,hide)
