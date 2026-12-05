"""Generate Stage 4-B Wave 15 editable solid bodies and measured interfaces in a fresh directory."""
from pathlib import Path
import importlib.util
import itertools
import json
import math
import hashlib
import sys
import FreeCAD as App
import Part

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve()
ROOT=HERE.parents[3]
S=ROOT/'cad/stage4b/timber-rafter-eave'
spec=importlib.util.spec_from_file_location('w14',HERE.parents[1]/'wave14/rafter-native.py')
w14=importlib.util.module_from_spec(spec)
spec.loader.exec_module(w14)
V=App.Vector
base=w14.base
prism,place,area,bounds,check=w14.prism,w14.place,w14.area,w14.bounds,w14.check
W14_HEAD='e82be41822e1de68649460d29c07ac511ff0c978'
W14_TREE='3f17ea6b1df98a39bdac515a5165518bca2a86a1'
TIP=1590
RZ=6720
PITCH=.5
DECK=24
COVER=20
CROWN=44
RIDGE_HALF=100
VERGE=150
RAKE=28
RAKE_DROP=115
TOL=.0005
IDS={
 'deck-slide':'TIMBER-DECK-SLIDE-D','deck-slide-two':'TIMBER-DECK-SLIDE-TWO-D',
 'boards-slide':'TIMBER-BOARDS-SLIDE-D','boards-slide-two':'TIMBER-BOARDS-SLIDE-TWO-D',
 'ridge-cap':'TIMBER-RIDGE-CAP-D','ridge-cap-two':'TIMBER-RIDGE-CAP-TWO-D',
 'rake-trim':'TIMBER-RAKE-TRIM-D','cover-one':'TIMBER-COVER-BAY-D',
 'cover-two':'TIMBER-COVER-TWO-BAY-D','cover-slope':'TIMBER-COVER-SLOPE120-D',
}
ASSEMBLIES={'cover-one':'rafter-one','cover-two':'rafter-two','cover-slope':'rafter-slope'}
NODES=('Deck_E','Deck_W','CoverBoards_E','CoverBoards_W','RoofCap','Verge_Hi','Verge_Lo')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def fall(x,pitch=PITCH): return -pitch*abs(x)
def slope(x0,x1,y0,y1,z0,z1,pitch=PITCH):
    return prism([(x0,fall(x0,pitch)+z0),(x1,fall(x1,pitch)+z0),
                  (x1,fall(x1,pitch)+z1),(x0,fall(x0,pitch)+z1)],y0,y1-y0)
def symmetric(edge,lo,hi,L,cy=0):
    return prism([(-edge,fall(edge)+lo),(0,lo),(edge,fall(edge)+lo),
                  (edge,fall(edge)+hi),(0,hi),(-edge,fall(edge)+hi)],cy-L/2,L)
def deck(L): return slope(0,TIP,-L/2,L/2,0,DECK)
def boards(L):
    # Visual seams, not separate lapped boards. Do not cut through the weather shell.
    top=DECK+COVER
    start,end=-L/2,L/2
    profile=[(start,DECK),(end,DECK),(end,top)]
    for y in reversed(range(math.ceil((start+24)/185)*185,int(end-24),185)):
        profile.extend(((y+2,top),(y+2,top-3),(y-2,top-3),(y-2,top)))
    profile.append((start,top))
    points=[V(0,y,z) for y,z in profile]
    return Part.Face(Part.makePolygon(points+[points[0]])).extrude(V(TIP,0,-TIP*PITCH))
def cap(L):
    # Lower bearing face follows both cover top planes; overlap only in XY projection.
    # A small hip from each cap shoulder to the cap crown leaves a distinct ridge.
    z=DECK+COVER
    return prism([(-RIDGE_HALF,fall(RIDGE_HALF)+z),(0,z),
                  (RIDGE_HALF,fall(RIDGE_HALF)+z),(RIDGE_HALF,fall(RIDGE_HALF)+z+14),
                  (0,z+CROWN),(-RIDGE_HALF,fall(RIDGE_HALF)+z+14)],-L/2,L)
