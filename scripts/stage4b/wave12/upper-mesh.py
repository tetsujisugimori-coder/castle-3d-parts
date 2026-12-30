"""Export Wave 12 CAD tessellation through Blender and verify .blend and GLB readback."""
import importlib.util
import json
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
helper = Path(__file__).resolve().parents[1] / 'wave5/mesh.py'
spec = importlib.util.spec_from_file_location('wave5_mesh', helper)
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)

PALETTE = {
    'Post': (0.29, 0.135, 0.064, 1.0),
    'Beam': (0.47, 0.235, 0.104, 1.0),
    'Joist': (0.60, 0.326, 0.154, 1.0),
    'Floor': (0.68, 0.44, 0.23, 1.0),
    'Girder': (0.44, 0.183, 0.067, 1.0),
    'Pier': (0.35, 0.16, 0.083, 1.0),
    'UpperPost': (0.53, 0.27, 0.117, 1.0),
    'UpperBeam': (0.38, 0.15, 0.045, 1.0),
    'UpperGirder': (0.29, 0.10, 0.03, 1.0),
    'FloorDerived': (0.26, 0.44, 0.40, 1.0),
}

def verify(expected):
    objects = {obj.name:obj for obj in bpy.context.scene.objects if obj.type == 'MESH'}
    if set(objects) != set(expected):
        raise ValueError('CAD and Blender object names differ')
    for name, obj in objects.items():
        points, triangles = checks.frame_geometry(obj)
        member = expected[name]
        if not checks.near(checks.bounds(points),member['bounds_m']):
            raise ValueError(f'{name}: CAD metre bounds differ')
        checks.against_transfer(points,triangles,member['points_m'],member['triangles'])

def build(out, stem):
    expected = json.loads((out/(stem+'.mesh-transfer.json')).read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = {}
    for role, colour in PALETTE.items():
        mat = bpy.data.materials.new(role)
        mat.diffuse_color = colour
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = colour
        shader.inputs['Roughness'].default_value = .83
        materials[role] = mat
    for name, member in expected.items():
        geo = bpy.data.meshes.new(name)
        geo.from_pydata(member['points_m'],[],member['triangles'])
        geo.update()
        obj = bpy.data.objects.new(name,geo)
        bpy.context.scene.collection.objects.link(obj)
        role=name.split('_',1)[0]
        unique=len(set(tuple(v) for v in member['points_m']))
        if role=='Floor' and unique>8: role='FloorDerived'
        obj.data.materials.append(materials[role])
        obj['cad_eligibility'] = 'reference_only'
        obj['basis'] = 'D'
        obj['assembly_revision'] = 'D0'
    bpy.context.scene.unit_settings.system = 'METRIC'
    blend_path, glb_path = out/(stem+'.blend'), out/(stem+'.glb')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    verify(expected)
    bpy.ops.export_scene.gltf(filepath=str(glb_path),export_format='GLB',
                              export_yup=True,export_extras=True,export_animations=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    verify(expected)
    # Both values below must be rejected by the same registration-aware
    # readback used for normal geometry. Restore after each fault probe.
    faults=[]
    if stem=='upper-one':
        for delta, scale, key in [((.005,0,0),(1,1,1),'coordinate_offset_5mm'),
                                   ((0,0,0),(1000,1000,1000),'millimetres_as_metres'),
                                   ((0,0,0),(1,1.1,1),'shape_mismatch')]:
            member=bpy.data.objects['UpperPost_SW']
            original_location, original_scale=member.location.copy(),member.scale.copy()
            try:
                member.location=member.location+type(member.location)(delta)
                member.scale=tuple(a*b for a,b in zip(member.scale,scale))
                bpy.context.view_layer.update()
                try:
                    verify(expected)
                except ValueError:
                    faults.append(key)
                else:
                    raise RuntimeError(key+' escaped geometry verification')
            finally:
                member.location,member.scale=original_location,original_scale
                bpy.context.view_layer.update()
    report = {'rejected_faults':faults,'blender':bpy.app.version_string,'blend_members':len(expected),'glb_members':len(expected),
              'triangles':sum(len(value['triangles']) for value in expected.values()),
              'rigid_metres':'CAD metres reproduced after export and re-import'}
    print(json.dumps(report))
    (out/(stem+'.mesh-report.json')).write_text(json.dumps(report,indent=2)+'\n')

out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
for path in sorted(out.glob('*.mesh-transfer.json')):
    build(out,path.name.removesuffix('.mesh-transfer.json'))
