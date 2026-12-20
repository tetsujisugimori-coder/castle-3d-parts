"""Generate and verify Wave 12 with FreeCAD/OCCT. Output must not yet exist."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import FreeCAD as App
import Part

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
SOURCE = ROOT / 'cad/stage4b/timber-edge-support'
FIXED = '56cc298aa228458c2fdb74bc6763eba816d84d2a'
TREE = '591239927be7f5f63acff489b4838bb2f883f344'
spec = importlib.util.spec_from_file_location('wave11', HERE.parents[1]/'wave11/native.py')
wave11 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wave11)
base = wave11.base
box, bounds, check, measure = base.box, base.limits, base.check, base.measure
V, EPS = App.Vector, base.EPS

POST, CLEARANCE = 180, 1
LEVEL, FLOOR, HEAD, CROSS_TOP, ROOF = 3240, 3300, 5400, 5600, 5780
CROSS_HEIGHT, EAVE_HEIGHT = CROSS_TOP-HEAD, ROOF-CROSS_TOP
AXIS_X = [-1050,1050]
MODELS = {'upper-one':[-1050,1050], 'upper-two':[-1050,1050,3150],
          'upper-slope':[-1050,1050]}
PARTS = {
    'upper-post': ('TIMBER-UPPER-POST-D','UpperPost_Part'),
    'upper-cross-beam': ('TIMBER-UPPER-CROSS-BEAM-D','UpperBeam_Part'),
    'upper-eave-girder': ('TIMBER-UPPER-EAVE-GIRDER-D','UpperGirder_Part'),
    'upper-eave-girder-two': ('TIMBER-UPPER-EAVE-GIRDER-TWO-D','UpperGirder_Part'),
    'upper-notched-floor': ('TIMBER-UPPER-NOTCHED-FLOOR-D','Floor_Notched')
}
MODEL_IDS = dict(zip(MODELS, ('TIMBER-UPPER-BAY-D','TIMBER-UPPER-TWO-BAY-D','TIMBER-UPPER-STEP-D')))

def read_fixed(stem, input_dir=SOURCE):
    meta=json.loads((input_dir/(stem+'.manifest.json')).read_text())
    for f in meta['files'].values():
        check(hashlib.sha256((input_dir/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path'])
    doc=App.openDocument(str(input_dir/meta['files']['cad']['path']))
    try:
        out={o.Name:o.Shape.copy() for o in doc.Objects if hasattr(o,'Shape')}
    finally:
        App.closeDocument(doc.Name)
    step=Part.read(str(input_dir/meta['files']['step']['path']))
    check(len(step.Solids)==len(out),stem+' STEP solid count')
    check(set(out)=={part['glb_node'] for part in meta['parts']},stem+' manifest members')
    for row in meta['parts']:
        n=row['glb_node']; shape=out[n]
        check(all(abs(a-1000*b)<EPS for a,b in zip(bounds(shape),row['bounds_m'])),stem+'/'+n+' bounds')
        base.compare_geometry(shape,step.Solids,stem+'/'+n)
    return out,meta

def seats(lower):
    return {n:((b[0]+b[3])/2,(b[1]+b[4])/2) for n,s in lower.items()
            if n.startswith('Post_') for b in [bounds(s)]}

def post(x,y,height=HEAD-LEVEL,z=LEVEL):
    return box(x-POST/2,y-POST/2,z,POST,POST,height)

def holes(lower,clearance):
    # Extend tools beyond 60-mm board faces to make the through-cut explicit.
    width=POST+2*clearance
    return [box(x-width/2,y-width/2,LEVEL-1,width,width,FLOOR-LEVEL+2)
            for x,y in seats(lower).values()]

def cut_floors(lower,clearance=CLEARANCE):
    out={n:s.copy() for n,s in lower.items()}
    voids=holes(lower,clearance)
    for n,s in lower.items():
        if not n.startswith('Floor_'): continue
        for tool in voids:
            if s.BoundBox.intersect(tool.BoundBox): out[n]=out[n].cut(tool).removeSplitter()
    return out

def upper(lower, rows, x_offset=0, z=LEVEL):
    out={}
    for n,(x,y) in seats(lower).items():
        xx=x+x_offset*(1 if x>0 else -1)
        out['Upper'+n]=post(xx,y,HEAD-z,z)
    w=POST+AXIS_X[-1]-AXIS_X[0]+2*x_offset
    labels=['S','N'] if len(rows)==2 else ['S_A','N_A','N_B']
    for y,name in zip(rows,labels):
        out['UpperBeam_'+name]=box(-w/2,y-POST/2,HEAD,w,POST,CROSS_HEIGHT)
    length=POST+rows[-1]-rows[0]
    for x,name in zip(AXIS_X,'WE'):
        xx=x+x_offset*(1 if x>0 else -1)
        out['UpperGirder_'+name]=box(xx-POST/2,rows[0]-POST/2,CROSS_TOP,POST,length,EAVE_HEIGHT)
    return out

def section_floors(lower):
    # Full-thickness cross-board gaps are a layout comparator, not openings
    # claimed to be safe walking surfaces.
    out={n:s.copy() for n,s in lower.items()}
    for n,s in lower.items():
        if not n.startswith('Floor_'): continue
        if all(s.common(t).Volume<EPS for t in holes(lower,CLEARANCE)): continue
        del out[n]
        for index,(x0,x1) in enumerate([(-1200,-1141),(-959,959),(1141,1200)]):
            out[f'{n}_Strip{index+1}']=s.common(box(x0,-2000,LEVEL-1,x1-x0,6500,62))
    return out

def side_seats(lower):
    # A B2 alternative: enlarged beam ends support columns outside the floor
    # on an integral eccentric projection, without asking the deck to carry them.
    out={n:s.copy() for n,s in lower.items()}
    for n,s in lower.items():
        if not n.startswith('Beam_'): continue
        x0,y0,z0,x1,y1,z1=bounds(s)
        yc=round((y0+y1)/2/50)*50
        # Infer row directly from original column/contact location, not the
        # asymmetry of the joist ledge added in Wave 11.
        yc=min((y for _,y in seats(lower).values()), key=lambda y:abs(y-yc))
        out[n]=s.fuse(box(x0-210,yc-90,z0,210,180,z1-z0)).fuse(
                 box(x1,yc-90,z0,210,180,z1-z0)).removeSplitter()
    return out

def face_at(s,z):
    return [f for f in s.Faces if f.BoundBox.ZLength<EPS and abs(f.BoundBox.ZMin-z)<EPS]

def bearing(a,b,z):
    return sum(f.common(g).Area for f in face_at(a,z) for g in face_at(b,z)
               if f.BoundBox.intersect(g.BoundBox))

def support(rows,child_prefix,parent_prefix,z):
    return {n:{k:a for k,t in rows.items() if k.startswith(parent_prefix)
               for a in [bearing(s,t,z)] if a>EPS}
            for n,s in rows.items() if n.startswith(child_prefix)}

def geometric_result(m):
    return dict(analysis=measure(m),
                post_to_beam=support(m,'UpperPost_','Beam_',LEVEL),
                cross_to_post=support(m,'UpperBeam_','UpperPost_',HEAD),
                eaves_to_cross=support(m,'UpperGirder_','UpperBeam_',CROSS_TOP),
                beam_to_lower_post=support(m,'Beam_','Post_',3000),
                plank_to_beam=support(m,'Floor_','Beam_',LEVEL),
                plank_to_joist=support(m,'Floor_','Joist_',LEVEL))

def copy_shift(s,d):
    q=s.copy();q.translate(V(*d));return q

def controls(model, lower):
    p='UpperPost_SW'; beam='Beam_S'; cross='UpperBeam_S'
    expected=POST*POST
    before=model[p]
    def result(name, delta, target):
        s=copy_shift(model[target],delta); shape={**model,target:s}
        return dict(name=name,delta_mm=delta,member=target,
                    intersections=measure(shape)['intersections'],
                    post_bearing_mm2=bearing(shape[p],shape[beam],LEVEL),
                    centre=[(i+j)/2 for i,j in zip(bounds(shape[p])[:2],bounds(shape[p])[3:5])],
                    cross_on_post_mm2=bearing(shape[cross],shape[p],HEAD))
    changed=[result('axis_shift_2mm',[2,0,0],p),result('post_float_1mm',[0,0,1],p),
             result('post_penetrates_1mm',[0,0,-1],p),
             result('crossbeam_offset_1mm',[0,1,0],cross)]
    check(changed[0]['centre']!=[-1050,-1050] and changed[0]['intersections'],'axis shift')
    check(changed[1]['post_bearing_mm2']==0.,'floating column')
    check(changed[2]['post_bearing_mm2']==0. and changed[2]['intersections'],'penetrating column')
    check(abs(changed[3]['cross_on_post_mm2']-expected)>EPS,'crossbeam shoulder offset')
    deficits=[]
    for label,samples in [('uncut_floor',lower),
                          ('opening_178mm',cut_floors(lower,clearance=-1))]:
        coll=sum(before.common(s).Volume for n,s in samples.items() if n.startswith('Floor_'))
        check(coll>EPS,label)
        deficits.append(dict(name=label,post_floor_collision_mm3=coll))
    missing={n:s for n,s in model.items() if n!=beam}
    paths=support(missing,'UpperPost_','Beam_',LEVEL)
    check(not paths[p],'missing beam')
    deficits.append(dict(name='support_removed',unsupported_posts=[n for n,b in paths.items() if not b]))
    return changed+deficits

def insertion(model):
    # Static positions during top-down installation with only the already
    # installed layer tested. No friction or aligned continuous sweep claim.
    stages=['UpperPost_','UpperBeam_','UpperGirder_']
    fixed={n:s for n,s in model.items() if not n.startswith('Upper')}
    samples=[0,.1,1,10,60,61,180,2160]
    for kind in stages:
        current={n:s for n,s in model.items() if n.startswith(kind)}
        for n,s in current.items():
            for v in samples:
                q=copy_shift(s,(0,0,v))
                check(not any(q.common(t).Volume>EPS for t in fixed.values() if q.BoundBox.intersect(t.BoundBox)),f'insertion {n} @ {v}')
        fixed.update(current)
    return samples

def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=False)
    base.OUT=out
    report={'freecad':App.Version()[:3],'occt':Part.OCC_VERSION,
            'baseline_commit':FIXED,'baseline_tree':TREE,
            'tolerances':{'brep_nominal_epsilon':EPS,'opening_clearance_mm_each_side':CLEARANCE},
            'comparison':{},'accepted':{},'independent':False}
    all_models={}
    for stem,axes in MODELS.items():
        source='edge-'+stem.removeprefix('upper-')
        lower,meta=read_fixed(source)
        check(set(seats(lower).values())=={(x,y) for x in AXIS_X for y in axes},source+' post axes')
        unmodified=upper(lower,axes)
        per_post={n:sum(p.common(s).Volume for k,s in lower.items() if k.startswith('Floor_')) for n,p in unmodified.items() if n.startswith('UpperPost_')}
        check(all(abs(a-1944000)<EPS for a in per_post.values()),source+' B0 overlaps')
        notched=cut_floors(lower)
        model={**notched,**unmodified}
        geom=geometric_result(model)
        check(not geom['analysis']['intersections'],stem+' overlap')
        for n,p in geom['post_to_beam'].items():
            check(len(p)==1 and abs(sum(p.values())-32400)<EPS,stem+' '+n+' bottom bearing')
            b=next(iter(p))
            check(len(geom['beam_to_lower_post'][b])==2 and all(abs(v-90000)<EPS for v in geom['beam_to_lower_post'][b].values()),stem+' lower support from '+b)
        check(all(len(p)==2 and all(abs(a-32400)<EPS for a in p.values()) for p in geom['cross_to_post'].values()),stem+' cross bearing')
        check(all(len(p)==len(axes) and all(abs(a-32400)<EPS for a in p.values()) for p in geom['eaves_to_cross'].values()),stem+' eave bearing')
        derived={n:round(s.Volume-notched[n].Volume,6) for n,s in lower.items()
                 if abs(s.Volume-notched[n].Volume)>EPS}
        for n,lost in derived.items():
            check(abs(lost-2*(POST+2*CLEARANCE)**2*(FLOOR-LEVEL))<EPS,n+' derived cut volume')
            check(len(notched[n].Solids)==1,n+' plank split by openings')
            check(abs(sum(geom['plank_to_beam'][n].values())-(2400*300-2*182**2))<EPS,n+' floor bearing')
            band=box(1049.5,-2000,LEVEL,1,6500,60)
            check(abs(notched[n].common(band).Volume-7080)<EPS,n+' 59+59 web')
        report['accepted'][stem]=dict(**geom,
             baseline_fixed_assets=meta['files'],test_post_in_uncut_mm3=per_post,
             total_uncut_overlap_mm3=sum(per_post.values()),
             reused=len(lower)-len(derived),derived=derived,new_members=len(unmodified),
             insertion_samples_mm=insertion(model),
             roof_faces_mm={n:bounds(s)[:2]+[ROOF]+bounds(s)[3:] for n,s in unmodified.items() if n.startswith('UpperGirder_')},
             lower_post_feet_mm={n:bounds(lower[n])[2] for n in seats(lower)})
        if stem=='upper-one':
            report['controls']=controls(model,lower)
            report['comparison']['B0']=geometric_result({**lower,**unmodified})
            report['comparison']['B1']=geom
            b2={**side_seats(lower),**upper(lower,axes,x_offset=270)}
            b3={**section_floors(lower),**unmodified}
            report['comparison']['B2']=geometric_result(b2)
            report['comparison']['B3']=geometric_result(b3)
            for name,other in [('B2',b2),('B3',b3)]:
                check(not report['comparison'][name]['analysis']['intersections'],name+' unexpected intersections')
                all_models['study-'+name.lower()]=other
            floor=copy_shift(notched['Floor_01'],(0,1050+0,-LEVEL))
            # Put the plank's longitudinal centre and transverse centre at (0,0).
            all_models['upper-notched-floor']={'Floor_Notched':floor}
        all_models[stem]=model
    all_models.update({
      'upper-post':{'UpperPost_Part':post(0,0,z=0)},
      'upper-cross-beam':{'UpperBeam_Part':box(-1140,-90,0,2280,180,CROSS_HEIGHT)},
      'upper-eave-girder':{'UpperGirder_Part':box(-90,-1140,0,180,2280,EAVE_HEIGHT)},
      'upper-eave-girder-two':{'UpperGirder_Part':box(-90,-2190,0,180,4380,EAVE_HEIGHT)},
    })
    for n,s in all_models.items(): base.out_model(n,s)
    (out/'upper-native-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:{'members':a['analysis']['members'],'pairs':a['analysis']['pairs'],
                        'face_contacts':len(a['analysis']['face_contacts']),
                        'baseline_overlap_mm3':a['total_uncut_overlap_mm3']}
                     for k,a in report['accepted'].items()}))

if __name__=='__main__': main()
