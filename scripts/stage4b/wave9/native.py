"""Generate Wave 9 in a new output folder. Canonical dimensions in mm, Z up."""
import hashlib
import importlib.util
import itertools
import json
import sys
from pathlib import Path
import FreeCAD as App
import Part

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[3]
DESIGN = ROOT/'assembly/stage4b-wave9/design.json'
W6 = ROOT/'assembly/stage4b-wave6/design.json'
OUT = Path(sys.argv[1]).resolve()
EPS = 1e-5
NATIVE = importlib.util.spec_from_file_location('wave6', ROOT/'scripts/stage4b/wave6/native.py')
WAVE6 = importlib.util.module_from_spec(NATIVE)
NATIVE.loader.exec_module(WAVE6)

def require(ok, why):
    if not ok: raise ValueError(why)

def load(path):
    return json.loads(path.read_text())

DES = load(DESIGN)
SIX = load(W6)
SRC = ROOT/DES['source_cad']
OLD = [(i['id'],i['type'],WAVE6.expected_bounds(i,SIX['types'][i['type']])) for i in SIX['instances']]
NEW = [(i['id'],i['type'],i['at']+[a+n for a,n in zip(i['at'],DES['types'][i['type']])]) for i in DES['added']]
ONE = OLD + NEW

def double():
    # The seam has two columns, one beam and one floorboard shared, no duplicate solids.
    b = {}
    for suffix,dy in [('A',0),('B',DES['bay_pitch_mm'])]:
        for name,kind,box in ONE:
            bbox = tuple(v+(dy if k in (1,4) else 0) for k,v in enumerate(box))
            if bbox not in b: b[bbox]=(name+'_'+suffix,kind,bbox)
    return list(b.values())

def slope():
    out=[]
    for name,kind,box in ONE:
        lo=list(box)
        if name in DES['slope_lowered_posts']:
            lo[2]-=DES['slope_offset_mm']
        out.append((name,kind,lo))
    return out

def join_area(a,b):
    overlap=[min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3)]
    require(not all(d>EPS for d in overlap),'volume intersection')
    return next((overlap[(i+1)%3]*overlap[(i+2)%3] for i in range(3)
                 if abs(overlap[i])<=EPS and all(overlap[j]>EPS for j in range(3) if j!=i)),0)

def geometry_check(spec, shapes, ground):
    require(len(shapes)==len(spec),'missing member')
    for name,kind,box in spec:
        WAVE6.validate_solid(shapes[name],box)
    # Rigid-box join graph needs an actual horizontal bearing surface, not merely adjacency.
    lower={name:[] for name,_,_ in spec}
    contacts=0
    for (a,ka,ba),(b,kb,bb) in itertools.combinations(spec,2):
        overlap=[min(ba[i+3],bb[i+3])-max(ba[i],bb[i]) for i in range(3)]
        expected=join_area(ba,bb)
        if min(overlap)>=-EPS:
            require(shapes[a].common(shapes[b]).Volume<=EPS, f'volume intersection: {a}/{b}')
            actual=WAVE6.contact_area(shapes[a],shapes[b])
            require(abs(actual-expected)<=EPS,f'contact area mismatch {a}/{b}: {actual} versus {expected}')
        if expected: contacts+=1
        if expected and abs(overlap[2])<=EPS:
            if abs(ba[2]-bb[5])<=EPS: lower[a].append((b,expected))
            if abs(bb[2]-ba[5])<=EPS: lower[b].append((a,expected))
    def supported(name, seen):
        if name in ground: return True
        return bool(lower[name]) and any(other not in seen and supported(other,seen|{other}) for other,_ in lower[name])
    for name,kind,box in spec:
        if name in ground:
            require(box[2]==ground[name] and kind in ('post','bearing-post'),f'{name}: support datum mismatch')
        else: require(supported(name,{name}), f'{name}: no downward bearing path')
    require(len(ground)==sum(k in ('post','bearing-post') for _,k,_ in spec), 'post datum missing')
    return {'members':len(spec),'pairs':len(spec)*(len(spec)-1)//2,'face_contacts':contacts,
            'supports':ground,'bearing_edges':lower}

