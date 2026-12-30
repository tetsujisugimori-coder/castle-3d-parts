"""Verify four fixed Wave 5 reference states from existing CAD, never save source."""
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import sys

sys.path.append('/usr/lib/freecad/lib')
import FreeCAD as App
import Part

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCK = ROOT / 'cad/stage3c/generated'
FENCE = ROOT / 'cad/stage2c/generated/B0'
sys.path.insert(0, str(ROOT / 'cad/stage3c'))
from state import load_document, transition, validate_document
from check import check as retained_check
sys.path.insert(0, str(HERE.parent / 'wave4'))
from native import same_solid, box, open_asset, geom, reject

STATES = ((0, 0), (0, 70), (0, 140), (90, 0))
POS = 1e-6  # mm; numerical comparison only
CONTACT = 1e-5  # mm; identical to Stage 3-C distance threshold
VOLUME = 1e-4  # mm³; identical to Stage 3-C overlap threshold
AREA = 1e-4  # mm²
PIVOT = (-540, 0, 100)
FENCE_IDS = {f'U01_Post_{i:03}' for i in range(1, 6)} | {'U01_Rail_001','U01_Rail_002'}


def require(condition, note):
    if not condition:
        raise ValueError(note)


def close(a, b, tol=POS):
    return math.isfinite(a) and math.isfinite(b) and abs(a-b) <= tol


def interval(a, b):
    return [min(a, b), max(a, b)]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def new_json(p, value):
    with p.open('x', encoding='utf-8') as f:
        f.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def copy_parts(doc):
    return {o.Name:o.Shape.copy() for o in doc.Objects if 'PartID' in o.PropertiesList}


def check_step(path, models):
    remaining = list(Part.read(str(path)).Solids)
    require(len(remaining)==len(models), f'{path.name}: STEP part count')
    for name, shape in models.items():
        hits = [i for i,item in enumerate(remaining) if same_solid(shape,item)]
        require(len(hits)==1, f'{path.name}: FCStd/STEP occupied shape differs for {name}')
        del remaining[hits[0]]
    return len(models)


def moved(origin, angle, bolt, motion):
    s = origin.copy()
    if motion == 'bolt':
        s.translate(App.Vector(bolt,0,0))
    if motion != 'fixed' and angle:
        s.rotate(App.Vector(*PIVOT), App.Vector(0,0,1), angle)
    return s


def assembly_parts(fence, gate, offsets=(-3525,3525)):
    parts = {**gate}
    for side, offset in zip(('Left','Right'), offsets):
        for name, src in fence.items():
            out = src.copy()
            out.translate(App.Vector(offset,0,0))
            parts[f'FENCE_{side}_{name}'] = out
    parts['GROUND'] = Part.makeBox(12000,12000,10,App.Vector(-6000,-6000,-10))
    return parts


def measure(a, b):
    aa, bb = box(a),box(b)
    disjoint = any(aa[i]>bb[i+3] or bb[i]>aa[i+3] for i in range(3))
    d = a.distToShape(b)[0]
    v = 0. if disjoint else a.common(b).Volume
    require(all(math.isfinite(x) and x>=0 for x in (d,v)),'invalid distance/volume')
    return d,v


def anchor(parts, side):
    rail=parts[f'FENCE_{side}_U01_Rail_002']; connector=parts[f'GATE_Connector_{side}']
    d,v=measure(rail,connector)
    require(d<=CONTACT and v<=VOLUME, f'{side} rail anchor not aligned')
    area=sum(f.common(g).Area for f in rail.Faces for g in connector.Faces)
    require(close(area,8316,AREA), f'{side} rail anchor contact area {area}')
    post=parts[f'FENCE_{side}_U01_Post_{"005" if side=="Left" else "001"}']
    dp,vp=measure(post,connector)
    ap=sum(f.common(g).Area for f in post.Faces for g in connector.Faces)
    require(dp<=CONTACT and vp<=VOLUME and ap<=AREA,f'{side} connector end post contact differs')
    return {'rail_distance_mm':d,'rail_face_contact_mm2':area,'rail_overlap_mm3':v,
            'post_distance_mm':dp,'post_face_contact_mm2':ap,'post_overlap_mm3':vp}


def old_pairs(retained, angle, offset):
    # Stage 3-C maintains separate static and moving-pair evidence. For a
    # slide, replace only the pair rows sampled at the corresponding offset.
    old = {}
    for row in retained['fixed_pairs']+retained['samples'][angle]['pairs']:
        key=tuple(sorted((row['a'],row['b'])))
        require(key not in old,'duplicate old base pair')
        old[key]=row
    if offset:
        for row in retained['bolt_samples'][offset]['pairs']:
            key=tuple(sorted((row['a'],row['b'])))
            require(key in old and 'GATE_Bolt' in key,'unexpected old bolt pair')
            old[key]=row
    return old


