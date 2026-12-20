"""Wave 13 exact FreeCAD models, independent-format checks and fault probes."""
import importlib.util
import json
import sys
from pathlib import Path

import FreeCAD as App
import Part

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
BASE = ROOT / 'cad/stage4b/timber-upper-frame'
W12 = '55bafd31420ccf3c20b266a43a3e92e8706705a0'
W12_TREE = 'd1f991e5c8a6dd8f6e9c391414d2977f168d51b0'
spec = importlib.util.spec_from_file_location('upper', HERE.parents[1]/'wave12/upper-native.py')
upper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(upper)
base = upper.base
V, EPS, box, check, bounds = App.Vector, upper.EPS, upper.box, upper.check, upper.bounds
GIRDER_TOP, ROOF_BEAM_TOP, PLANE_RIDGE = 5780, 5980, 6620
MODELS = {'roof-one': ('upper-one', ('S','N'),(-1050,1050)),
          'roof-two': ('upper-two', ('S','M','N'),(-1050,1050,3150)),
          'roof-slope': ('upper-slope', ('S','N'),(-1050,1050))}
IDS = {'roof-one':'TIMBER-ROOF-BAY-D','roof-two':'TIMBER-ROOF-TWO-BAY-D',
       'roof-slope':'TIMBER-ROOF-SLOPE120-D','roof-post':'TIMBER-ROOF-POST-D',
       'roof-ridge-post':'TIMBER-ROOF-RIDGE-POST-D','roof-purlin':'TIMBER-ROOF-PURLIN-D',
       'roof-purlin-two':'TIMBER-ROOF-PURLIN-TWO-D','roof-ridge':'TIMBER-ROOF-RIDGE-D',
       'roof-ridge-two':'TIMBER-ROOF-RIDGE-TWO-D'}

def rail(length,ridge=False):
    # Single part origin: centre of bearing footprint, Z=0. Purlin top
    # falls in +X and rotates 180° for the west side. Ridge is dual bevel.
    section = [(-60,0),(60,0),(60,90)]
    section += [(0,120),(-60,90)] if ridge else [(-60,150)]
    return prism(section,-length/2,length)

def prism(points,y0,dy):
    p = [V(x,y0,z) for x,z in points]
    return Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(0,dy,0))

def place(shape,x,y,z,rotate=False):
    q=shape.copy()
    if rotate: q.rotate(V(),V(0,0,1),180)
    q.translate(V(x,y,z))
    return q

def braces():
    # Conceptual anti-racking sketch only; no joinery or physical bracing
    # connection qualified. The cropped brace touches the side of a ridge
    # post and underside of the ridge; that is not uplift restraint.
    yz=[(-990,6050),(-990,6140),(-810,6500),(-750,6500)]
    p=[V(-35,y,z) for y,z in yz]
    s=Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(70,0,0))
    t=s.copy()
    t.rotate(V(),V(0,0,1),180)
    return {'RoofBrace_S':s,'RoofBrace_N':t}

def roof(original, beam, labels, rows, side=600, brace=False):
    out=dict(original)
    length=rows[-1]-rows[0]+180
    cy=(rows[0]+rows[-1])/2
    step_adjust=(600-side)*.5
    for label,y in zip(labels,rows):
        out['RoofBeam_'+label]=place(beam,0,y,GIRDER_TOP)
        for tag,direction in zip('WE',(-1,1)):
            x=direction*side
            out[f'RoofPost_{tag}_{label}']=box(x-60,y-60,ROOF_BEAM_TOP,120,120,220+step_adjust)
        out['RidgePost_'+label]=box(-60,y-60,ROOF_BEAM_TOP,120,120,520)
    out['RoofPurlin_W']=place(rail(length),-side,cy,6200+step_adjust,True)
    out['RoofPurlin_E']=place(rail(length),side,cy,6200+step_adjust)
    out['RoofRidge']=place(rail(length,True),0,cy,6500)
    if brace: out.update(braces())
    return out

