"""FreeCAD/OCCT reference geometry and falsification. Writes to a fresh directory."""
import importlib.util
import json
import math
from pathlib import Path
import sys

import FreeCAD as App
import Part

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
spec = importlib.util.spec_from_file_location("roof", HERE.parents[1]/"wave13/roof-native.py")
roof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(roof)
box, place, prism, bounds, check, base = roof.box, roof.place, roof.prism, roof.bounds, roof.check, roof.base
SOURCE = ROOT/"cad/stage4b/timber-roof-frame"
HEAD = "878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04"
TREE = "bb055e600261fa767dc55ab5d05602bd201c9359"
RIDGE, PITCH, WALL = 6620, .5, 1140
SEAT_X, SEAT_W, BEAM_Z, GIRDER_Z = 1050, 120, 5980, 5780
WIDTH, HEIGHT, SPACING = 75, 100, 350
MODELS = {"rafter-one":"roof-one", "rafter-two":"roof-two", "rafter-slope":"roof-slope"}
EAVES = {"eave-short":300,"rafter-one":450,"eave-long":650}
TOL = 1e-4

def fall(x): return RIDGE-PITCH*x

def plank(tip):
    return prism([(0,PITCH*tip),(tip,0),(tip,HEIGHT),(0,PITCH*tip+HEIGHT)],-WIDTH/2,WIDTH)

def seat(length, rows):
    high=fall(SEAT_X-SEAT_W/2)-GIRDER_Z
    low=fall(SEAT_X+SEAT_W/2)-GIRDER_Z
    q=prism([(-SEAT_W/2,0),(SEAT_W/2,0),(SEAT_W/2,low),(-SEAT_W/2,high)],-length/2,length)
    for y in rows:
        q=q.cut(box(-SEAT_W/2-1,y-90,-1,SEAT_W+2,180,BEAM_Z-GIRDER_Z+1))
    return q.removeSplitter()

def rafter_rows(y0,y1): return range(y0,y1+1,SPACING)

def model(src, y0, y1, eave, mode):
    tip = WALL+eave
    cy=(y0+y1)/2
    rows=list(range(y0,y1+1,2100))
    m=dict(src)
    for side,sign in [('E',1),('W',-1)]:
        if mode=='R2':
            q=seat(y1-y0+180,[y-cy for y in rows])
            m['EaveSeat_'+side]=place(q,sign*SEAT_X,cy,GIRDER_Z,sign<0)
        for i,y in enumerate(rafter_rows(y0,y1)):
            n=f'Rafter_{side}_{i+1:02d}'
            m[n]=place(plank(tip),0,y,fall(tip),sign<0)
            if mode=='R3':
                # Blocks stand on the transverse beam at rows, girder elsewhere.
                q=seat(100,[])
                if y in rows: q=q.cut(box(-61,-51,-1,122,102,BEAM_Z-GIRDER_Z+1))
                m[f'EaveBlock_{side}_{i+1:02d}']=place(q,sign*SEAT_X,y,GIRDER_Z,sign<0)
    return m

def area(s,t):
    if s.distToShape(t)[0]>TOL: return 0.
    return sum(f.common(g).Area for f in s.Faces for g in t.Faces if f.BoundBox.intersect(g.BoundBox))

def horizontal_area(s,t,z):
    return sum(f.common(g).Area for f in s.Faces for g in t.Faces
               if all(abs(v.Point.z-z)<TOL for p in (f,g) for v in p.Vertexes))