def sample(parts, old):
    require(len(parts)==38,'38-part sample including ground required')
    rows = []
    for a,b in combinations(sorted(parts),2):
        d,v=measure(parts[a],parts[b])
        require(v<=VOLUME,f'overlap {a} {b}: {v} mm3')
        pred=old[(a,b)]
        require(close(d, pred['distance_m']*1000,CONTACT)
                and close(v, pred['overlap_mm3'],VOLUME)
                and ('TOUCHING' if d<CONTACT else 'CLEAR')==pred['contact'],
                f'Stage3C observed pair differs {a} {b}: {d}mm {v}mm3')
        rows.append({'a':a,'b':b,'distance_mm':d,'overlap_mm3':v,'contact':pred['contact']})
    require(len(rows)==len(old)==703,'pair inventory')
    return rows


def vxyz(v):
    return [v.x,v.y,v.z]


def vertex_boundary(shape, m):
    return Part.Vertex(App.Vector(*(1000*x for x in m))).distToShape(shape)[0]


def validate_transfer(shape, vertices, triangles):
    # In OCCT a point inside the solid can have distance zero. Use only
    # boundary faces for the vertex check; test a small rounding margin.
    boundary=Part.Compound(shape.Faces)
    pos_error=max(vertex_boundary(boundary,p) for p in vertices)
    require(pos_error<=1e-4, f'transfer vertex escaped boundary: {pos_error}mm')
    relative=abs(abs(sum(
        App.Vector(*vertices[a]).dot(App.Vector(*vertices[b]).cross(App.Vector(*vertices[c])))
        for a,b,c in triangles)/6)-shape.Volume/1e9)/(shape.Volume/1e9)
    require(relative <= .01,f'tessellation relative volume error {relative}')
    return pos_error,relative


