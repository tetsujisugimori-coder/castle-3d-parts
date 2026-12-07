import bpy,json,sys,math
from mathutils import Vector
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
def mat(name,rgb):
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1); return m
for name in ('fixed','stack','two','four'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    mats={prefix:mat(prefix,c) for prefix,c in [('Floor',(.33,.36,.38)),('Support',(.80,.48,.22)),('Deck',(.24,.46,.60)),('Panel',(.21,.36,.52)),('SeatMarker',(.63,.25,.22))]}
    for row in json.loads((root/(name+'.mesh.json')).read_text()):
        mesh=bpy.data.meshes.new(row['label'])
        mesh.from_pydata([[x/1000 for x in v] for v in row['vert']],[],row['face'])
        mesh.update()
        o=bpy.data.objects.new(row['label'],mesh); scene.collection.objects.link(o)
        o.data.materials.append(mats[row['label'].split()[0]])
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(root/(name+'.glb')),export_format='GLB',use_selection=True)
    # Verify export re-import by object and face count before producing screenshots.
    old=list(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(root/(name+'.glb')))
    new=[obj for obj in scene.objects if obj not in old]
    assert len(new)==len(old)
    assert sorted(len(x.data.polygons) for x in old)==sorted(len(x.data.polygons) for x in new)
    for o in new: bpy.data.objects.remove(o,do_unlink=True)
    scene.world=bpy.data.worlds.new('Grey backdrop')
    scene.world.color=(.22,.22,.22)
    def look(o,pos,target):
        o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    for pos,power,size in [((.08,-.07,.1),1.3,.1),((-.06,.06,.065),.8,.07)]:
        li=bpy.data.lights.new('Area','AREA');li.energy=power;li.shape='DISK';li.size=size
        l=bpy.data.objects.new('Area',li); scene.collection.objects.link(l);look(l,pos,(0,0,.02))
    camera=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));scene.collection.objects.link(camera);scene.camera=camera
    look(camera,(.10,-.15,.085),(0,0,.024));camera.data.type='ORTHO';camera.data.ortho_scale=.103
    scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=False
    scene.render.resolution_x=900;scene.render.resolution_y=600;scene.render.resolution_percentage=100
    scene.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    if name=='four':
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'four.blend'))
        # Section-like projection: side-on sight line without cutting the CAD object.
        look(camera,(.03,-.155,.024),(0,0,.024));camera.data.ortho_scale=.091
        scene.render.filepath=str(root/'four-front.png');bpy.ops.render.render(write_still=True)