def rake(): return symmetric(TIP,-RAKE_DROP,0,RAKE)
def params(src):
    rr=[(n,s) for n,s in src.items() if n.startswith('Rafter_')]
    ymin=min(bounds(s)[1] for n,s in rr); ymax=max(bounds(s)[4] for n,s in rr)
    data={}
    for n,s in rr:
        b=bounds(s)
        error=max(min(abs(v.Point.z-(RZ+fall(v.Point.x))),
                      abs(v.Point.z-(RZ+fall(v.Point.x)-100))) for v in s.Vertexes)
        check(error<TOL,n+' predecessor rafter plane')
        check(abs((b[4]-b[1])-75)<TOL and abs(max(abs(b[0]),abs(b[3]))-TIP)<TOL,
              n+' predecessor section/length')
        data[n]={'bbox_mm':b,'plane_max_residual_mm':error}
    check((ymin,ymax) in [(-1087.5,1087.5),(-1087.5,3187.5)],'fixed Y bounds')
    return ymin,ymax,data
def roof_parts(ymin,ymax,verge=VERGE,include_rake=True):
    low,high=ymin-verge,ymax+verge
    cy=(low+high)/2; L=high-low
    m={}
    for s in ('E','W'):
        m['Deck_'+s]=place(deck(L),0,cy,RZ,s=='W')
        m['CoverBoards_'+s]=place(boards(L),0,cy,RZ,s=='W')
    m['RoofCap']=place(cap(L),0,cy,RZ)
    if include_rake:
        m['Verge_Lo']=place(rake(),0,low+RAKE/2,RZ)
        m['Verge_Hi']=place(rake(),0,high-RAKE/2,RZ)
    return m
def positive(over,under): return area(over,under)
def closed(s): return len(s.Solids)==1 and s.isValid() and s.Volume>0
def expect(value,target,label):
    check(abs(value-target)<max(TOL,abs(target)*2e-9),f'{label}: {value} expected {target}')
def validate(src,m,ymin,ymax):
    check(set(m)-set(src)==set(NODES) and set(src)<=set(m),'assembly inventory')
    for n in src:
        expect(m[n].common(src[n]).Volume,src[n].Volume,n+' predecessor unchanged')
    L=ymax-ymin+2*VERGE
    ar={}
    faceLength=TIP*math.sqrt(1+PITCH**2)
    for s in ('E','W'):
        D=m['Deck_'+s]; C=m['CoverBoards_'+s]
        b=bounds(D)
        expect(b[1],ymin-VERGE,'verge low');expect(b[4],ymax+VERGE,'verge high')
        for v in D.Vertexes:
            delta=v.Point.z-RZ-fall(v.Point.x)
            check(min(abs(delta),abs(delta-DECK))<TOL,'deck pitch or thickness')
        for n in src:
            if n.startswith('Rafter_'+s+'_'):
                contact=positive(D,m[n]); expect(contact,faceLength*75,n+' to Deck_'+s)
                ar[n+'/Deck_'+s]=contact
        ar['CoverBoards_'+s+'/Deck_'+s]=positive(C,D)
        expect(ar['CoverBoards_'+s+'/Deck_'+s],faceLength*L,'cover to deck')
        # Scores are shallow; ridge cap bearing skips their 4 mm wide interruptions.
        zoff=[v.Point.z-RZ-fall(v.Point.x) for v in C.Vertexes]
        check(min(zoff)>=DECK-TOL and max(zoff)<=DECK+COVER+TOL,'cover setup')
        cd=m['RoofCap'].distToShape(C)[0]
        expect(cd,0,'ridge cap at '+s)
        rA=positive(m['RoofCap'],C); check(rA>0.94*RIDGE_HALF*math.sqrt(1.25)*L,'ridge cap bearing')
        ar['RoofCap/CoverBoards_'+s]=rA
        for side in ('Lo','Hi'):
            n='Verge_'+side
            contact=positive(m[n],D)
            expect(contact,faceLength*RAKE,n+' top contact '+s)
            ar[n+'/Deck_'+s]=contact
    expect(positive(m['Deck_E'],m['Deck_W']),DECK*L,'deck closed ridge seam')
    # At the ridge the cover side faces touch across full Y with shallow groove deductions, no through-seam.
    cA=positive(m['CoverBoards_E'],m['CoverBoards_W'])
    check(cA>0.95*COVER*L,'board packet closed ridge seam')
    ar['Deck_E/Deck_W']=positive(m['Deck_E'],m['Deck_W'])
    ar['CoverBoards_E/CoverBoards_W']=cA
    total=base.measure(m)
    check(not total['intersections'],'unintended intersections '+str(total['intersections']))
    return {'analysis':total,'directed_face_area_mm2':ar, 'y_mm':[ymin-VERGE,ymax+VERGE],
            'x_mm':[-TIP,TIP], 'unbraced_projection_rake_mm':VERGE}
