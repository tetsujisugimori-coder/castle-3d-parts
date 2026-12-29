"""Generate Blender and GLB from read-back CAD, verify materials and geometry."""
import importlib.util
import json
import struct
import sys
from pathlib import Path
import bpy
sys.dont_write_bytecode=True
S=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('helper', S/'wave5/mesh.py')
helper=importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
PALETTE={
 'structure':(.36,.20,.10,1),'floor':(.51,.32,.15,1),'roof':(.19,.092,.042,1),
 'board':(.38,.20,.104,1),'lime':(.70,.65,.53,1),'hybrid':(.56,.46,.34,1),
 'substrate':(.55,.30,.129,1),'gable':(.415,.219,.105,1),
 'opening':(.29,.13,.058,1),'brace':(.45,.21,.07,1), 'hybrid_vertex':(.9,.9,.9,1)
}
def role(n):
    if n.startswith('WallGable'): return 'wall-gable'
    if n.startswith('WallSubstrate'): return 'wall-substrate'
    if n.startswith('WallOpening'): return 'wall-opening'
    if n.startswith(('WallSkin','WallEave','WallBand')): return 'wall-finish'
    if n.startswith('Study'): return 'wall-study'
    return 'base'
def matname(n,stem,stand):
    key=stand.get(stem,role(n))
    if key=="wall-finish": return {"study-truewall":"lime","study-hybrid":"hybrid"}.get(stem,"board") if n.startswith("WallSkin") else "board"
    if key!='base': return key.replace('wall-','').replace('study','brace')
    if n.startswith(('RoofCap','CoverBoard','Verge','Deck','EaveSeat','Rafter_')): return 'roof'
    if n.startswith('Floor'): return 'floor'
    return 'structure'
def verify(expected):
    objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    if set(objects)!=set(expected):raise ValueError('node inventory mismatch')
    for n,row in expected.items():
        points,fs=helper.frame_geometry(objects[n])
        if not helper.near(helper.bounds(points),row['bounds_m']):raise ValueError(n+' bounds mismatch')
        helper.against_transfer(points,fs,row['points_m'],row['triangles'])
def glbjson(raw):
    size,kind=struct.unpack_from('<I4s',raw,12)
    if raw[:4]!=b'glTF' or kind!=b'JSON':raise ValueError('not GLB')
    return json.loads(raw[20:20+size])
def verify_mat(d, mats):
    for m in d['materials']:
        got=m.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1])
        ref=PALETTE[m['name']]
        if max(abs(x-y) for x,y in zip(got,ref))>1e-5:raise ValueError(m['name']+' expected color absent or whitened')
    for node in d['nodes']:
        if 'mesh' not in node:continue
        for p in d['meshes'][node['mesh']]['primitives']:
            if 'material' not in p or d['materials'][p['material']]['name']!=mats[node['name']]:
                raise ValueError(node['name']+' material mapping absent')
def color_samples(raw,d,accessor):
    a=d['accessors'][accessor]
    view=d['bufferViews'][a['bufferView']]
    number={'VEC3':3,'VEC4':4}[a['type']]
    fmt,k,den={5126:('f',4,1),5121:('B',1,255),5123:('H',2,65535)}[a['componentType']]
    json_size=struct.unpack_from('<I',raw,12)[0]
    start=28+json_size+view.get('byteOffset',0)+a.get('byteOffset',0)
    stride=view.get('byteStride',number*k)
    for i in range(a['count']):
        yield tuple(x/den for x in struct.unpack_from('<'+fmt*number,raw,start+i*stride)[:3])
def verify_hybrid(raw,d,expected):
    actual={}
    target={n for n in expected if n.startswith('WallSkin')}
    for node in d['nodes']:
        if node['name'] not in target:continue
        p=d['meshes'][node['mesh']]['primitives']
        if len(p)!=1:raise ValueError(node['name']+' must have exactly one primitive')
        a=p[0]['attributes']
        if 'COLOR_0' not in a:raise ValueError(node['name']+' missing COLOR_0')
        f=d['materials'][p[0]['material']]['pbrMetallicRoughness']['baseColorFactor']
        distinct=set()
        for cs in color_samples(raw,d,a['COLOR_0']):
            col=[x*y for x,y in zip(cs,f[:3])]
            labels=[q for q in ('hybrid','lime') if max(abs(x-y) for x,y in zip(col,PALETTE[q]))<.004]
            if len(labels)!=1:raise ValueError(node['name']+' invalid baked RGB')
            distinct.update(labels)
        if distinct!={'hybrid','lime'}:raise ValueError(node['name']+' both distinct colors required')
        actual[node['name']]=sorted(distinct)
    if set(actual)!=target:raise ValueError('missing hybrid wall node')
    return actual
