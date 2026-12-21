"""Stage 4-B reference development. Millimetres, Z up. FreeCAD 1.0."""
import sys,math,json,hashlib,itertools,subprocess
from functools import lru_cache
from pathlib import Path
ROOT_ARG, OUT=map(lambda x:Path(x).resolve(),sys.argv[1:3]); OUT.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(ROOT_ARG/'scripts/stage4b/wave7'))
from sweep import *
import Import
fixed='0779dbe3e3658d9c6899c43957f01ef4f8a538f8'
tree='45d00cf2e1d1e4bc2455baa90b2775b672bd9092'
assert subprocess.check_output(['git','-C',str(ROOT_ARG),'rev-parse',fixed+'^{tree}'],text=True).strip()==tree
docs=[COMPARE_DOC,ROOT_ARG/'assembly/stage4b-wave3/example.json']
def box(x,y,z,l,w,h): return Part.makeBox(l,w,h,V(x,y,z))
def addon(axis,sign,option):
    def px(a,b): return min(axis+sign*a,axis+sign*b)
    if option!='C': return {'plinth':box(px(-70,50),130,-150,120,140,550)}
    # Two 5 mm register strips are integral to the modeled support; no uplift fastener claimed.
    pl=box(px(-70,50),130,-150,120,140,530)
    for a,b in [(-45,-35),(35,45)]:
        pl=pl.fuse(box(px(a,b),130,380,b-a,140,5))
    return {'plinth':pl.removeSplitter(),'seat':box(px(-35,35),160,380,70,80,20)}
def shown(shapes,name):
    doc=FC.newDocument('Gate')
    for k,s in shapes.items():
        assert s.isValid() and len(s.Solids)==1,k
        obj=doc.addObject('Part::Feature','Item');obj.Label=k;obj.Shape=s
    doc.recompute()
    doc.saveAs(str(OUT/(name+".FCStd")))
    Import.export(doc.Objects,str(OUT/(name+".step")))
    FC.closeDocument(doc.Name)
    rd=Part.read(str(OUT/(name+'.step')));assert rd.isValid() and len(rd.Solids)==len(shapes)
    assert abs(rd.Volume-sum(s.Volume for s in shapes.values()))<2
    loaded=FC.openDocument(str(OUT/(name+'.FCStd')))
    assert len(loaded.Objects)==len(shapes) and all(o.Shape.isValid() for o in loaded.Objects)
    FC.closeDocument(loaded.Name)
def mesh(s):
    p,faces=s.tessellate(.75)
    return {'p':[[round(v.x,4),round(v.y,4),round(v.z,4)] for v in p],'f':faces}
def calc(s,side,axis):
    cs=[]
    for k,x in s.items():
        if moving(k)==side:
            metal='pin-' in k; cs.append((x.Volume*1e-9,x.CenterOfMass,7850 if metal else 500,metal))
    def totals(c):
        m=sum(v*r for v,_,r,_ in c);g=sum((v*r*p for v,p,r,_ in c),V())/m
        e=math.hypot(g.x-axis,g.y-200)
        return {'kg':m,'com_mm':[g.x,g.y,g.z],'offset_mm':e,'kN':m*9.80665/1000,'kNm':m*9.80665*e/1e6,'horizontal_each_kN':m*9.80665*e/1.7e6}
    return {'wood_volume_m3':sum(v for v,p,r,metal in cs if not metal),'wood_only':totals([c for c in cs if not c[3]]),'with_model_pins':totals(cs)}