def edits(src,m,ymin,ymax):
    faults={
      'deck_removed':lambda a:a.pop('Deck_E'),
      'rafter_support_removed':lambda a:a.pop('Rafter_E_02'),
      'lofted_deck':lambda a:a.update(Deck_E=place(a['Deck_E'],0,0,2)),
      'buried_deck':lambda a:a.update(Deck_E=place(a['Deck_E'],0,0,-2)),
      'ridge_shift':lambda a:a.update(Deck_E=place(a['Deck_E'],3,0,0)),
      'rake_shift':lambda a:a.update(Verge_Hi=place(a['Verge_Hi'],0,30,0)),
      'cover_gap':lambda a:a.update(CoverBoards_E=place(a['CoverBoards_E'],0,0,2)),
      'pitch_error':lambda a:a.update(Deck_E=place(slope(0,TIP,ymin-VERGE,ymax+VERGE,0,DECK,.51),0,0,RZ)),
      'ridge_floats':lambda a:a.update(RoofCap=place(a['RoofCap'],0,0,1)),
    }
    findings={}
    for name,fn in faults.items():
        q=dict(m);fn(q)
        try: validate(src,q,ymin,ymax)
        except ValueError as e: findings[name]=str(e)
        else: raise ValueError('Fault not rejected '+name)
    return findings

