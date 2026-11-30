"""Independent Blender/GLB mesh and world-pose readback of retained CAD references."""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
from collections import Counter
from itertools import product

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCK=ROOT/'cad/stage3c/generated'
FENCE=ROOT/'cad/stage2c/generated/B0'
TOL=1e-6  # m
PIVOT=(-.54,0,.1)
STATES=((0,0),(0,70),(0,140),(90,0))
FENCE_FIRST='U01_Post_001'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def near(a,b):
    return all(math.isfinite(x) and math.isfinite(y) and abs(x-y)<=TOL for x,y in zip(a,b))


def frame_geometry(o):
    o.data.calc_loop_triangles()
    return [tuple(o.matrix_world@v.co) for v in o.data.vertices],[tuple(t.vertices) for t in o.data.loop_triangles]


def bounds(points):
    return [f(x[i] for x in points) for f in (min,max) for i in range(3)]


def canon(indices):
    j=indices.index(min(indices))
    return tuple(indices[j:]+indices[:j])


def against_transfer(points, triangles, expected, expected_triangles):
    # Merge positional duplicates from tessellation seam vertices and glTF
    # normal splits without requiring original vertex or face ordering.
    def key(p):
        return tuple(round(t/TOL) for t in p)
    canonical={}
    bucket={}
    for p in expected:
        k=key(p)
        if k not in canonical:
            canonical[k]=p
            bucket[k]=len(bucket)
        need(near(p,canonical[k]),'ambiguous CAD vertex')
    def remap(p):
        center=key(p)
        hits=[]
        for d in product((-1,0,1),repeat=3):
            k=tuple(a+b for a,b in zip(center,d))
            if k in canonical and near(p,canonical[k]):
                hits.append(bucket[k])
        need(len(hits)==1,'mesh vertex differs from CAD transfer')
        return hits[0]
    ids=[remap(p) for p in points]
    oracle=[remap(p) for p in expected]
    need(set(ids)==set(oracle),'CAD vertex set incomplete')
    actual=Counter(canon([ids[i] for i in face]) for face in triangles)
    wanted=Counter(canon([oracle[i] for i in face]) for face in expected_triangles)
    need(actual==wanted,'oriented triangle inventory differs from CAD transfer')
    return len(bucket),len(triangles)


def moved_vertex(raw, movement, a, b):
    x,y,z=raw
    if movement=='fixed':
        return raw
    px,py,_=PIVOT
    dx=x-px+(b/1000 if movement=='bolt' else 0)
    dy=y-py
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    return (px+c*dx-s*dy,py+s*dx+c*dy,z)


