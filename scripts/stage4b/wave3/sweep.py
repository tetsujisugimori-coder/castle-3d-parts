"""D2 model-only BRep evaluation; never a safety or historical certification."""
import argparse
import itertools
import json
import math
from functools import lru_cache
from pathlib import Path
import FreeCAD as FC
import Part

V = FC.Vector
Z = V(0, 0, 1)
ROOT = Path(__file__).resolve().parents[3]
# Decision guards, not a proof of a universal OCCT error bound.
DIST_EPS = 0.001   # mm
VOL_EPS = 0.001    # mm³
MAX_DEPTH = 6


def bounds(s):
    b = s.BoundBox
    return (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax)


def box_distance(a, b):
    return math.hypot(*(max(0, a[i] - b[i+3], b[i] - a[i+3]) for i in range(3)))


def load(assembly):
    assets = {
        'YAM-WEST-LEFT-BOARD': 'west-gate-left/west-gate-board-draft',
        'YAM-WEST-LEFT-RAIL': 'west-gate-left/west-gate-rail-draft',
    }
    for rev in (2, 3):
        v=json.loads((ROOT/f'assembly/stage4b-wave{rev}/design.json').read_text())
        assets.update({k:f'west-gate-wave{rev}/{p["stem"]}' for k,p in v['parts'].items()})
    source={k:Part.read(str(ROOT/f'cad/stage4b/{p}.step')) for k,p in assets.items()}
    if not all(s.isValid() and len(s.Solids)==1 for s in source.values()):
        raise ValueError('invalid native STEP input')
    output={}
    for i in assembly['instances']:
        s=source[i['definition_id']].copy()
        s.rotate(V(),Z,i['yaw_quarters']*90)
        s.translate(V(*[1000*v for v in i['translation_m']]))
        output[i['id']]=s
    return output


def measured(a, b):
    dist=a.distToShape(b)[0]
    vol=a.common(b).Volume if dist<=DIST_EPS else 0.0
    if not math.isfinite(dist) or not math.isfinite(vol) or dist < 0 or vol < 0:
        raise ValueError('invalid BRep measurement')
    return dist,vol


def turn(s, p, angle):
    t=s.copy()
    t.rotate(p,Z,angle)
    return t


def span_radius(s, p):
    box=bounds(s)
    return max(math.hypot(x-p.x,y-p.y) for x in box[::3] for y in (box[1],box[4]))


def adaptive(a_at, b_at, speed_radius, lo, hi, depth=0):
    mid=(lo+hi)/2
    d,v=measured(a_at(mid),b_at(mid))
    if v>VOL_EPS:
        return [('FAIL',lo,hi,d,v,None)]
    excursion=2*speed_radius*math.sin(math.radians(hi-lo)/4)
    lb=d-excursion-DIST_EPS
    if lb>0:
        return [('PASS',lo,hi,d,v,lb)]
    if depth==MAX_DEPTH:
        return [('UNKNOWN',lo,hi,d,v,lb)]
    return adaptive(a_at,b_at,speed_radius,lo,mid,depth+1)+adaptive(a_at,b_at,speed_radius,mid,hi,depth+1)


def interface(n,m):
    if n[:2]!=m[:2]:
        return False
    p,q=sorted((n[2:],m[2:]))
    return ((p.startswith('B0') and q.startswith('R0')) or
            (p.startswith('bearing') and q=='post') or
            (q.startswith('pin') and p==f'R0{int(q[-1])+1}') or
            (p=='base' and q=='foot') or (p=='foot' and q=='post'))