def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=False,parents=True);base.OUT=out
    report={'source_head':W14_HEAD,'source_tree':W14_TREE,'tool':App.Version()[:3],
            'occt':Part.OCC_VERSION,'source_verification':{},'measurements':{},'adopted':{},
            'studies':{},'faults':{}}
    interface={'schema_version':1,'z_up_mm':True,'rh_glb_m':'(X,Z,-Y)/1000','model_ridge_datum_mm':RZ,
        'rafter_surface':'Z = 6720 - 0.5|X|','pitch':PITCH,'eave_projection_from_nominal_wall_mm':450,
        'nominal_sidewall_x_mm':[-1140,1140],
        'verge_from_outer_rafter_mm':VERGE,'verge_from_nominal_gable_frame_mm':97.5,
        'x_edges_mm':[-TIP,TIP], 'deck_thickness_vertical_mm':DECK,'cover_thickness_vertical_mm':COVER,
        'deck_thickness_normal_mm':DECK/math.sqrt(1.25),'cover_thickness_normal_mm':COVER/math.sqrt(1.25),
        'slope_run_mm':TIP*math.sqrt(1.25),'roof_edge_z_deck_top_mm':RZ+fall(TIP)+DECK,
        'roof_edge_z_cover_top_mm':RZ+fall(TIP)+DECK+COVER,
        'maximum_ridge_top_mm':RZ+DECK+COVER+CROWN,
        'gable_trim_bottom_at_ridge_mm':RZ-RAKE_DROP,'status':'separate_isolated_reference_not_historical_or_rated',
        'variants':{}}
    # All geometry exported using the same pipeline, including standalone origin tests.
    for long in (False,True):
        L=2475+2100*long; suff='-two' if long else ''
        for stem,fn,node in [('deck-slide',deck,'Deck_Part'),('boards-slide',boards,'CoverBoards_Part'),('ridge-cap',cap,'RoofCap_Part')]:
            base.out_model(stem+suff,{node:fn(L)})
    base.out_model('rake-trim',{'Verge_Part':rake()})
    for stem,source in ASSEMBLIES.items():
        src,meta=w14.roof.upper.read_fixed(source,S)
        ymin,ymax,data=params(src)
        report['source_verification'][source]={'solids':len(src),'files':meta['files']}
        report['measurements'][source]=data
        ready={**src,**roof_parts(ymin,ymax)}
        report['adopted'][stem]=validate(src,ready,ymin,ymax)
        base.out_model(stem,ready)
        interface['variants'][stem]={'members':len(ready),'inherited_members':len(src),'new_members':len(NODES),
             'y_rafter_edges_mm':[ymin,ymax],'y_cover_edges_mm':[ymin-VERGE,ymax+VERGE],
             'y_wall_candidate_centres_mm':[ymin+37.5,ymax-37.5],
             'assembly_center_y_mm':(ymin+ymax)/2}
        if stem!='cover-one': continue
        report['faults']=edits(src,ready,ymin,ymax)
        for tag,v in [('flush',0),('wide',432.5)]:
            q={**src,**roof_parts(ymin,ymax,v,v>=RAKE)}
            # The wide precedent is a spatial comparison, not physical support approval.
            report['studies']['verge-'+tag]={'projection_mm':v,'roof_y_span_mm':ymax-ymin+2*v,
                'true_area_m2':2*TIP*math.sqrt(1.25)*(ymax-ymin+2*v)/1e6,
                'comparison_only':True}
            base.out_model('study-verge-'+tag,q)
        L=ymax-ymin+2*VERGE
        lo,hi=-L/2,L/2
        # Material comparison envelope: keep X/Y and eaves fixed, alter pitch for plant cover.
        # Original rafters/eave seats are intentionally hidden for this incompatible case.
        clean={n:s for n,s in src.items() if not n.startswith(('Rafter_', 'EaveSeat_'))}
        steeper=.8; higher=RZ+(steeper-PITCH)*TIP
        m={**clean,'Thatch_E':place(slope(0,TIP,lo,hi,0,260,steeper),0,0,higher),
           'Thatch_W':place(slope(0,TIP,lo,hi,0,260,steeper),0,0,higher,True)}
        # STEP text precision error on a 1e9 mm³ comparison solid is larger
        # than the earlier absolute volume tolerance. Bound all checks locally.
        old_equal=base.equal
        base.equal=lambda a,b:abs(a-b)<max(base.EPS,1e-10*max(abs(a),abs(b)))
        try: base.out_model('study-thatch',m)
        finally: base.equal=old_equal
        report['studies']['thatch']={'pitch':steeper,'ridge_surface_mm':higher+260,
            'eave_cover_bottom_mm':RZ+fall(TIP),'hypothesis_only':True,'original_rafters_hidden':True}
        q={**src}
        for side in ('E','W'):
            profile=[(lo,0),(hi,0),(hi,43)]
            for y in reversed(range(-1120,1200,140)):
                profile.extend(((y+17,43),(y+17,60),(y-17,60),(y-17,43)))
            profile.append((lo,43))
            vs=[V(0,y,z) for y,z in profile]
            packet=Part.Face(Part.makePolygon(vs+[vs[0]])).extrude(V(TIP,0,-TIP*PITCH))
            q['Tile_'+side]=place(packet,0,0,RZ,side=='W')
        base.out_model('study-tile',q)
        report['studies']['tile']={'pitch':.5,'rib_pitch_y_mm':140,'envelope_depth_mm':60,
             'no_layup_or_load_rating':True,'hypothesis_only':True}
        exploded={}
        for n,s in ready.items():
            if n.startswith(('Rafter_','EaveSeat_','Roof')) or n in NODES:
                dz=650 if n.startswith('Deck_') else 1080 if n.startswith('CoverBoards_') else 1450 if n=='RoofCap' else 320 if n.startswith('Verge_') else 0
                dy=(285 if n.endswith('Hi') else -285) if n.startswith('Verge_') else 0
                exploded[n]=place(s,0,dy,dz)
        base.out_model('study-exploded',exploded)
    (out/'cover-native-report.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'cover-interface.json').write_text(json.dumps(interface,indent=2)+'\n')
    print('Exact accepted parts:',{n:d['analysis']['members'] for n,d in report['adopted'].items()})
    print('CAD fault rejection messages:',report['faults'])
if __name__=='__main__': main()