def load(stem,out,expected,stand):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    mats={}
    for n,c in PALETTE.items():
        m=bpy.data.materials.new(n);m.diffuse_color=c;m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=c;p.inputs['Roughness'].default_value=.82
        mats[n]=m
    mapping={}
    for n,e in expected.items():
        m=bpy.data.meshes.new(n);m.from_pydata(e['points_m'],[],e['triangles']);m.update()
        o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
        label=matname(n,stem,stand)
        m.materials.append(mats[label]);mapping[n]=label
        o['basis']='D';o['assembly_revision']='W16-W1-B1';o['reference_only']=True;o['cad_eligibility']='reference_only'
        if stem=='study-hybrid':
            # This second named attribute is for exact comparison in Blender's
            # Workbench/Vertex display; GLB emits only the linked W16Hybrid color.
            vis=m.color_attributes.new(name='W16Viewport',type='FLOAT_COLOR',domain='CORNER')
            if n.startswith('WallSkin'):
                palette=mats['hybrid_vertex']; m.materials[0]=palette;mapping[n]='hybrid_vertex'
                attr=m.color_attributes.new(name='W16Hybrid',type='FLOAT_COLOR',domain='CORNER')
                if not hasattr(palette.node_tree.nodes.get('W16Hybrid'),'layer_name'):
                    nt=palette.node_tree; attr_node=nt.nodes.new('ShaderNodeVertexColor')
                    attr_node.name='W16Hybrid';attr_node.layer_name='W16Hybrid'
                    mult=nt.nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY'
                    mult.inputs[0].default_value=1
                    mult.inputs[2].default_value=PALETTE['hybrid_vertex']
                    nt.links.new(attr_node.outputs['Color'],mult.inputs[1])
                    nt.links.new(mult.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
                zz=e['bounds_m'][2]+.950
                for f in m.polygons:
                    v=(PALETTE['lime'] if abs(f.normal.z)<.001 and
                        all(m.vertices[i].co.z>=zz-1e-5 for i in f.vertices) and f.area>.01 else PALETTE['hybrid'])
                    for j in f.loop_indices:
                        attr.data[j].color=tuple(v[k]/PALETTE['hybrid_vertex'][k] for k in range(4))
                        vis.data[j].color=v
            else:
                for c in vis.data:c.color=PALETTE[label]
            m.color_attributes.active_color=vis
    b,g=out/(stem+'.blend'),out/(stem+'.glb')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(b),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(b));verify(expected)
    opts={}
    if stem=='study-hybrid':
        # Prepare the export copy only. Native .blend keeps the linked display
        # shader and Workbench palette. GLB writes one canonical COLOR_0;
        # Blender 4.3 does not infer the constant from this MixRGB graph.
        material=bpy.data.materials['hybrid_vertex']
        pin=material.node_tree.nodes.get('Principled BSDF').inputs['Base Color']
        for link in list(pin.links):material.node_tree.links.remove(link)
        pin.default_value=PALETTE['hybrid_vertex']
        for obj in bpy.context.scene.objects:
            if obj.type!='MESH':continue
            attr=obj.data.color_attributes
            if 'W16Viewport' in attr:attr.remove(attr['W16Viewport'])
            if 'W16Hybrid' in attr:attr.active_color=attr['W16Hybrid']
        opts={'export_vertex_color':'ACTIVE','export_all_vertex_colors':False}
    bpy.ops.export_scene.gltf(filepath=str(g),export_format='GLB',export_yup=True,export_extras=True,export_animations=False,**opts)
    raw=g.read_bytes()
    d=glbjson(raw)
    verify_mat(d,mapping)
    hybrid_colors=verify_hybrid(raw,d,expected) if stem=='study-hybrid' else {}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(g));verify(expected)
    faults=[]
    if stem=='study-hybrid':
        import copy
        for tag in ('missing_color_attribute','split_primitive'):
            q=copy.deepcopy(d)
            nd=next(n for n in q['nodes'] if n['name']=='WallSkin_E_1_L2')
            prim=q['meshes'][nd['mesh']]['primitives']
            if tag=='missing_color_attribute':prim[0]['attributes'].pop('COLOR_0')
            else:prim.append(copy.deepcopy(prim[0]))
            try:verify_hybrid(raw,q,expected)
            except ValueError:faults.append(tag)
            else:raise ValueError(tag+' escaped')
    if stem=='wall-one':
        import copy
        wall='WallSkin_E_1_L2'
        for tag in ('white_factor','missing_binding'):
            q=copy.deepcopy(d)
            n=next(n for n in q['nodes'] if n.get('name')==wall)
            p=q['meshes'][n['mesh']]['primitives'][0]
            if tag=='white_factor':q['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1]
            else:p.pop('material')
            try:verify_mat(q,mapping)
            except ValueError:faults.append(tag)
            else:raise ValueError(tag+' escaped')
        o=bpy.data.objects[wall]
        for tag,k,val in [('offset_5mm','location',.005),('scale_1000x','scale',1000),('size_110pct','scale',1.1)]:
            getattr(o,k).x=val;bpy.context.view_layer.update()
            try:verify(expected)
            except ValueError:faults.append(tag)
            else:raise ValueError(tag+' escaped')
            o.location.x=0;o.scale.x=1
        bpy.data.objects.remove(o,do_unlink=True)
        try:verify(expected)
        except ValueError:faults.append('missing_mesh')
        else:raise ValueError('missing mesh escaped')
    report={'blender':bpy.app.version_string,'blend_members':len(expected),'glb_members':len(expected),
        'triangles':sum(len(m['triangles']) for m in expected.values()),'glb_bytes':g.stat().st_size,
        'negative_checks':faults,'explicit_glb_color_checked':True}
    if hybrid_colors:report['hybrid_one_primitive_and_two_color_readback']=hybrid_colors
    (out/(stem+'.mesh-report.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(stem,report)
def main(out,stems=()):
    stand=json.loads((out/'standalone-roles.json').read_text())
    # Work over exact CAD-transfer files; none reconstructed procedurally here.
    for p in sorted(out.glob('*.mesh-transfer.json')):
        stem=p.name.removesuffix('.mesh-transfer.json')
        if not stems or stem in stems:load(stem,out,json.loads(p.read_text()),stand)
if __name__=='__main__':main(Path(sys.argv[sys.argv.index('--')+1]),sys.argv[sys.argv.index('--')+2:])