def stats(m, src, y0, y1, eave, mode, strict=True):
    tip=WALL+eave
    sample=list(rafter_rows(y0,y1))
    check(set(m)-set(src)==(set(model(src,y0,y1,eave,mode))-set(src)),"member inventory or missing support")
    g=base.measure(m)
    check(not g['intersections'],f"interference: {g['intersections']}")
    for n in src: check(abs(m[n].common(src[n]).Volume-src[n].Volume)<TOL,n+" baseline changed")
    bears={}
    support_count=0
    for side,sign in [('E',1),('W',-1)]:
        gname='UpperGirder_'+side
        if mode=='R2':
            sn='EaveSeat_'+side
            expected_area=(y1-y0+180-180*((y1-y0)//2100+1))*SEAT_W
            ar=area(m[sn],m[gname])
            check(abs(ar-expected_area)<TOL,f"{sn} to girder: {ar}")
            for n in (n for n in src if n.startswith('RoofBeam_')):
                check(abs(horizontal_area(m[sn],m[n],BEAM_Z)-21600)<TOL,f"{sn} to {n}")
        for i,y in enumerate(sample):
            n=f'Rafter_{side}_{i+1:02d}'
            q=m[n]
            b=bounds(q)
            want=(0,y-WIDTH/2,fall(tip),tip,y+WIDTH/2,RIDGE+HEIGHT) if sign==1 else (-tip,y-WIDTH/2,fall(tip),0,y+WIDTH/2,RIDGE+HEIGHT)
            check(all(abs(a-c)<TOL for a,c in zip(b,want)),n+" bounds/position")
            for v in q.Vertexes:
                x,_,z=v.Point
                dz=z-fall(abs(x))
                check(min(abs(dz),abs(dz-HEIGHT))<TOL,n+" pitch/section")
            third=gname if mode=='R1' else ('EaveSeat_'+side if mode=='R2' else f'EaveBlock_{side}_{i+1:02d}')
            ars=[area(q,m[k]) for k in ('RoofRidge','RoofPurlin_'+side,third)]
            fac=WIDTH*math.sqrt(1+PITCH**2)
            check(abs(ars[0]-60*fac)<TOL and abs(ars[1]-120*fac)<TOL,n+" ridge/purlin contact")
            if mode!='R1':
                check(abs(ars[2]-120*fac)<TOL,n+" eave contact")
                if mode=='R3':
                    lower=[gname] if y not in range(y0,y1+1,2100) else [k for k in src if k.startswith('RoofBeam_') and abs((bounds(src[k])[1]+bounds(src[k])[4])/2-y)<TOL]
                    check(len(lower)==1 and abs(area(m[third],m[lower[0]])-12000)<TOL,n+" block support")
            elif strict: check(ars[2]>TOL,n+" missing eave support")
            support_count+=int(ars[2]>TOL)
            bears[n]=ars
    return dict(analysis=g, rafter_contacts_mm2=bears, eave_supported_rafters=support_count,
                adopted_or_comparison=mode, eave_projection_from_wall_mm=eave,
                support_to_tip_from_center_mm=tip-SEAT_X, support_to_tip_from_outer_edge_mm=tip-SEAT_X-SEAT_W/2,
                side_tip_x_mm=tip, tip_top_z_mm=fall(tip)+HEIGHT, ridge_top_z_mm=RIDGE+HEIGHT,
                rafter_slope_length_mm=tip*math.sqrt(1+PITCH**2), rafter_width_mm=WIDTH,
                rafter_vertical_thickness_mm=HEIGHT, rafter_normal_thickness_mm=HEIGHT/math.sqrt(1+PITCH**2),
                pitch_centres_mm=sample, upper_planes="Z = 6720 - 0.5|X| (mm); Y per extents in manifest",
                direct_clearance_at_outer_girder_edge_mm=fall(1140)-GIRDER_Z)

def probes(m,src,y0,y1):
    r="Rafter_E_02"
    bad={
        'missing_rafter':lambda q:q.pop(r),
        'missing_support':lambda q:q.pop('EaveSeat_E'),
        'shifted_3mm':lambda q:q.update({r:place(q[r],0,3,0)}),
        'floating_1mm':lambda q:q.update({r:place(q[r],0,0,1)}),
        'overpenetration_1mm':lambda q:q.update({r:place(q[r],0,0,-1)}),
        'pitch_difference':lambda q:q.update({r:prism([(0,6620),(1590,5790),(1590,5890),(0,6720)],-737.5,75)}),
    }
    out={}
    for name,change in bad.items():
        q=dict(m);change(q)
        try: stats(q,src,y0,y1,450,'R2')
        except ValueError as e: out[name]=str(e)
        else: raise ValueError(name+" not rejected")
    return out

def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=False); base.OUT=out
    report=dict(source_head=HEAD, source_tree=TREE, tool=App.Version()[:3], occt=Part.OCC_VERSION,
                source_dimensions={}, baseline_source_verification={},accepted={}, comparison={}, faults={})
    upstream_specs=[(SOURCE,s) for s in ('roof-post','roof-ridge-post','roof-purlin','roof-purlin-two','roof-ridge','roof-ridge-two')]
    upper=ROOT/"cad/stage4b/timber-upper-frame"
    upstream_specs+=[(upper,s) for s in ('upper-cross-beam','upper-one','upper-two','upper-slope')]
    for where,stem in upstream_specs:
        s,meta=roof.upper.read_fixed(stem,where)
        report["baseline_source_verification"][stem]=dict(solids=len(s),files=meta['files'])
    for name,old in MODELS.items():
        src,meta=roof.upper.read_fixed(old,SOURCE)
        report["baseline_source_verification"][old]=dict(solids=len(src),files=meta['files'])
        y0,y1=-1050,3150 if name=='rafter-two' else 1050
        report['source_dimensions'][old]={n:bounds(src[n]) for n in src if n.startswith(('UpperGirder','RoofPurlin','RoofRidge','RoofBeam'))}
        check(all(abs(bounds(src[n])[5]-GIRDER_Z)<TOL for n in ('UpperGirder_E','UpperGirder_W')),'fixed girder height')
        check(abs(bounds(src['RoofRidge'])[5]-RIDGE)<TOL,'fixed ridge')
        q=model(src,y0,y1,450,'R2')
        report['accepted'][name]=stats(q,src,y0,y1,450,'R2')
        base.out_model(name,q)
        if name=='rafter-one':
            for e in ('eave-short','eave-long'):
                q=model(src,y0,y1,EAVES[e],'R2')
                report['comparison'][e]=stats(q,src,y0,y1,EAVES[e],'R2')
                base.out_model(e,q)
            for mode in ('R1','R3'):
                q=model(src,y0,y1,450,mode)
                report['comparison'][mode]=stats(q,src,y0,y1,450,mode,strict=False)
                base.out_model('study-'+mode.lower(),q)
            report['faults']=probes(model(src,y0,y1,450,'R2'),src,y0,y1)
    base.out_model('rafter',{'Rafter_Part':plank(WALL+450)})
    base.out_model('eave-seat',{'EaveSeat_Part':seat(2280,[-1050,1050])})
    base.out_model('eave-seat-two',{'EaveSeat_Part':seat(4380,[-2100,0,2100])})
    (out/'rafter-native-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Accepted layout counts:',{k:v['analysis']['members'] for k,v in report['accepted'].items()})
    print('Probe results:', report['faults'])

if __name__=='__main__': main()