def build(name,spec,source,kind):
    doc=App.newDocument('Wave9')
    for label,type_,box in spec:
        original=label.rsplit('_',1)[0] if kind=='two' else label
        if original in source and not (kind=='slope' and label in DES['slope_lowered_posts']):
            shape=source[original].copy()
            before=WAVE6.bounds(shape)
            shape.translate(App.Vector(*(box[k]-before[k] for k in range(3))))
            obj=doc.addObject('Part::Feature',label)
            obj.Shape=shape
        else:
            obj=doc.addObject('Part::Box',label)
            obj.Length,obj.Width,obj.Height=[box[k+3]-box[k] for k in range(3)]
            obj.Placement.Base=App.Vector(*box[:3])
        obj.Label=label
    doc.recompute()
    fc,st=OUT/(name+'.FCStd'),OUT/(name+'.step')
    doc.saveAs(str(fc));Part.export(doc.Objects,str(st));App.closeDocument(doc.Name)
    re=App.openDocument(str(fc))
    shapes={o.Name:o.Shape.copy() for o in re.Objects}
    App.closeDocument(re.Name)
    step=Part.read(str(st))
    require(len(step.Solids)==len(spec),'STEP count differs')
    for label,type_,bounds in spec:
        matches=[s for s in step.Solids if WAVE6.close(WAVE6.bounds(s),bounds)]
        require(len(matches)==1,f'STEP unique bounds {label}')
        WAVE6.validate_solid(matches[0],bounds)
    mesh={}
    for label,type_,b in spec:
        v,f=shapes[label].tessellate(.01)
        mesh[label]={'points_m':[tuple(p/1000 for p in xyz) for xyz in v],'triangles':f,'bounds_m':[x/1000 for x in b]}
    (OUT/(name+'.mesh-transfer.json')).write_text(json.dumps(mesh))
    if kind=='part': return {'members':1}
    ground={n: (-DES['slope_offset_mm'] if k=='post' and kind=='slope' and n in DES['slope_lowered_posts'] else 0)
                 for n,k,b in spec if k in ('post','bearing-post')}
    result=geometry_check(spec,shapes,ground)
    if kind=='one':
        faults = {}
        for tag, fn in [('missing-support', lambda s:s.pop('Pier_W')),
                        ('one-mm-overlap',lambda s:s['Girder_C'].translate(App.Vector(0,0,1))),
                        ('one-mm-gap',lambda s:s['Girder_C'].translate(App.Vector(0,0,-1))),
                        ('offset-support',lambda s:s['Pier_E'].translate(App.Vector(110,0,0))),
                        ('wrong-dimension',lambda s:s.__setitem__('Pier_W',Part.makeBox(219,220,2820,App.Vector(-810,-110,0))))]:
            copies={k:v.copy() for k,v in shapes.items()}
            fn(copies)
            if tag=='one-mm-overlap':
                require(copies['Girder_C'].common(copies['Joist_C']).Volume > EPS, 'fault did not inject an actual intersection')
            if tag=='one-mm-gap':
                require(abs(copies['Girder_C'].distToShape(copies['Joist_C'])[0]-1)<=EPS, 'fault did not inject a 1 mm gap')
            try: geometry_check(spec,copies,ground)
            except ValueError as e: faults[tag]=str(e)
            else: raise ValueError(f'fault missed: {tag}')
        # A fully drawn but unsupported model must fail even when its own bounds match.
        omitted=[p for p in spec if p[1]!='girder']
        try: geometry_check(omitted,{k:v for k,v in shapes.items() if k!='Girder_C'},ground)
        except ValueError as e: faults['bearing-path-missing']=str(e)
        else: raise ValueError('fault missed: no bearing')
        result['negative_controls']=faults
    return result

def main():
    OUT.mkdir(parents=True,exist_ok=False)
    require(hashlib.sha256(SRC.read_bytes()).hexdigest()==DES['source_sha256'],'Wave 6 original changed')
    original=App.openDocument(str(SRC))
    source={o.Name:o.Shape.copy() for o in original.Objects}
    App.closeDocument(original.Name)
    reports={}
    specs={'underfloor-one':(ONE,'one'),'underfloor-two':(double(),'two'),
           'underfloor-slope':(slope(),'slope')}
    for role in ['girder','bearing-post']:
        p=next(x for x in NEW if x[1]==role)
        specs['underfloor-'+role]=([(p[0],role,[0,0,0,*DES['types'][role]])],'part')
    for name,(spec,kind) in specs.items():
        reports[name]=build(name,spec,source,kind)
    (OUT/'native-report.json').write_text(json.dumps({'freecad':App.Version()[:3],'models':reports},indent=2)+'\n')
    print(json.dumps({k: {p:v for p,v in x.items() if p!='bearing_edges'} for k,x in reports.items()}))

main()
