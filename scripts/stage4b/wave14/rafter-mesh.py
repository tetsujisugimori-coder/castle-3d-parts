"""Blender export and coordinate/tessellation readback for Wave 14."""
import importlib.util
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
spec=importlib.util.spec_from_file_location('wave5_mesh', Path(__file__).resolve().parents[1]/'wave5/mesh.py')
helper=importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)

def verify(expected):
    objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    if set(objects)!=set(expected): raise ValueError('object inventory mismatch')
    for n,e in expected.items():
        points,triangles=helper.frame_geometry(objects[n])
        if not helper.near(helper.bounds(points),e['bounds_m']): raise ValueError(n+' bounds mismatch')
        helper.against_transfer(points,triangles,e['points_m'],e['triangles'])

def output(out,stem):
    expected=json.loads((out/(stem+'.mesh-transfer.json')).read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    mats={}
    for name,c in {'inherited':(.39,.20,.094,1),'floor':(.57,.38,.20,1),'upper':(.53,.27,.108,1),
                   'roofbeam':(.49,.21,.069,1),'roofpost':(.67,.38,.131,1),
                   'rafter':(.76,.40,.137,1),'seat':(.62,.26,.082,1),'roofrail':(.33,.12,.027,1),'brace':(.36,.32,.157,1)}.items():
        m=bpy.data.materials.new(name);m.diffuse_color=c;m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=c;p.inputs['Roughness'].default_value=.82
        mats[name]=m
    for n,e in expected.items():
        m=bpy.data.meshes.new(n);m.from_pydata(e['points_m'],[],e['triangles']);m.update()
        o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
        role=('rafter' if n.startswith('Rafter_') else 'seat' if n.startswith(('EaveSeat_','EaveBlock_')) else 'floor' if n.startswith('Floor') else 'roofbeam' if n.startswith('RoofBeam')
         else 'roofpost' if n.startswith(('RoofPost','RidgePost'))
         else 'brace' if n.startswith('RoofBrace') else 'roofrail' if n.startswith('Roof')
         else 'upper' if n.startswith('Upper') else 'inherited')
        m.materials.append(mats[role])
        o['cad_eligibility']='reference_only';o['basis']='D';o['assembly_revision']='R2'
    b,g=out/(stem+'.blend'),out/(stem+'.glb')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(b),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(b))
    verify(expected)
    bpy.ops.export_scene.gltf(filepath=str(g),export_format='GLB',export_yup=True,export_extras=True,export_animations=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(g))
    verify(expected)
    faults=[]
    if stem=='rafter-one':
        o=bpy.data.objects['Rafter_E_02']
        for mode,value in [('offset_5mm',.005),('scale_1000x',1000),('size_110pct',1.1)]:
            if mode=='offset_5mm': o.location.x=value
            else: o.scale.x=value
            bpy.context.view_layer.update()
            try: verify(expected)
            except ValueError: faults.append(mode)
            else: raise ValueError(mode+' not rejected')
            o.location.x=0;o.scale.x=1;bpy.context.view_layer.update()
        bpy.data.objects.remove(o,do_unlink=True)
        try: verify(expected)
        except ValueError: faults.append('missing_mesh')
        else: raise ValueError('missing mesh not rejected')
    d={'blender':bpy.app.version_string,'blend_members':len(expected),'glb_members':len(expected),
       'triangles':sum(len(e['triangles']) for e in expected.values()),'negative_checks':faults}
    (out/(stem+'.mesh-report.json')).write_text(json.dumps(d,indent=2)+'\n')
    print(stem,d)

if __name__=='__main__':
    out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    for p in sorted(out.glob('*.mesh-transfer.json')): output(out,p.name.removesuffix('.mesh-transfer.json'))
