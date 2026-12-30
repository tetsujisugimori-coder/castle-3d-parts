"""Non-load-bearing demonstration of contact/absence in a museum scale diagram."""
import FreeCAD as A, Part, json, os, sys, itertools
from pathlib import Path
from FreeCAD import Vector as V
D=Path(sys.argv[1]).resolve()
D.mkdir(parents=True,exist_ok=True)
def box(x,y,z,dx,dy,dz): return Part.makeBox(dx,dy,dz,V(x,y,z))
def square(cx,cy,z,h,s): return box(cx-s/2,cy-s/2,z,s,s,h)
def overlap(a,b): return a.common(b).Volume
def area(a,b): return sum(f.Area for af in a.Faces for bf in b.Faces for f in af.common(bf).Faces)
# Non-load-bearing museum test pieces, arbitrarily dimensioned.
pts=[(-22,-10),(22,-10),(-22,10),(22,10)]
levels=[0,4,9,13]
floor=[square(x,y,z-2,2,13) for (x,y),z in zip(pts,levels)]
# Floating leaf schematic with removable marker showing seat label; not derived from engineering CAD.
beam=box(-34,-17,20,68,34,3)
panel=box(-34,-4,23,68,8,26)
marker=box(-6,-7,16,12,14,4)
def supports(case):
    out=[]
    for i,((x,y),z) in enumerate(zip(pts,levels)):
        if case=='fixed':
            out.append((i,square(x,y,13,7,10)))
        elif case=='stack':
            d=z
            while d+4 <= 20:
                out.append((i,square(x,y,d,4,10)))
                d+=4
        elif case in ('four','missing','shift','sag'):
            if i==3 and case=='missing': continue
            if i==3 and case=='shift': x+=8
            top=19.5 if i==3 and case=='sag' else 20
            out.extend((i,p) for p in (square(x,y,z,top-z-2,10),square(x,y,top-2,2,10)))
        elif case=='two' and i<2:
            out.append((i,square(x,y,z,20-z,10)))
    return out
def diagnose(case,parts):
    rows=[]
    for i in range(4):
        ss=[s for j,s in parts if i==j]
        if not ss:
            rows.append({'i':i,'kind':'MISSING'})
            continue
        low=area(ss[0],floor[i]); top=area(ss[-1],beam)
        jumps=[area(a,b) for a,b in zip(ss,ss[1:])]
        complete=low>=99.99 and top>=99.99 and all(x>=99.99 for x in jumps)
        rows.append(dict(i=i,base_contact_mm2=round(low,6),top_contact_mm2=round(top,6),interlayer_mm2=jumps,
                         kind='FULL_NOMINAL' if complete else 'GAP_OR_PARTIAL'))
    coll=[(i,j) for i,j in itertools.combinations(range(len(parts)),2) if overlap(parts[i][1],parts[j][1])>1e-5]
    sweep=[overlap(s,marker) for j,s in parts]
    full=[row['i'] for row in rows if row['kind']=='FULL_NOMINAL']
    return dict(contacts=rows,full_supports=full,between_support_collisions=coll,
                overlaps_central_seat_marker=sweep,expected_four_corner_complete=len(full)==4 and not coll and not any(sweep))
def make_doc(name,parts):
    doc=A.newDocument(name)
    for i,f in enumerate(floor):
        o=doc.addObject('Part::Feature','TestTerrain');o.Shape=f;o.Label=f'Floor {i+1}'
    for i,s in parts:
        o=doc.addObject('Part::Feature','ContactBlock');o.Shape=s;o.Label=f'Support {i+1}'
    for name1,s in [('Deck',beam),('Panel',panel),('SeatMarker',marker)]:
        o=doc.addObject('Part::Feature',name1);o.Shape=s
    source=[]
    for o in doc.Objects:
        vert,face=o.Shape.tessellate(0.02)
        source.append(dict(label=o.Label, vert=[list(v) for v in vert], face=face))
    (D/(name+'.mesh.json')).write_text(json.dumps(source)+'\n')
    doc.recompute()
    doc.saveAs(str(D/(name+'.FCStd')))
    Part.export(doc.Objects,str(D/(name+'.step')))
    expected=len(doc.Objects)
    A.closeDocument(doc.Name)
    read=A.openDocument(str(D/(name+'.FCStd')))
    assert len(read.Objects)==expected and all(o.Shape.isValid() for o in read.Objects)
    A.closeDocument(read.Name)
    ss=Part.read(str(D/(name+'.step')))
    assert ss.isValid() and len(ss.Solids)==expected
    return expected
report={}
for n in ('fixed','stack','two','four','missing','shift','sag'):
    p=supports(n)
    report[n]=diagnose(n,p)
    if n in ('fixed','stack','two','four'): report[n]['roundtrip_solids']=make_doc(n,p)
assert [k for k,v in report.items() if v['expected_four_corner_complete']]==['four']
assert report['fixed']['full_supports']==[3]
assert report['two']['full_supports']==[0,1]
assert report['shift']['contacts'][3]['base_contact_mm2']==35
assert report['sag']['contacts'][3]['top_contact_mm2']==0
(D/'contact-study.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS 7 contact studies (1 eligible, 6 gap/partial/missing), 4 FCStd and STEP round trips')
