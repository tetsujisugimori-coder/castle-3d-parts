"""Orthographic illustrative views of the CAD-derived Blender meshes."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(exist_ok=True,parents=True)
def render(stem, label, target, offset, scale, detail=False, exploded=False, envelope=False):
    bpy.ops.wm.open_mainfile(filepath=str(src/(stem+'.blend')))
    s=bpy.context.scene
    if exploded:
        for o in s.objects:
            if o.name.startswith('Rafter_'): o.location.z+=.68
            elif o.name.startswith('EaveSeat_'): o.location.z+=.23
    if envelope:
        for sign in (1,-1):
            mesh=bpy.data.meshes.new('Reference plane; not roofing')
            mesh.from_pydata([(0,-1.09,6.725),(sign*1.59,-1.09,5.930),(sign*1.59,1.09,5.930),(0,1.09,6.725)], [],[(0,1,2,3)])
            o=bpy.data.objects.new(mesh.name,mesh);s.collection.objects.link(o)
            mat=bpy.data.materials.new('Reference roof plane');mat.diffuse_color=(.25,.36,.43,1);mesh.materials.append(mat)
    c=bpy.data.cameras.new('CAD section camera');o=bpy.data.objects.new('Camera',c);s.collection.objects.link(o)
    o.location=Vector(target)+Vector(offset)
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    c.type='ORTHO';c.ortho_scale=scale;s.camera=o
    s.render.engine='BLENDER_WORKBENCH'
    sh=s.display.shading;sh.light='STUDIO';sh.studiolight_rotate_z=.5;sh.color_type='MATERIAL'
    sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='WORLD'
    if s.world is None: s.world=bpy.data.worlds.new('Neutral backdrop')
    s.world.color=(.85,.864,.881)
    s.render.resolution_x=1200 if detail else 900;s.render.resolution_y=1000 if detail else 875
    s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
    s.render.filepath=str(out/(label+'.png'))
    bpy.ops.render.render(write_still=True)

for stem in ('eave-short','rafter-one','eave-long'):
    for orientation,offset in [('front',(0,-13,0)),('side',(13,0,0)),('upper',(7,-10,5.5))]:
        render(stem,stem+'-'+orientation,(0,0,3.37),offset,8.25)
render('rafter-two','rafter-two-full',(0,1.05,3.37),(9,-12,6.5),9.20,True)
render('rafter-slope','rafter-slope-full',(0,0,3.37),(8,-10,6),8.25,True)
render('rafter-one','rafter-one-exploded',(0,0,6.32),(5,-9,4.5),4.85,True,exploded=True)
render('rafter-one','rafter-ridge-detail',(0,0,6.45),(3,-5,2),2.60,True)
render('rafter-one','rafter-seat-detail',(1.06,-.37,6.01),(4,-7,1.6),1.45,True)
render('rafter-one','rafter-roof-envelope',(0,0,3.47),(7,-10,5.8),8.25,True,envelope=True)