def assess(shapes):
    pivot={'L':V(-2000,200,0),'R':V(2000,200,0)}
    def side(n):
        return n[0] if n[2:3] in ('B','R') or n[2:].startswith('pin-') else None
    def signed(s,d):
        return d if s=='L' else -d
    @lru_cache(maxsize=25000)
    def placed(n,d=0):
        return turn(shapes[n],pivot[side(n)],signed(side(n),d)) if side(n) and d else shapes[n]
    @lru_cache(maxsize=30000)
    def placed_bounds(n,d):
        return bounds(placed(n,d))
    radius={n:span_radius(v,pivot[side(n)]) if side(n) else 0 for n,v in shapes.items()}
    pair_rows=[]
    active_poses=0
    for n,m in itertools.combinations(shapes,2):
        p,q=side(n),side(m)
        x,y=shapes[n],shapes[m]
        expected=interface(n,m) or ({n,m} in ({'lintel','L-post'},{'lintel','R-post'}))
        area=None
        if expected:
            if p!=q:
                raise ValueError(f'moving contact has no relative-motion certificate: {n}/{m}')
            area=sum(u.common(v).Area for u in x.Faces for v in y.Faces)
            names=sorted((n[2:],m[2:]))
            a,b=names
            expected_area=(
                40500 if a.startswith('B0') else
                2500 if a.startswith('R0') else
                2800 if a.startswith('bearing') else
                211600 if a=='base' else
                90000)
            if abs(area-expected_area)>.01:
                raise ValueError(f'prescribed face contact {n}/{m}: {area} != {expected_area}')
        minimum=math.inf; vmax=0; closest=None; hits=[]; certified=[]
        gap_z=box_distance((0,0,bounds(x)[2],0,0,bounds(x)[5]),(0,0,bounds(y)[2],0,0,bounds(y)[5]))
        split=p and q and p!=q
        if split:
            # Any independently chosen angles are enclosed by x-axis radial
            # intervals about the two pivots. Radius derives from real STEP AABB.
            separation=abs(pivot[p].x-pivot[q].x)-radius[n]-radius[m]-DIST_EPS
            if separation>0:
                certified=[('PASS',0,90,None,0,separation)]
        if not certified and gap_z>DIST_EPS:
            certified=[('PASS',0,90,None,0,gap_z-DIST_EPS)]
        if not p and not q or (p and p==q):
            choices=[(0,0)]
        elif split:
            choices=itertools.product(range(91),repeat=2)
        elif p:
            choices=((i,0) for i in range(91))
        else:
            choices=((0,i) for i in range(91))
        for a,b in choices:
            active_poses+=1
            sn,sm=placed(n,a),placed(m,b)
            lower=box_distance(placed_bounds(n,a),placed_bounds(m,b))
            if lower>minimum and lower>DIST_EPS:
                continue
            d,v=measured(sn,sm)
            if d<minimum:
                minimum,closest=d,[signed(p,a),signed(q,b)]
            vmax=max(vmax,v)
            if v>VOL_EPS or (d<=DIST_EPS and not expected):
                hits.append([signed(p,a),signed(q,b),d,v])
        if not certified:
            if not p and not q or (p and p==q):
                # Their relative motion is exactly constant. Contacts are
                # intentionally modeled surface contacts, not clearance.
                status='FAIL' if hits else 'PASS'
                certified=[(status,0,90,minimum,vmax,None)]
            elif not split:
                certified=adaptive(lambda a:placed(n,a if p else 0),
                    lambda a:placed(m,a if q else 0),radius[n]+radius[m],0,90)
        state='FAIL' if hits or any(x[0]=='FAIL' for x in certified) else (
            'PASS' if certified and all(x[0]=='PASS' for x in certified) else 'UNKNOWN')
        pair_rows.append({'parts':[n,m],'motion':[p,q],'finite_status':'FAIL' if hits else 'PASS',
            'continuous_status':state,'min_mm':minimum,'closest_angles_deg':closest,'max_mm3':vmax,
            'designated_contact':expected,'contact_area_mm2':area,'unexpected':hits[:12],
            'intervals':certified,'method':('fixed-relative' if not p and not q or p and p==q
                else 'radial-x-rectangle' if split and certified
                else 'z-projections' if gap_z>DIST_EPS else 'midpoint-bound-subdivision' if not split
                else 'uncertified-rectangle')})
    return pair_rows,active_poses


