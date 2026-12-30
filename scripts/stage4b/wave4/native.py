"""Offscreen FreeCAD/OCCT readback and finite-position observation, not solid safety."""
import json
import math
import sys
from itertools import combinations
from pathlib import Path

import FreeCAD as App
import Part

ROOT = Path(__file__).resolve().parents[3]
POS_TOL = 1e-6  # mm
VOL_TOL = 1e-3  # mm³; numerical threshold only, not an error bound
AREA_TOL = 1e-4  # mm²


def box(shape):
    b = shape.BoundBox
    return (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax)


def valid(shape):
    return shape.isValid() and len(shape.Solids) == 1 and shape.Volume > 0


def same_solid(a, b):
    if not valid(a) or not valid(b) or max(abs(x-y) for x,y in zip(box(a),box(b))) > POS_TOL:
        return False
    common = a.common(b).Volume
    return max(abs(a.Volume-common), abs(b.Volume-common)) <= VOL_TOL


def open_asset(path):
    raw = ROOT / path
    doc = App.openDocument(str(raw/'assembly.FCStd'))
    try:
        native = {o.Name:o.Shape.copy() for o in doc.Objects if hasattr(o,'PartID')}
    finally:
        App.closeDocument(doc.Name)
    remaining = list(Part.read(str(raw/'assembly.step')).Solids)
    manifest = json.loads((raw/'link-manifest.json').read_text())
    expected={part['glb_node']:part['bounds_m'] for part in manifest['parts']}
    if set(native) != set(expected) or len(remaining) != len(native):
        raise ValueError(f'{path}: FCStd, STEP and manifest part count/labels disagree')
    for name,solid in native.items():
        matches = [i for i,shape in enumerate(remaining) if same_solid(solid,shape)]
        if len(matches) != 1:
            raise ValueError(f'{path}:{name} FCStd/STEP occupied shape differs')
        del remaining[matches[0]]
        if max(abs(mm-m*1000) for mm,m in zip(box(solid),expected[name])) > POS_TOL:
            raise ValueError(f'{path}:{name} CAD dimensions/placement disagree with manifest')
    return native


def geom(s):
    faces=[f.Surface for f in s.Faces]
    cyl=[f for f in faces if isinstance(f,Part.Cylinder)]
    if cyl and len(cyl)==1 and abs(abs(cyl[0].Axis.z)-1)<1e-8:
        return {'type':'vertical-cylinder','xy_m':[c/1000 for c in (cyl[0].Center.x,cyl[0].Center.y)],'radius_m':cyl[0].Radius/1000}
    if cyl or len(faces)!=6 or not all(isinstance(f,Part.Plane) for f in faces):
        raise ValueError('unsupported source geometry')
    zs=sorted({round(v.Point.z/1000,8) for v in s.Vertexes})
    if len(zs)!=2:
        raise ValueError('unsupported non-prismatic geometry')
    corners=sorted({(round(v.Point.x/1000,8),round(v.Point.y/1000,8)) for v in s.Vertexes})
    if len(corners)!=4:
        raise ValueError('unsupported non-rectangular footprint')
    return {'type':'box','xy_corners_m':corners}


def placement(doc, models):
    result={}
    for i in doc['instances']:
        definition=i['definition_id']
        key=i['pose'] if definition.startswith('GATE-SIMPLE-01') else 'fence'
        source=models[key]
        for n,origin in source.items():
            s=origin.copy()
            s.rotate(App.Vector(0,0,0),App.Vector(0,0,1),90*i['yaw_quarters'])
            s.translate(App.Vector(*[1000*k for k in i['translation_m']]))
            result[(i['id'],n)]=s
    return result


def compare(doc, models):
    parts=placement(doc,models)
    rows=[]
    for (a,s),(b,t) in combinations(parts.items(),2):
        d=s.distToShape(t)[0]
        v=s.common(t).Volume if d <= POS_TOL else 0.0
        area=sum(a0.common(b0).Area for a0 in s.Faces for b0 in t.Faces) if d <= POS_TOL and v < VOL_TOL else 0.0
        rows.append({'a':a,'b':b,'distance_mm':d,'overlap_mm3':v,'face_mm2':area})
    return rows


def key(a,b):
    return frozenset((a,b))


def fixed_expectations(extended):
    face={}
    edge=set()
    for f,side,end in [('F01','Left','005'),('F02','Right','001')]:
        face[key((f,'U01_Rail_002'),('G01','GATE_Connector_'+side))]=8316
        face[key(('G01','GATE_Post_'+side),('G01','GATE_Connector_'+side))]=12600
        face[key(('G01','GATE_Post_'+side),('G01','GATE_Beam'))]=22500
        edge.add(key((f,'U01_Post_'+end),('G01','GATE_Connector_'+side)))
    for f in ['F01','F02']+(['F03'] if extended else []):
        for j in range(1,6):
            for rail in ('001','002'):
                face[key((f,f'U01_Post_{j:03}'),(f,'U01_Rail_'+rail))]=12600
    if extended:
        face[key(('F02','U01_Post_005'),('F03','U01_Post_001'))]=330000
        for rail in ('001','002'):
            side='U01_Rail_'+rail
            face[key(('F02',side),('F03',side))]=8316
            edge.add(key(('F02','U01_Post_005'),('F03',side)))
            edge.add(key(('F02',side),('F03','U01_Post_001')))
    return face,edge


