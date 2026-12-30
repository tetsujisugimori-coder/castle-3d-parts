"""Reopen retained Blender and GLB assets; check occupied mesh surfaces against CAD."""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy

ROOT=Path(__file__).resolve().parents[3]
TOL=1e-6  # metre; numeric comparison only


def require(value, problem):
    if not value:
        raise ValueError(problem)


def occupancy(obj, cad, fault=False):
    mesh=bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        for vertex in mesh.verts:
            vertex.co=obj.matrix_world @ vertex.co
        bmesh.ops.remove_doubles(mesh,verts=list(mesh.verts),dist=TOL)
        require(len(mesh.verts)>0 and all(e.is_manifold and e.is_contiguous for e in mesh.edges),'mesh surface is not a closed oriented manifold')
        if fault:
            # Move one corner inward but do not shift any axis extrema.
            point=min(mesh.verts,key=lambda v:tuple(v.co))
            point.co.x+=.01
        pts=[tuple(v.co) for v in mesh.verts]
        bounds=[f(v[i] for v in pts) for f in (min,max) for i in range(3)]
        require(max(abs(a-b) for a,b in zip(bounds,cad['bounds_m']))<=TOL,'mesh placement or bounds differ')
        vol=mesh.calc_volume(signed=True)
        require(math.isfinite(vol) and vol>0,'non-positive mesh volume')
        z0,z1=cad['bounds_m'][2],cad['bounds_m'][5]
        if cad['type']=='box':
            corners=[(x,y,z) for x,y in cad['xy_corners_m'] for z in (z0,z1)]
            close=lambda a,b: max(abs(x-y) for x,y in zip(a,b))<=TOL
            require(len(pts)==8 and all(sum(close(a,b) for b in pts)==1 for a in corners),'mesh vertices do not match CAD corners')
            # Every triangle (or polygon) stays on one rectangular face.
            xy=cad['xy_corners_m']
            center=[sum(p[k] for p in xy)/4 for k in range(2)]
            order=sorted(xy,key=lambda p:math.atan2(p[1]-center[1],p[0]-center[0]))
            planes=[(a,b) for a,b in zip(order,order[1:]+order[:1])]
            def on_side(points,a,b):
                dx,dy=b[0]-a[0],b[1]-a[1]
                return all(abs(dx*(py-a[1])-dy*(px-a[0]))<=TOL*math.hypot(dx,dy) for px,py,_ in points)
            for face in mesh.faces:
                points=[tuple(v.co) for v in face.verts]
                require(any(all(abs(p[2]-z)<=TOL for p in points) for z in (z0,z1))
                        or any(on_side(points,a,b) for a,b in planes),'mesh is not on CAD boundary planes')
            require(math.isclose(vol,cad['volume_m3'],rel_tol=1e-5,abs_tol=1e-10),'box volume does not match CAD')
        else:
            cx,cy=cad['xy_m']
            r=cad['radius_m']
            require(cad['type']=='vertical-cylinder','unsupported CAD reference surface')
            require(all(abs(math.hypot(x-cx,y-cy)-r)<=TOL and min(abs(z-z0),abs(z-z1))<=TOL for x,y,z in pts),'cylinder rim does not match CAD')
            require(math.isclose(vol,cad['volume_m3'],rel_tol=.003),'tessellated cylinder volume exceeds 0.3% deviation from CAD')
        return len(pts),len(mesh.faces),vol
    finally:
        mesh.free()


def check_scene(cad,key,kind):
    bpy.context.view_layer.update()
    objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    require(set(objects)==set(cad),f'{key} {kind} mesh inventory differs')
    revision='B0' if key=='fence' else 'GATE-SIMPLE-01/'+key
    for name,obj in objects.items():
        require(obj.get('basis')=='D' and obj.get('cad_eligibility')=='reference_only' and obj.get('assembly_revision')==revision,f'{key} {kind} {name} identity differs')
        occupancy(obj,cad[name])
    target='U01_Post_001' if key=='fence' else 'GATE_Door'
    if target not in objects: raise ValueError(f'missing {target}')
    # Closed door is axis-aligned, so this negative must preserve all six extrema.
    if key in ('fence','B0'):
        try:
            occupancy(objects[target],cad[target],fault=True)
        except ValueError as e:
            require('not match CAD corners' in str(e),'expected same-bounds geometry failure, got '+str(e))
        else:
            raise ValueError('same-bounds mesh corruption accepted')
    print('PASS',key,kind,len(objects),'CAD-linked meshes')


oracle=Path(sys.argv[sys.argv.index('--')+1])
for key,cad in json.loads(oracle.read_text()).items():
    base=ROOT/('cad/stage2c/generated/B0' if key=='fence' else 'cad/stage3a/generated/'+key)
    bpy.ops.wm.open_mainfile(filepath=str(base/'assembly.blend'))
    check_scene(cad,key,'Blender')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(base/'assembly.glb'))
    check_scene(cad,key,'GLB')
print('Blender',bpy.app.version_string)