def negatives(s):
    def volume(a,b): return measured(a,b)[1]
    lintel=s['lintel'].translated(V(0,0,-240))
    foot=s['L-foot'].translated(V(360,0,30))
    pin=s['L-pin-0'].translated(V(4,0,0))
    leaf=s['R-R01'].translated(V(-41,0,0))
    a=Part.makeBox(2,2,2,V(999,-1,-1))
    angle=math.radians(.5)
    b=Part.makeBox(2,2,2,V(1000*math.cos(angle)-1,1000*math.sin(angle)-1,-1))
    aa=lambda d:turn(a,V(),d)
    v={
        'low-beam':volume(lintel,s['L-B01']),
        'protruding-foot':volume(foot,s['L-B01']),
        'eccentric-pin-4mm':volume(pin,s['L-bearing-0']),
        'closed-gap-underflow':volume(leaf,s['L-R01']),
        'between-grid-midpoint':volume(aa(.5),b),
    }
    if not all(x>VOL_EPS for x in v.values()) or max(volume(aa(0),b),volume(aa(1),b))>VOL_EPS:
        raise ValueError(f'negative fixture escaped detection: {v}')
    if adaptive(aa,lambda _:b,span_radius(a,V()),0,1)[0][0]!='FAIL':
        raise ValueError('interval checker missed the between-grid collision')
    return v


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('pose',type=Path)
    ap.add_argument('output',type=Path)
    ns=ap.parse_args()
    s=load(json.loads(ns.pose.read_text()))
    pairs,evaluations=assess(s)
    sensitivity={}
    for shift in [0,1,2,3,4]:
        d,v=measured(s['L-bearing-0'],s['L-pin-0'].translated(V(shift,0,0)))
        sensitivity[f'pin_eccentric_x_{shift}mm']={'clearance_mm':d,'intersection_mm3':v}
    for sag in [0,5,10,20,25]:
        d,v=measured(s['L-bearing-0'],s['L-pin-0'].translated(V(0,0,-sag)))
        sensitivity[f'pin_drop_z_{sag}mm']={'clearance_mm':d,'intersection_mm3':v}
    for shift in [-30,-10,0,10,130,140]:
        d,v=measured(s['lintel'].translated(V(0,0,-shift)),s['L-B01'])
        sensitivity[f'lintel_drop_z_{shift}mm']={'clearance_mm':d,'intersection_mm3':v}
    c4l=s['L-R01'].translated(V(200,0,0))
    c4r=s['R-R01'].translated(V(-200,0,0))
    d,v=measured(c4l,c4r)
    if d>DIST_EPS or v<=VOL_EPS:
        raise ValueError('4200 mm adaptation negative control missed')
    sensitivity['post_and_pivot_shift_each_inward_200mm_closed_rails']={
        'clearance_mm':d,'intersection_mm3':v,'nominal_overlap_x_mm':360}
    summary={'solids' :len(s),'integer_pair_poses':evaluations,
             'pairs':len(pairs),'designated_contacts':sum(r['designated_contact'] for r in pairs),'finite_fail':sum(r['finite_status']=='FAIL' for r in pairs),
             'continuous':{v:sum(r['continuous_status']==v for r in pairs) for v in ['PASS','UNKNOWN','FAIL']},
             'negatives_mm3':negatives(s),'sensitivity_fixed_closed':sensitivity}
    with ns.output.open('x') as f:
        json.dump({'summary':summary,'distance_guard_mm':DIST_EPS,'volume_guard_mm3':VOL_EPS,
            'interval_depth':MAX_DEPTH,'left_degrees':[0,90],'right_degrees':[0,-90],
            'freecad':FC.Version()[:3],'occt':Part.OCC_VERSION,'pairs':pairs},f,indent=2,allow_nan=False)
    print(json.dumps(summary,separators=(',',':')))
    if summary['finite_fail'] or summary['continuous']['FAIL']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