def check(rows, extended):
    wanted_faces,wanted_edges=fixed_expectations(extended)
    seen_faces,seen_edges=set(),set()
    for row in rows:
        if not all(math.isfinite(row[f]) for f in ['overlap_mm3','distance_mm','face_mm2']):
            raise ValueError(f'nonfinite CAD result: {row}')
        if row['overlap_mm3'] >= VOL_TOL:
            raise ValueError(f'unexpected CAD overlap: {row}')
    for row in rows:
        k=key(row['a'],row['b'])
        if row['distance_mm'] > POS_TOL:
            continue
        if row['face_mm2'] > AREA_TOL:
            if k not in wanted_faces or abs(row['face_mm2']-wanted_faces[k]) > AREA_TOL:
                raise ValueError(f'unexpected face contact: {row}')
            seen_faces.add(k)
        else:
            if k not in wanted_edges:
                raise ValueError(f'unexpected edge or point touch: {row}')
            seen_edges.add(k)
    if seen_faces != set(wanted_faces) or seen_edges != wanted_edges:
        raise ValueError(f'missing expected contacts: {[set(wanted_faces)-seen_faces,wanted_edges-seen_edges]}')
    return {'faces':len(seen_faces),'edge_or_point_touches':len(seen_edges)}


def reject(label, failure, fn):
    try:
        fn()
    except ValueError as e:
        if failure not in str(e):
            raise
        return {'control':label,'rejected':str(e)}
    raise ValueError(f'negative control accepted: {label}')


def main(poses, output):
    paths={'fence':'cad/stage2c/generated/B0',**{f'B{i}':f'cad/stage3a/generated/B{i}' for i in range(3)}}
    models={k:open_asset(v) for k,v in paths.items()}
    ref=models['fence']
    u01={k:s for k,s in ref.items() if k.startswith('U01_')}
    if len(u01)!=7 or any(len(models[key])!=7 for key in ('B0','B1','B2')):
        raise ValueError('required U01/gate part counts differ')
    # Independently reopen the U01-only STEP and FCStd derivatives as well.
    unitdir=ROOT/paths['fence']
    doc=App.openDocument(str(unitdir/'unit.FCStd'))
    try:
        own={o.Name:o.Shape.copy() for o in doc.Objects if hasattr(o,'PartID')}
    finally:
        App.closeDocument(doc.Name)
    unit_step=list(Part.read(str(unitdir/'unit.step')).Solids)
    if set(own)!=set(u01) or len(unit_step)!=7:
        raise ValueError('U01 unit asset inventory differs')
    if any(not same_solid(s,own[n]) or sum(same_solid(s,q) for q in unit_step)!=1 for n,s in u01.items()):
        raise ValueError('U01 unit asset shape differs')
    (output/'cad-mesh-reference.json').write_text(json.dumps({k:{n:{**geom(s),'bounds_m':[v/1000 for v in box(s)],'volume_m3':s.Volume/1e9} for n,s in p.items()} for k,p in models.items()},indent=2))
    layout_models={**models,'fence':u01}
    read=json.loads(Path(poses).read_text())
    report={'freecad_version':App.Version(),'coordinate_frame':'CAD right-handed Z up, mm in OCCT','distance_tolerance_mm':POS_TOL,'overlap_tolerance_mm3':VOL_TOL,'face_tolerance_mm2':AREA_TOL,'finite_only':True,'continuous':'UNKNOWN','real_solid_safety':'UNKNOWN','poses':{},'controls':[]}
    angles={}
    for pose,expected in [('B0',0),('B1',45),('B2',90)]:
        xy=geom(models[pose]['GATE_Door'])['xy_corners_m']
        # The long horizontal edges of the door are the only 1.120 m pairings.
        vectors=[(b[0]-a[0],b[1]-a[1]) for a,b in combinations(xy,2)
                 if abs(math.dist(a,b)-1.120)<1e-7]
        if len(vectors)!=2:raise ValueError(f'{pose}: door geometry cannot determine angle')
        values=[math.degrees(math.atan2(dy,dx))%180 for dx,dy in vectors]
        if any(abs(a-expected)>1e-5 for a in values):raise ValueError(f'{pose}: CAD angle differs {values}')
        angles[pose]=sum(values)/len(values)
    report['cad_door_angles_degrees']=angles
    for name,pose in {'closed':'B0','half':'B1','open':'B2','extension':'B0'}.items():
        assert next(i['pose'] for i in read[name]['instances'] if i['id']=='G01')==pose
        rows=compare(read[name],layout_models)
        contacts=check(rows,name=='extension')
        report['poses'][name]={'gate_source_pose':pose,'pairs':len(rows),**contacts,'rows':rows}
        print('PASS',name,len(rows),'CAD pairs',contacts)
    def shifted(base,instance,x):
        m=json.loads(json.dumps(read[base]))
        next(i for i in m['instances'] if i['id']==instance)['translation_m'][0]+=x
        return m
    report['controls'].append(reject('fence 1 mm away','missing expected contacts',lambda:check(compare(shifted('closed','F02',.001),layout_models),False)))
    report['controls'].append(reject('fence 1 mm inward','unexpected CAD overlap',lambda:check(compare(shifted('closed','F02',-.001),layout_models),False)))
    report['controls'].append(reject('extension 1 mm inward','unexpected CAD overlap',lambda:check(compare(shifted('extension','F03',-.001),layout_models),True)))
    s=models['B0']['GATE_Door']; altered=s.cut(Part.makeBox(10,10,10,App.Vector(-100,10,200)))
    if box(s)!=box(altered) or same_solid(s,altered):
        raise ValueError('same-bounds changed solid escaped FCStd/STEP check')
    report['controls'].append({'control':'same-bounds FCStd/STEP cavity','rejected':True})
    (output/'native-observations.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS',len(report['controls']),'geometry/connection negative controls')


if __name__=='__main__':
    main(sys.argv[1],Path(sys.argv[2]))
