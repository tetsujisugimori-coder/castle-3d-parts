"""Reproduce and inspect the Wave 11 reference assembly with FreeCAD/OCCT.

Writes exclusively to a previously nonexistent output directory.
"""
import importlib.util
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
helper = Path(__file__).resolve().parents[1] / 'wave10/native.py'
spec = importlib.util.spec_from_file_location('wave10_native', helper)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
from FreeCAD import Vector as V, Version
import FreeCAD as App
import Part

check, box, limits, measure, eps = base.check, base.box, base.limits, base.measure, base.EPS
ROOT = helper.parents[3]
SOURCE = ROOT / 'cad/stage4b/timber-joist-restraint'
FIXED = "cf6df620650a4d24d0727f5f9d215f384b76a3c4"
TREE = "25c11b3685b91d7dd37eb486809341c839ae0e90"
SEAT, HEIGHT = 65, 60
EXPECTED = 140 * SEAT
NODES = ('Joist_W','Joist_C','Joist_E')
IDS = {
 'edge-one':'TIMBER-EDGE-BAY-D', 'edge-two':'TIMBER-EDGE-TWO-BAY-D', 'edge-slope':'TIMBER-EDGE-STEP-D',
 'outer-seat-beam':'TIMBER-OUTER-SEAT-BEAM-D', 'shared-seat-beam':'TIMBER-SHARED-SEAT-BEAM-D',
}
ORIGINALS = {'edge-one':'c2','edge-two':'two','edge-slope':'slope',
             'outer-seat-beam':'c2','shared-seat-beam':'two'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_fixed(suffix):
    stem = SOURCE / ('joist-'+suffix)
    main = json.loads(stem.with_suffix('.manifest.json').read_text())
    for f in main['files'].values():
        check(sha(SOURCE/f['path'])==f['sha256'], f['path'])
    doc=App.openDocument(str(stem.with_suffix('.FCStd')))
    ss={o.Name:o.Shape.copy() for o in doc.Objects}
    App.closeDocument(doc.Name)
    solids=Part.read(str(stem.with_suffix('.step'))).Solids
    check(len(solids)==len(ss),'fixed STEP count')
    for n,s in ss.items():
        base.compare_geometry(s,solids,'fixed/'+n)
    return ss

def beam_seats(s, dirs, width=SEAT, dz=0):
    x0,y0,z0,x1,y1,_ = limits(s)
    return {
        d:box(x0,y1 if d==1 else y0-width,z0+dz,x1-x0,width,HEIGHT)
        for d in dirs
    }

def layout(source, mode, width=SEAT, dz=0):
    out={n:s.copy() for n,s in source.items()}
    for n,s in source.items():
        d=([1,-1] if n=='Beam_N_A' else [1] if n.startswith('Beam_S')
           else [-1] if n.startswith('Beam_N') else [])
        if not d:
            continue
        for v,ledge in beam_seats(s,d,width,dz).items():
            if mode=='D1': out[n+('_Rail_Pos' if v==1 else '_Rail_Neg')]=ledge
            elif mode in ('D2','D4'): out[n]=out[n].fuse(ledge).removeSplitter()
    if mode=='D3':
        # Root/end tongue extends into the existing adjacent primary beam; no paired cuts.
        for n,s in source.items():
            if n.startswith('Joist'):
                x0,y0,z0,x1,y1,_ = limits(s)
                out[n]=s.fuse(box(x0,y0-45,z0,x1-x0,45,60)).fuse(
                    box(x0,y1,z0,x1-x0,45,60)).removeSplitter()
    return out

def pair_area(a,b,plane):
    return sum(f.common(g).Area for f in a.Faces for g in b.Faces
               if plane(f) and plane(g) and f.BoundBox.intersect(g.BoundBox))
def flat(f):
    return f.BoundBox.ZLength < eps

def bearing(ss, source):
    rows={}
    joists={n:s for n,s in ss.items() if n.startswith('Joist')}
    beams={n:s for n,s in ss.items() if n.startswith('Beam')}
    for n,j in joists.items():
        support={k:pair_area(j,b,flat) for k,b in beams.items()}
        support={k:v for k,v in support.items() if v>eps}
        centre={k:pair_area(j,b,flat) for k,b in ss.items() if k.startswith('Girder')}
        centre={k:v for k,v in centre.items() if v>eps}
        paths={}
        for k in support:
            b=beams[k]
            posts={i:pair_area(b,p,flat) for i,p in source.items() if i.startswith('Post')}
            paths[k]={i:v for i,v in posts.items() if v>eps}
        rows[n]=dict(end_bearing_mm2=support,central_bearing_mm2=centre,beam_to_post_mm2=paths)
    return rows

def probes(ss, source):
    # Full-size zero-clearance ends can hit baseline vertical beam faces in a pitch.
    # A short gauge (4 mm off both ends) isolates the lower ledge only, while
    # preserving the original centre-seat contact and 61 mm of ledge coverage.
    j=ss['Joist_C']
    rows=[]
    for name,q0 in [('nominal',j),('gauge_cut_4mm_at_each_end',
                                   j.common(box(-80,-896,3059,160,1792,182)))]:
        for deg in [-1,-.5,-.1,.1,.5,1]:
            sign=1 if deg>0 else -1
            centre=-sign*110.
            q=q0.copy();q.rotate(V(0,centre,3060),V(1,0,0),deg)
            rows.append(dict(direction='pitch_X',degrees=deg,gauge=name,
                             added_beam_volumes_mm3={n:q.common(s.cut(source[n])).Volume for n,s in ss.items()
                                                     if n in ['Beam_S','Beam_N']},
                             baseline_beam_volumes_mm3={n:q.common(source[n]).Volume for n in ['Beam_S','Beam_N']},
                             baseline_saddle_mm3=q.common(source['Girder_C']).Volume))
    for u in [1,60,61,120]:
        q=j.copy();q.translate(V(0,0,u))
        others={n:q.common(s).Volume for n,s in ss.items() if n!='Joist_C' and not n.startswith('Floor')}
        rows.append(dict(direction='uplift_Z',mm=u,floor_removed=True,
                         overlaps_mm3={n:v for n,v in others.items() if v>eps}))
    return rows

def insertion(ss):
    # Floor components absent; branch tests for real CAD at fixed vertical stations.
    fixed={n:s for n,s in ss.items() if not n.startswith(('Floor','Joist'))}
    samples=[0,.1,1,5,15,30,60,61,180]
    for n,j in ss.items():
        if not n.startswith('Joist'): continue
        for h in samples:
            q=j.copy();q.translate(V(0,0,h))
            check(not any(q.common(t).Volume>eps for t in fixed.values()),f'insertion/{n}/{h}')
    return samples

def upper(ss):
    rows={}
    floor={n:s for n,s in ss.items() if n.startswith('Floor')}
    for n,s in ss.items():
        if not n.startswith('Post'): continue
        x0,y0,z0,x1,y1,z1=limits(s)
        x,y=(x0+x1)/2,(y0+y1)/2
        # Candidate centre only. Width and height are study gauges, not frozen design.
        stub=box(x-90,y-90,3240,180,180,300)
        collision=sum(stub.common(f).Volume for f in floor.values())
        paths={}
        for k,b in ss.items():
            if k.startswith('Beam'):
                a=pair_area(stub,b,flat)
                if a>eps: paths[k]=a
        check(abs(collision-1944000)<eps and len(paths)==1 and
              abs(next(iter(paths.values()))-32400)<eps,
              'upper column location must report board overlap and beam footprint')
        trimmed={k:f.cut(stub) for k,f in floor.items()}
        check(all(stub.common(f).Volume<eps for f in trimmed.values()),'isolated clearance trial')
        rows[n]=dict(x_mm=x,y_mm=y,z_beam_top_mm=3240,z_floor_top_mm=3300,
                     z_lower_post_top_mm=z1, z_lower_support_mm=z0,
                     proposed_study_footprint_mm=[180,180],beam_bearing_mm2=paths,
                     existing_floor_collision_mm3=collision,
                     separate_notched_floor_trial_collision_mm3=0,
                     actual_upper_parts_released=False)
    return rows

def variants(out, models, notes):
    for stem,s in models.items():
        base.out_model(stem,s)
    for mode,s in notes.items():
        base.out_model('study-'+mode.lower(),s)

def main():
    output = Path(sys.argv[1]).resolve()
    output.mkdir(parents=True,exist_ok=False)
    base.OUT=output
    baseline={k:read_fixed(k) for k in ('c2','two','slope','c4')}
    ss=baseline['c2']
    options={m:layout(ss,m) for m in ('D0','D1','D2','D3')}
    options['D4']=layout(baseline['c4'],'D4')
    models={stem:layout(baseline[ORIGINALS[stem]],'D2') for stem in ('edge-one','edge-two','edge-slope')}
    def indiv(s,x,y,z):
        q=s.copy();q.translate(V(-x,-y,-z));return q
    models['outer-seat-beam']={'Beam_OuterSeat':indiv(models['edge-one']['Beam_S'],-1200,-1200,3000)}
    models['shared-seat-beam']={'Beam_SharedSeat':indiv(models['edge-two']['Beam_N_A'],-1200,835,3000)}
    report={'freecad':Version()[:3],'baseline_commit':FIXED,'baseline_tree':TREE,'fixed_readbacks': {},
            'history':'UNKNOWN','field_safety':'UNKNOWN','section_mm2':{},'alternatives':{},
            'accepted':{},'negative_controls':{},'upper_part_design':'not in Wave 11'}
    for m,s in options.items():
        report['alternatives'][m]=dict(analysis=measure(s),bearing=bearing(s,ss),
                                           changed=[n for n,v in s.items() if n not in ss or abs(v.common(ss[n]).Volume-v.Volume)>eps or abs(v.Volume-ss[n].Volume)>eps])
    check(len(report['alternatives']['D3']['analysis']['intersections'])==6,'unmatched extension interference')
    check(not report['alternatives']['D1']['analysis']['intersections'],'rail option fit')
    check(all(any(k.endswith(('Pos','Neg')) and not v
                  for k,v in row['beam_to_post_mm2'].items())
              for row in report['alternatives']['D1']['bearing'].values()),
          'D1 dry rail has no ground path')
    check(all(not data['end_bearing_mm2'] for data in report['alternatives']['D0']['bearing'].values()),
          'D0 side contact is not end bearing')
    for stem in ('edge-one','edge-two','edge-slope'):
        m=models[stem]; source=baseline[ORIGINALS[stem]]
        ana=measure(m); bp=bearing(m,source)
        check(not ana['intersections'],stem+' intersections')
        check(max(limits(x)[5] for x in m.values())==3300,'floor datum')
        for row in bp.values():
            check(len(row['end_bearing_mm2'])==2 and all(abs(a-EXPECTED)<eps for a in row['end_bearing_mm2'].values()),stem+' end bearing')
            check(len(row['central_bearing_mm2'])==1 and all(abs(a-30800)<eps for a in row['central_bearing_mm2'].values()),stem+' central bearing')
            check(all(len(p)==2 and all(abs(a-90000)<eps for a in p.values())
                      for p in row['beam_to_post_mm2'].values()),stem+' down through both posts')
        loaded=[n for n in m if n.startswith('Beam')]
        unchanged=[n for n in m if n not in loaded]
        for n in unchanged:
            base.compare_geometry(source[n],[m[n]],stem+'/'+n)
        report['accepted'][stem]=dict(analysis=ana,bearing=bp,insertion_samples_mm=insertion(m),
                                      unchanged_members=len(unchanged),upper_interfaces=upper(m))
        for n in loaded:
            old=source[n]; new=m[n]
            check(abs(old.common(new).Volume-old.Volume)<eps,'old shape removed')
            for x in [-1050,0,1050]:
                slice_=box(x-.5,-2000,2500,1,7500,1000)
                report['section_mm2'][stem+'/'+n+'/'+str(x)]=[
                    old.common(slice_).Volume,new.common(slice_).Volume]
    # Contrast stage10 C4 and integral seats: end pocket still reaches the original section.
    slice_=box(-.5,-1200,3000,1,300,240)
    for m in ('D0','D2','D4'):
        report['section_mm2'][m+'/core_Beam_S']=options[m]['Beam_S'].common(slice_).Volume
    check(abs(report['section_mm2']['D4/core_Beam_S']-69270)<eps,'D4 pocket not detected')
    neutral=probes(options['D0'],ss); active=probes(options['D2'],ss)
    for orig,now in zip(neutral,active):
        if now['direction']=='pitch_X' and now['gauge']!='nominal':
            check(sum(orig['added_beam_volumes_mm3'].values())<eps and
                  sum(now['added_beam_volumes_mm3'].values())>eps and
                  sum(now['baseline_beam_volumes_mm3'].values())<eps and
                  now['baseline_saddle_mm3']<eps,
                  'pitch control not isolated from baseline obstruction')
        elif now['direction']=='pitch_X':
            check(sum(now['added_beam_volumes_mm3'].values())>eps and
                  sum(now['baseline_beam_volumes_mm3'].values())>eps,
                  'nominal pitch probe lost identifiable bearing/side intersections')
        else:
            check(not now['overlaps_mm3'],'false uplift capture')
    report['pitch_and_uplift']={'D0':neutral,'D2':active}
    for name,model in [('missing_bearing',options['D0']),('seat_drop_1mm',layout(ss,'D2',dz=-1)),
                       ('seat_raise_1mm',layout(ss,'D2',dz=1)),('seat_short_20mm',layout(ss,'D2',width=45))]:
        anomaly=measure(model); observed=bearing(model,ss)
        end=observed['Joist_C']['end_bearing_mm2']
        detected=len(end)!=2 or any(abs(v-EXPECTED)>eps for v in end.values()) or bool(anomaly['intersections'])
        check(detected,name+' not rejected')
        report['negative_controls'][name]={'rejected':detected,'central_joist_end_bearing_mm2':end,
                                                  'volume_crossings':anomaly['intersections']}
    for k in baseline:
        raw=(SOURCE/('joist-'+k+'.manifest.json'))
        report['fixed_readbacks'][k]=json.loads(raw.read_text())['files']
    variants(output,models,{k:v for k,v in options.items() if k!='D0'})
    (output/'native-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:{'members':a['analysis']['members'],'pairs':a['analysis']['pairs'],
                        'face_contacts':len(a['analysis']['face_contacts'])}
                     for k,a in report['accepted'].items()}))

if __name__=='__main__': main()
