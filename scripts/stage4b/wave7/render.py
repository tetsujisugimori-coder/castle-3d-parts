"""Offline visual comparison of actual GLBs (not a geometry or collision test).

Run `blender -b --python render.py -- /new/output/directory`.
Uses a fixed orthographic camera and world scale across the two models.
"""
import json
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

R = Path(__file__).resolve().parents[3]
A = R / "assembly"
catalog = json.loads((A / "stage4b-wave7/catalog.json").read_text())
glb = {d["id"]: R / d["glb"] for d in catalog["definitions"]}
base = json.loads((A/"stage4b-wave2/example.json").read_text())
model = json.loads((A/"stage4b-wave7/example.json").read_text())
if "assembly" in model:
    model = model["assembly"]
dest = Path(sys.argv[sys.argv.index("--")+1])
dest.mkdir(exist_ok=False,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh_sources={}
for ident in sorted({p["definition_id"] for env in (base,model) for p in env["instances"]}):
    existing=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb[ident]))
    result=set(bpy.data.objects)-existing
    o,=[m for m in result if m.type == "MESH"]
    mesh=o.data.copy()
    mesh.transform(o.matrix_world)
    mesh_sources[ident] = mesh
    for imported in result:
        bpy.data.objects.remove(imported,do_unlink=True)
scene=bpy.context.scene
cam_data=bpy.data.cameras.new("Comparison camera")
cam=bpy.data.objects.new("Comparison camera",cam_data)
scene.collection.objects.link(cam)
scene.camera=cam
cam_data.type='ORTHO'
cam_data.ortho_scale=7.35
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=1000
scene.render.resolution_y=700
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
shade=scene.display.shading
shade.light='STUDIO'
shade.color_type='OBJECT'
shade.show_shadows=True
shade.show_cavity=True
shade.cavity_type='BOTH'
shade.background_type='WORLD'
world=bpy.data.worlds.new("Pale gray")
world.color=(.09,.11,.15)
scene.world=world
scene.view_settings.view_transform='Standard'
palette={
    'BOARD':(.55,.31,.15,1), 'RAIL':(.32,.17,.07,1), 'POST':(.40,.23,.11,1),
    'BEARING':(.17,.20,.25,1), 'PIVOT':(.17,.20,.25,1), 'FOOT':(.48,.50,.45,1),
    'BASE':(.36,.36,.33,1), 'LINTEL':(.33,.19,.08,1)}
poses=[('01-front-closed',(0,-1,0),(0,0)),('02-side-closed',(1,0,0),(0,0)),
       ('03-top-closed',(0,0,1),(0,0)),('04-iso-closed',(1,-1.75,1.05),(0,0)),
       ('05-iso-open-45',(1,-1.75,1.05),(45,45)),
       ('06-top-asymmetric',(0,0,1),(30,60)),('07-iso-open-90',(1,-1.75,1.05),(90,90))]
for label, saved, pivot in (("D1",base,2.0),("D4200",model,1.8)):
    objects={}
    for record in saved["instances"]:
        ident=record["definition_id"]
        n=record["id"]
        obj=bpy.data.objects.new(n,mesh_sources[ident])
        scene.collection.objects.link(obj)
        obj.color=palette[next(k for k in palette if k in ident)]
        if ident=='YAM-WEST-BOARD-4200':
            obj.color=(.70,.46,.23,1)
        objects[n]=(obj, Matrix.Translation(Vector(record["translation_m"])) @ Matrix.Rotation(record["yaw_quarters"]*pi/2,4,'Z'))
    for view,direction,ab in poses:
        at=Vector((0,.2,0 if direction[:2] == (0,0) else 1.52))
        cam.location=at+Vector(direction).normalized()*13
        cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
        for n,(obj,m) in objects.items():
            side=n[0]
            if n[2:3] in ("B", "R") or n[2:].startswith("pin-"):
                p=Vector((-pivot if side=='L' else pivot,.2,0))
                angle=ab[0] if side=='L' else -ab[1]
                obj.matrix_world=Matrix.Translation(p) @ Matrix.Rotation(angle*pi/180,4,'Z') @ Matrix.Translation(-p) @ m
            else:
                obj.matrix_world=m
        bpy.context.view_layer.update()
        for obj,_ in objects.values():
            for corner in obj.bound_box:
                p=world_to_camera_view(scene,cam,obj.matrix_world @ Vector(corner))
                if not (.02 <= p.x <= .98 and .02 <= p.y <= .98 and p.z > 0):
                    raise ValueError(f"{label}/{view}/{obj.name}: part clipped at {list(p)}")
        scene.render.filepath=str(dest/(view+'-'+label+'.png'))
        bpy.ops.render.render(write_still=True)
    for obj,m in objects.values():
        bpy.data.objects.remove(obj,do_unlink=True)
