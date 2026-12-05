"""Blender headless transfer from FCStd read-back triangles and matching GLB."""
import copy,importlib.util,json,sys
from pathlib import Path
import bpy
here=Path(__file__).resolve().parent
source=importlib.util.spec_from_file_location('w16_mesh',here.parent/'wave16/mesh.py')
w=importlib.util.module_from_spec(source);source.loader.exec_module(w)
out=Path(sys.argv[sys.argv.index('--')+1])
stems=sys.argv[sys.argv.index('--')+2:]
w.PALETTE.update(access=(.46,.245,.091,1),opening=(.62,.37,.16,1),human=(.104,.45,.41,1))
def mat(n,stem):
    if n.startswith('Human'): return 'human'
    if n.startswith(('Ladder','OpeningTie')): return 'access'
    if n.startswith('OpeningFloor'): return 'opening'
    return w.matname(n,stem,{})
def extras(d):
    for n in d['nodes']:
        if 'mesh' not in n: continue
        if n.get('extras',{}).get('assembly_revision')!='W17-A83':raise ValueError('invalid revision '+n['name'])
for p in sorted(out.glob('*.mesh-transfer.json')):
    stem=p.name.removesuffix('.mesh-transfer.json')
    if stems and stem not in stems:continue
    expected=json.loads(p.read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    mats={};mapping={}
    for n,e in expected.items():
        mesh=bpy.data.meshes.new(n);mesh.from_pydata(e['points_m'],[],e['triangles']);mesh.update()
        o=bpy.data.objects.new(n,mesh);bpy.context.scene.collection.objects.link(o)
        label=mat(n,stem)
        if label not in mats:
            m=bpy.data.materials.new(label);c=w.PALETTE[label];m.diffuse_color=c;m.use_nodes=True
            shader=m.node_tree.nodes.get('Principled BSDF');shader.inputs['Base Color'].default_value=c
            shader.inputs['Roughness'].default_value=.82;mats[label]=m
        mesh.materials.append(mats[label]);mapping[n]=label
        o['basis']='D';o['assembly_revision']='W17-A83';o['reference_only']=True;o['cad_eligibility']='reference_only'
    b,g=out/(stem+'.blend'),out/(stem+'.glb')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(b),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(b));w.verify(expected)
    assert all(o['assembly_revision']=='W17-A83' for o in bpy.context.scene.objects if o.type=='MESH')
    bpy.ops.export_scene.gltf(filepath=str(g),export_format='GLB',export_yup=True,export_extras=True,export_animations=False)
    d=w.glbjson(g.read_bytes());w.verify_mat(d,mapping);extras(d)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(g));w.verify(expected)
    negative=[]
    if stem=='ladder-one':
        for tag in ('missing_binding','white_factor','wrong_revision','shift_5mm'):
            try:
                if tag=='shift_5mm':
                    bpy.data.objects['LadderStileA'].location.x+=.005;bpy.context.view_layer.update()
                    w.verify(expected)
                else:
                    q=copy.deepcopy(d)
                    node=next(x for x in q['nodes'] if x.get('name')=='LadderStileA')
                    prim=q['meshes'][node['mesh']]['primitives'][0]
                    if tag=='missing_binding':prim.pop('material')
                    if tag=='white_factor':q['materials'][prim['material']]['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1]
                    if tag=='wrong_revision':node['extras']['assembly_revision']='W16-W1-B1'
                    w.verify_mat(q,mapping);extras(q)
            except ValueError:negative.append(tag)
            else:raise ValueError(tag+' escaped')
    report={'blender':bpy.app.version_string,'blend_members':len(expected),'glb_members':len(expected),
        'triangles':sum(len(m['triangles']) for m in expected.values()),'glb_bytes':g.stat().st_size,
        'negative_checks':negative,'explicit_glb_color_checked':True,'revision':'W17-A83'}
    (out/(stem+'.mesh-report.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(stem,report,flush=True)