def open_kind(path):
    if path.suffix=='.blend':
        bpy.ops.wm.open_mainfile(filepath=str(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()


def check_gate(path, oracle, states):
    open_kind(path)
    objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    need(set(objects)==set(oracle),f'{path.name} lock mesh inventory')
    p=bpy.data.objects.get('GatePivot')
    slide=bpy.data.objects.get('BoltSlide')
    need(p and slide and p.type==slide.type=='EMPTY' and not p.parent and slide.parent==p,'retained gate hierarchy')
    need(near(p.location,PIVOT) and near(slide.location,(0,0,0)),'gate transform rest axes')
    for name,expect in oracle.items():
        parent=slide if expect['movement']=='bolt' else p if expect['movement']=='door' else None
        obj=objects[name]
        need(obj.parent==parent and obj.get('part_id')==name and obj.get('basis')=='D'
             and obj.get('movement')==expect['movement'],f'{name} metadata/hierarchy')
    for obj in (p,slide):
        obj.animation_data_clear()
        obj.rotation_mode='XYZ'
    measured=[]
    faults=[]
    for state in states:
        a,b=state['angle_deg'],state['bolt_mm']
        p.rotation_euler=(0,0,math.radians(a))
        slide.location=(b/1000,0,0)
        bpy.context.view_layer.update()
        nverts=ntris=0
        max_brep_bounds_error=0.
        for name,expect in oracle.items():
            points,triangles=frame_geometry(objects[name])
            targets=[moved_vertex(x,expect['movement'],a,b) for x in expect['vertices_m']]
            actual_bounds=bounds(points)
            need(near(actual_bounds,bounds(targets)),f'{name} mesh vs transferred bounds')
            # Analytic cylinders have exact OCCT extrema that the fixed mesh
            # rims do not necessarily sample. Never call those surfaces exact.
            deviation=max(abs(x-y/1000) for x,y in zip(actual_bounds,state['bounds_mm'][name]))
            limit=.000021 if name in {'GATE_Axis','GATE_Coupler_Lower','GATE_Coupler_Upper'} else TOL
            need(deviation<=limit,f'{name} CAD bounds vs retained tessellation {deviation}m')
            max_brep_bounds_error=max(max_brep_bounds_error,deviation)
            nv,nt=against_transfer(points,triangles,targets,expect['triangles'])
            nverts+=nv
            ntris+=nt
            if (a,b)==(0,0) and name=='GATE_Door':
                # Swap a single oriented triangle without changing any vertex/extent.
                bad=triangles[:]
                i,j,k=bad[0]
                bad[0]=(i,k,j)
                try:
                    against_transfer(points,bad,targets,expect['triangles'])
                except ValueError as e:
                    need('oriented triangle' in str(e),'unrelated gate topology rejection')
                    faults.append('same bounds reversed triangle rejected')
                else:
                    raise ValueError('mutated gate mesh accepted')
        measured.append({'angle_deg':a,'bolt_mm':b,'meshes':len(objects),'unique_vertices':nverts,'triangles':ntris,'max_analytic_bounds_error_m':max_brep_bounds_error})
    return {'states':measured,'negative':faults}


def check_fence(path, oracle, states, occupancy):
    open_kind(path)
    objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('U01_')}
    need(set(objects)==set(oracle),'PAL-U01 mesh inventory')
    for name,obj in objects.items():
        need(obj.get('basis')=='D' and obj.get('assembly_revision')=='B0' and obj.get('cad_eligibility')=='reference_only','fence source metadata')
        occupancy(obj,oracle[name])
        points,_=frame_geometry(obj)
        for side, offset in [('Left',-3.525),('Right',3.525)]:
            moved=[(x+offset,y,z) for x,y,z in points]
            for state in states:
                expected=state['bounds_mm'][f'FENCE_{side}_{name}']
                need(near(bounds(moved),[x/1000 for x in expected]),'fence instance offset vs BRep')
    try:
        occupancy(objects[FENCE_FIRST],oracle[FENCE_FIRST],fault=True)
    except ValueError as e:
        need('not match CAD corners' in str(e),'unrelated fence geometry rejection')
    else:
        raise ValueError('mutated fence mesh accepted')
    return {'part_count':len(objects),'instance_count':2,'negative':['unchanged extents deformed corner rejected']}


def glb_json(path):
    data=path.read_bytes()
    need(len(data)>=20 and struct.unpack_from('<III',data)==(0x46546c67,2,len(data)),'GLB header')
    n,kind=struct.unpack_from('<II',data,12)
    need(kind==0x4e4f534a and len(data)>=20+n,'GLB JSON chunk')
    return json.loads(data[20:20+n])


def source_raw_nodes(path, oracle):
    j=glb_json(path)
    ids={node.get('name'):i for i,node in enumerate(j['nodes'])}
    need(len(ids)==len(j['nodes']),'GLB duplicate node names')
    pivot,slide=ids['GatePivot'],ids['BoltSlide']
    need(near(j['nodes'][pivot]['translation'],(-.54,.1,0)) and
         near(j['nodes'][slide].get('translation',[0,0,0]),(0,0,0)),'raw glTF pivot/rest')
    nodes=j['nodes']
    need(set(nodes[slide]['children'])=={ids['GATE_Bolt']},'raw glTF bolt hierarchy')
    need(set(nodes[pivot]['children'])=={slide}|{ids[n] for n,r in oracle.items() if r['movement']=='door'},
         'raw glTF rotating set')
    return {'raw_pivot_m':nodes[pivot]['translation'],'motion_encoding':'CAD +Z positive → glTF +Y positive; bolt local +X; (x,z,-y)',
            'rotating_meshes':len(nodes[pivot]['children'])-1,'sliding_meshes':1}


def fence_occupancy(obj, cad, fault=False):
    import bmesh
    mesh=bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        for v in mesh.verts:
            v.co=obj.matrix_world@v.co
        bmesh.ops.remove_doubles(mesh,verts=list(mesh.verts),dist=TOL)
        need(all(e.is_manifold and e.is_contiguous for e in mesh.edges),'fence oriented manifold')
        if fault:
            min(mesh.verts,key=lambda v:tuple(v.co)).co.x+=.01
        assert cad['type']=='box'
        z0,z1=cad['bounds_m'][2],cad['bounds_m'][5]
        xy=cad['xy_corners_m']
        corners=[(x,y,z) for x,y in xy for z in (z0,z1)]
        points=[tuple(v.co) for v in mesh.verts]
        need(near(bounds(points),cad['bounds_m']),'fence bounds')
        need(len(points)==8 and all(sum(near(a,b) for b in points)==1 for a in corners),
             'mesh vertices do not match CAD corners')
        for face in mesh.faces:
            p=[tuple(v.co) for v in face.verts]
            need(any(max(t[i] for t in p)-min(t[i] for t in p)<=TOL for i in range(3)),
                 'fence face escaped source planes')
        need(math.isclose(mesh.calc_volume(signed=True),cad['volume_m3'],abs_tol=1e-10,rel_tol=1e-5),
             'fence signed occupied volume')
    finally:
        mesh.free()


def split_bin(path):
    raw=path.read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    size,kind=struct.unpack_from('<II',raw,20+n)
    need(kind==0x004e4942 and 28+n+size==len(raw),'invalid GLB BIN chunk')
    return raw[28+n:]


def check_derived(directory, reference):
    report={}
    source_bin=split_bin(LOCK/'assembly.glb')
    want_sha=hashlib.sha256((LOCK/'assembly.glb').read_bytes()).hexdigest()
    oracle=reference['lock']
    for key,state in zip(('unlocked','partial','locked','open'),reference['states']):
        path=directory/(key+'.glb')
        manifest=json.loads((directory/(key+'.json')).read_text())
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        need(manifest['source_glb_sha256']==want_sha and manifest['files']['glb']['sha256']==digest,
             'derived manifest source or bytes')
        need(manifest['basis']=='D' and manifest['cad_eligibility']=='reference_only'
             and manifest['observation_only'] is False,'derived classification')
        need(split_bin(path)==source_bin,'derived original mesh BIN changed')
        raw=glb_json(path)
        need('animations' not in raw and not any('children' in q for q in raw['nodes']),'derived view not finite')
        open_kind(path)
        objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
        part_bounds={part['glb_node']:part['bounds_m'] for part in manifest['parts']}
        need(set(objects)==set(oracle)==set(part_bounds) and len(manifest['parts'])==len(oracle),'derived inventory')
        max_bounds_error=0.
        for name,obj in objects.items():
            ref=oracle[name]
            targets=[moved_vertex(x,ref['movement'],state['angle_deg'],state['bolt_mm']) for x in ref['vertices_m']]
            points,triangles=frame_geometry(obj)
            need(not obj.parent,'derived leaf parent')
            against_transfer(points,triangles,targets,ref['triangles'])
            actual=bounds(points)
            e=max(abs(x-y) for x,y in zip(actual,part_bounds[name]))
            # Exported accessor bounds for rotated meshes may be conservative.
            # Four right-angle Wave 5 views cannot have that slack.
            need(e<=TOL,'derived manifest world bounds')
            max_bounds_error=max(max_bounds_error,e)
        report[key]={'sha256':digest,'meshes':len(objects),'max_manifest_bounds_error_m':max_bounds_error,
                     'source_bin_byte_identical':True,'angle_deg':state['angle_deg'],'bolt_mm':state['bolt_mm']}
    return report


def main(out, derived=None):
    reference=json.loads((out/'mesh-reference.json').read_text())
    need(tuple((s['angle_deg'],s['bolt_mm']) for s in reference['states'])==STATES,'fixed pose set')
    occupancy=fence_occupancy
    evidence={'Blender':bpy.app.version_string,'scope':'retained asset re-open; discrete world transforms; no continuous, structure or historical proof',
              'coordinate_remap':source_raw_nodes(LOCK/'assembly.glb',reference['lock']),
              'source_sha256':{},'lock':{},'fence':{}}
    for ext in ('blend','glb'):
        lock=LOCK/('assembly.'+ext)
        fence=FENCE/('assembly.'+ext)
        for p in (lock,fence):
            evidence['source_sha256'][str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
        evidence['lock'][ext]=check_gate(lock,reference['lock'],reference['states'])
        evidence['fence'][ext]=check_fence(fence,reference['fence'],reference['states'],occupancy)
    if derived is not None:
        evidence['derived']=check_derived(derived,reference)
    else:
        evidence['derived']='NOT_TESTED'
    with (out/'mesh-report.json').open('x',encoding='utf-8') as f:
        f.write(json.dumps(evidence,indent=2,allow_nan=False)+'\n')
    print('PASS Blender and GLB: two original formats, 23 lock meshes × 4 states each, 7 fence meshes × 2 placements, four mesh fault rejections')


if __name__=='__main__':
    arg=sys.argv[sys.argv.index('--')+1:]
    main(Path(arg[0]),Path(arg[1]) if len(arg)>1 else None)