def main(out):
    out = Path(out)
    require(out.is_dir(),'choose an existing dedicated output directory')
    book = json.loads((LOCK/'manifest.json').read_text())
    prior = retained_check()
    retained = json.loads((LOCK/'collision.json').read_text())
    gate_doc = load_document(LOCK/'assembly.FCStd','Wave5Lock')
    knobs = gate_doc.getObject('LockMechanism')
    try:
        validate_document(gate_doc)
        p=gate_doc.getObject('Mechanism')
        require([getattr(p,'Pivot'+axis).Value for axis in 'XYZ']==list(PIVOT),'CAD pivot changed')
        require((knobs.BoltLength.Value,knobs.BoltWidth.Value,knobs.BoltHeight.Value,knobs.GuideGap.Value)==(900,20,40,1),'retained bolt dimensions changed')
        transition(gate_doc,0,0)
        base=copy_parts(gate_doc)
        lock_step=check_step(LOCK/'assembly.step',base)
        all_fence=open_asset('cad/stage2c/generated/B0')
        f_doc=App.openDocument(str(FENCE/'unit.FCStd'))
        try:
            fence=copy_parts(f_doc)
        finally:
            App.closeDocument(f_doc.Name)
        require(set(fence)==FENCE_IDS and all(same_solid(s,all_fence[n]) for n,s in fence.items()),'PAL-U01 inventory or occupied shape')
        fence_step=check_step(FENCE/'unit.step',fence)
        motion={row['id']:row['motion'] for row in book['parts']}
        require(set(base)==set(motion),'lock part inventory')
        transfer=json.loads((LOCK/'mesh-transfer.json').read_text())['objects']
        transfer={x['id']:x for x in transfer}
        require(set(transfer)==set(base),'lock tessellation inventory')
        report={'FreeCAD':App.Version(),'coordinates':'right-handed Z-up in mm',
            'limits':{'continuous':'UNKNOWN','structural_safety':'NOT_TESTED','historical_authenticity':'UNKNOWN','new_assets_produced':False},
            'source_readback':{'lock_FCStd_STEP_solids':lock_step,'PAL_U01_FCStd_STEP_solids':fence_step,
            'retained_stg3c_validation':prior,'lock_tessellation':{}},'states':[], 'negative':[]}
        for n,s in base.items():
            t=transfer[n]
            require(t['motion']==motion[n],f'{n} movement metadata')
            e,v=validate_transfer(s,t['vertices_m'],t['faces'])
            report['source_readback']['lock_tessellation'][n]={'max_vertex_boundary_mm':e,'relative_volume_error':v}
        refs={'lock':{n:{'movement':motion[n],'vertices_m':transfer[n]['vertices_m'],
                        'triangles':transfer[n]['faces']} for n in base},
              'fence':{n:{**geom(s),'bounds_m':[x/1000 for x in box(s)],'volume_m3':s.Volume/1e9} for n,s in fence.items()},
              'states':[]}
        fields=('assembly.FCStd','assembly.step','assembly.blend','assembly.glb')
        paths=[LOCK/x for x in fields+('manifest.json','collision.json','mesh-transfer.json')]
        paths += [FENCE/x for x in fields+('unit.FCStd','unit.step','link-manifest.json')]
        paths += [ROOT/'cad/stage3c'/f for f in ('state.py','spec.json','check.py')]
        hashes={str(p.relative_to(ROOT)):sha(p) for p in paths}
        for angle,bolt in STATES:
            transition(gate_doc,angle,bolt/1000)
            gate=copy_parts(gate_doc)
            for n,actual in gate.items():
                require(same_solid(actual,moved(base[n],angle,bolt,motion[n])),f'{n} CAD occupied shape unexpected')
            parts=assembly_parts(fence,gate)
            anchors={side:anchor(parts,side) for side in ('Left','Right')}
            receiver=box(gate['GATE_BoltReceiver']);bolt_bbox=box(gate['GATE_Bolt'])
            distance,penetration=measure(gate['GATE_Bolt'],gate['GATE_BoltReceiver'])
            insertion=0. if angle else max(0.,min(bolt_bbox[3],receiver[3])-receiver[0])
            axial_gap=receiver[0]-bolt_bbox[3] if not angle else None
            expected={0:(0,100),70:(0,30),140:(40,-40)}
            if not angle:
                require(close(insertion,expected[bolt][0]) and close(axial_gap,expected[bolt][1]),'bolt engagement')
            for role,pos in (('Left',-3525),('Right',3525)):
                require(all(close(box(parts[f'FENCE_{role}_{name}'])[0],box(s)[0]+pos) for name,s in fence.items()),'incorrect fence offset')
            rows=sample(parts, old_pairs(retained,angle,bolt))
            refs['states'].append({'angle_deg':angle,'bolt_mm':bolt,'bounds_mm':{n:box(s) for n,s in parts.items() if n!='GROUND'}})
            report['states'].append({'angle_deg':angle,'bolt_mm':bolt,'anchor':anchors,
                'receiver':{'axial_engagement_mm':insertion,'signed_axial_gap_mm':axial_gap,
                            'nearest_3d_mm':distance,'overlap_mm3':penetration},
                'observed_pair_count':len(rows),'pair_parity_stage3c':'PASS','rows':rows})
        for angle,bolt,why in ((90,70,'INTERLOCK'),(45,140,'INTERLOCK'),(0,141,'RANGE'),(0,-1,'RANGE'),(91,0,'RANGE'),(float('nan'),0,'NONFINITE')):
            prev=(p.Angle.Value,knobs.BoltPosition.Value)
            report['negative'].append(reject(f'invalid pose {angle}°/{bolt}mm',why,lambda:transition(gate_doc,angle,bolt/1000)))
            require(prev==(p.Angle.Value,knobs.BoltPosition.Value),'failed input changed CAD state')
        transition(gate_doc,0,0)
        report['negative'].append(reject('left fence shifted 1 mm away','anchor',lambda:anchor(assembly_parts(fence,copy_parts(gate_doc),(-3526,3525)),'Left')))
        altered=base['GATE_Bolt'].copy()
        altered.translate(App.Vector(0,30,0))
        d,v=measure(altered,base['GATE_BoltGuide_Right'])
        require(v>VOLUME,'wrong bolt axis collision not detected')
        report['negative'].append({'control':'bolt shifted laterally 30 mm','overlap_mm3':v,'rejected':'positive occupied overlap'})
        require(hashes=={str(p.relative_to(ROOT)):sha(p) for p in paths},'source changed')
        report['source_hashes']=hashes
        new_json(out/'mesh-reference.json',refs)
        new_json(out/'native-report.json',report)
        print(f'PASS native: {lock_step}+{fence_step} STEP solids, {sum(x["observed_pair_count"] for x in report["states"])} pairs, {len(report["negative"])} negatives')
    finally:
        App.closeDocument(gate_doc.Name)


if __name__=='__main__':
    main(sys.argv[1])