def validate(m,original,labels,rows,side=600,brace=False):
    step_adjust=(600-side)*.5
    new={n for n in m if n not in original}
    required={'RoofPurlin_W','RoofPurlin_E','RoofRidge'}
    required.update(f'{p}_{l}' for p in ('RoofBeam','RoofPost_W','RoofPost_E','RidgePost') for l in labels)
    if brace: required.update(('RoofBrace_S','RoofBrace_N'))
    check(new==required and set(original)<=set(m),'member inventory')
    for n in original:
        check(abs(m[n].common(original[n]).Volume-original[n].Volume)<EPS,n+' predecessor changed')
    g=base.measure(m)
    check(not g['intersections'],'unexpected overlap '+str(g['intersections']))
    bearings={}
    require=lambda a,b,z,area: check(abs(upper.bearing(m[a],m[b],z)-area)<EPS, f'{a}/{b} required bearing {area}')
    for l,y in zip(labels, rows):
        r='RoofBeam_'+l
        b=bounds(m[r])
        check(all(abs(u-v)<EPS for u,v in zip(b,(-1140,y-90,GIRDER_TOP,1140,y+90,ROOF_BEAM_TOP))),r+' centre/dimensions')
        for t in 'WE':
            k='UpperGirder_'+t
            require(r,k,GIRDER_TOP,32400)
            bearings[f'{r} to {k}']=32400
        for p,t,z in [('RoofPost_W_','RoofPurlin_W',6200+step_adjust),
                      ('RoofPost_E_','RoofPurlin_E',6200+step_adjust),
                      ('RidgePost_','RoofRidge',6500)]:
            n=p+l
            require(n,r,ROOF_BEAM_TOP,14400)
            require(n,t,z,14400)
            bearings[f'{n} to {r}']=14400
            bearings[f'{t} to {n}']=14400
    plane={}
    for n in ('RoofPurlin_W','RoofPurlin_E','RoofRidge'):
        s=m[n]
        b=bounds(s)
        check(abs(b[1]-(rows[0]-90))<EPS and abs(b[4]-(rows[-1]+90))<EPS,n+' full rail length')
        upper_v=[v.Point for v in s.Vertexes if v.Point.z>b[2]+EPS]
        residual=max(abs(v.z-(PLANE_RIDGE-.5*abs(v.x))) for v in upper_v)
        check(residual<EPS,n+' plane and roof pitch')
        plane[n]=residual
    clear=PLANE_RIDGE-.5*1140-ROOF_BEAM_TOP
    check(clear>EPS,'beam to geometric rafter plane clearance')
    return {'analysis':g,'supports_mm2':bearings,'ridge_z_mm':PLANE_RIDGE,
            'reference_underside_slope_z_per_abs_x':-.5,'rafter_plane_to_beam_min_clearance_mm':clear,
            'plane_residual_mm':plane,'trimmed_examples':False,
            'upper_beam_spans_mm':[2100]*(len(rows)-1)}

def negative(m,orig,labels,rows):
    def test(name,change):
        other={**m};change(other)
        try: validate(other,orig,labels,rows)
        except (RuntimeError,ValueError,AssertionError) as e: return {'fault':name,'result':'rejected','reason':str(e)}
        raise RuntimeError(name+' was not rejected')
    return [
       test('missing_ridge_post',lambda o:o.pop('RidgePost_S')),
       test('floating_purlin_1mm',lambda o:o.update(RoofPurlin_W=place(o['RoofPurlin_W'],0,0,1))),
       test('shifted_roof_beam_1mm',lambda o:o.update(RoofBeam_S=place(o['RoofBeam_S'],0,1,0))),
       test('roof_beam_embeds_1mm',lambda o:o.update(RoofBeam_S=place(o['RoofBeam_S'],0,0,-1))),
       test('wrong_pitch_top_height_1mm',lambda o:o.update(RoofPurlin_E=o['RoofPurlin_E'].common(
           box(540,-1140,6200,120,2280,149)))),
       test('wrong_length_20mm',lambda o:o.update(RoofRidge=o['RoofRidge'].common(
           box(-60,-1120,6500,120,2260,120)))),
       test('wrong_axis_2mm',lambda o:o.update(RoofPost_E_S=place(o['RoofPost_E_S'],2,0,0)))]

def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=False)
    base.OUT=out
    beam_source,_=upper.read_fixed('upper-cross-beam', BASE)
    beam=beam_source['UpperBeam_Part']
    all_shapes={}
    report={'source_head':W12,'source_tree':W12_TREE,'freecad':App.Version()[:3],
            'occt':Part.OCC_VERSION,'accepted':{},'comparison':{},'faults':[]}
    for name,(old,labels,rows) in MODELS.items():
        lower,_=upper.read_fixed(old,BASE)
        m=roof(lower,beam,labels,rows)
        all_shapes[name]=m
        report['accepted'][name]=validate(m,lower,labels,rows)
        if name=='roof-one':
            report['faults']=negative(m,lower,labels,rows)
            report['comparison']['R1']=report['accepted'][name]
            for title,side,brace in [('R2',450,False),('R3',600,True)]:
                v=roof(lower,beam,labels,rows,side=side,brace=brace)
                all_shapes['study-'+title.lower()]=v
                report['comparison'][title]=validate(v,lower,labels,rows,side=side,brace=brace)
    for name,shape in [('roof-post',box(-60,-60,0,120,120,220)),
                       ('roof-ridge-post',box(-60,-60,0,120,120,520)),
                       ('roof-purlin',rail(2280)),('roof-purlin-two',rail(4380)),
                       ('roof-ridge',rail(2280,True)),('roof-ridge-two',rail(4380,True))]:
        all_shapes[name]={'RoofPart':shape}
    for n,s in all_shapes.items(): base.out_model(n,s)
    (out/'roof-native-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'placements':{k:v['analysis']['members'] for k,v in report['accepted'].items()},
        'brep_pairs':sum(v['analysis']['pairs'] for v in report['accepted'].values()),
        'faults':report['faults'],'output':str(out)},ensure_ascii=False))

if __name__=='__main__': main()