def area(a,b):return face_area(a,b)
def intersect(A,B):return A.common(B).Volume if box_distance(bounds(A),bounds(B))<.001 else 0
def moved(s,offset):r=s.copy();r.translate(V(*offset));return r
report={'basis':fixed,'tree':tree,'config':{'radius_mm':25,'guide_center_gap_mm':1700,'frame':'mm Z-up','proposed_support':'C'},'modes':{}}
geoms={}
for mode,document,h in [('4200',docs[0],1800),('4600',docs[1],2000)]:
    S=read(document)
    geoms[mode]={k:mesh(v) for k,v in S.items()}
    report['modes'][mode]={}
    for option in 'ABC':
        extras={}; rec={}; report['modes'][mode][option]=rec
        for side,axis,sign in [('L',-h,1),('R',h,-1)]:
            add=addon(axis,sign,option); extras.update({side+'-'+k:v for k,v in add.items()})
            P=S[side+'-pin-0'];B=S[side+'-base'];foot=S[side+'-foot']
            pad=add.get('seat',add['plinth']);pl=add['plinth']
            ax=area(P,pad); under=area(B,pl); seat_support=sum(a.common(b).Area for a in pl.Faces for b in pad.Faces if abs(a.BoundBox.ZMin-380)<1e-5 and abs(a.BoundBox.ZMax-380)<1e-5 and abs(b.BoundBox.ZMin-380)<1e-5 and abs(b.BoundBox.ZMax-380)<1e-5) if option=='C' else None
            stats=calc(S,side,axis);F=stats['with_model_pins']['kN']*1000
            assert abs(ax-math.pi*25**2)<.01 and under>0 and (seat_support is None or seat_support>0)
            rec[side]={'contact_mm2':{'pin':ax,'seat_under':seat_support,'base':under,'foot_side':area(foot,pl)},'mean_N_mm2':{'pin':F/ax,'seat_under':None if seat_support is None else F/seat_support,'base':F/under},'mass':stats,'support_clearance_to_upper_mm':bounds(S[side+'-pin-1'])[2]-bounds(pad)[5]}
            if option!='C':continue
            # New geometry vs all existing members; finite sweep. Existing-existing continuous evidence is separate.
            rec[side]['wear']={}
            for drop in [0,1,3,5,10]:
                # Lost thickness lowers upper face; original CAD remains untouched.
                wear=box(bounds(pad)[0],160,380,70,80,20-drop)
                bad=[]; clear=[]; minboard=None
                for angle in range(0,91,2):
                    for k,s0 in S.items():
                        if moving(k)!=side:continue
                        s=moved(s0,(0,0,-drop));s.rotate(V(axis,200,0),Z,angle*sign)
                        for label,t in [('plinth',pl),('seat',wear),('upper_guide',S[side+'-bearing-1']),('lower_guide',S[side+'-bearing-0'])]:
                            v=intersect(t,s)
                            if v>.001:bad.append([angle,k,label,v])
                            if drop==0 and k!=side+'-pin-0' and label in ('plinth','seat'):
                                clear.append(s.distToShape(t)[0])
                        if k[2]=='B':minboard=bounds(s)[2] if minboard is None else min(minboard,bounds(s)[2])
                rec[side]['wear'][drop]={'intersection_over_0_001_mm3':len(bad),'first':bad[:4],'min_board_z_mm_local':minboard,'sweep_every_deg':2,'sample_new_support_clearance_mm':min(clear) if clear else None,'upper_shoulder_nominal_gap':10-drop,'upper_pin_guide_horizontal_contact_mm2_closed':area(moved(S[side+"-pin-1"],(0,0,-drop)),S[side+"-bearing-1"])}
            moving_shapes={k:s for k,s in S.items() if moving(k)==side}
            fixed_shapes={k:s for k,s in S.items() if not moving(k)}
            other={k:s for k,s in S.items() if moving(k) not in (None,side)}
            def service(states):
                faults=[]
                for dz,dy in states:
                    for k,s in moving_shapes.items():
                        shifted=moved(s,(0,dy,dz))
                        for label,t in {**fixed_shapes,**other,**add}.items():
                            v=intersect(shifted,t)
                            if v>.001:faults.append([dz,dy,k,label,v])
                return faults
            rec[side]['seat_service']={'lift_3mm':[f for f in service([(0,0),(1,0),(2,0),(3,0)])],
            'seat_slide_0_to_160mm':[[y,[(k,intersect(moved(pad,(0,-y,0)),s)) for k,s in {**fixed_shapes,'plinth':pl,**{j:moved(v,(0,0,3)) for j,v in moving_shapes.items()}}.items() if intersect(moved(pad,(0,-y,0)),s)>.001]] for y in range(0,161,5)],
            'full_leaf_lift_55_and_translate':service([(z,0) for z in range(0,56,5)]+[(55,y) for y in range(0,-311,-10)])[:12],
            'temporary_support_and_uplift_retainer':'NOT_DESIGNED; rigid CAD exercise, not lifting instructions'}
            rec[side]['fault_controls']={'seat_absent_mm2':area(P,pl),'seat_lowered_gap_mm':P.distToShape(moved(pad,(0,0,-1)))[0],
            'off_axis_bind_mm3':intersect(moved(P,(4,0,0)),S[side+'-bearing-0'])}
        for k,a in extras.items():
            for l,b in S.items():
                assert intersect(a,b)<.001,(mode,option,k,l,intersect(a,b))
        geom={**S,**extras}
        shown(geom,mode+'-'+option)
        geoms[mode+option]={k:mesh(v) for k,v in extras.items()}
    print(mode,report['modes'][mode]['C']['L']['mass'], flush=True)
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n');(OUT/'meshes.json').write_text(json.dumps(geoms,separators=(',',':')))
