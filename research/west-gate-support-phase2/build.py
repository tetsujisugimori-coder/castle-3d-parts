"""Reference geometry only, millimetres. Run with FreeCAD Python; no field work instruction."""
from pathlib import Path
import sys, math, json, itertools
from FreeCAD import Vector as V
import FreeCAD as A, Part, Import
source=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(exist_ok=True,parents=True)
Z=V(0,0,1)
def box(x,y,z,w,d,h): return Part.makeBox(w,d,h,V(x,y,z))
def cyl(x,y,z,r,h): return Part.makeCylinder(r,h,V(x,y,z))
def bounds(s):
    b=s.BoundBox;return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
def moved(s,x=0,y=0,z=0): s=s.copy();s.translate(V(x,y,z));return s
def collision(a,b):
    p,q=bounds(a),bounds(b)
    if any(min(p[i+3],q[i+3])-max(p[i],q[i]) < 0.0001 for i in range(3)):return 0.
    return a.common(b).Volume
def bearing_area(a,b,z):
    def fs(s):return [f for f in s.Faces if abs(f.BoundBox.ZMin-z)<.0001 and abs(f.BoundBox.ZMax-z)<.0001]
    return sum(f.common(g).Area for f in fs(a) for g in fs(b))
def views(S,name):
    d=A.newDocument('Gate')
    for k,s in S.items():
        assert s.isValid() and len(s.Solids)==1,(name,k,len(s.Solids))
        o=d.addObject('Part::Feature','Item');o.Label=k;o.Shape=s
    d.recompute()
    d.saveAs(str((out/(name+'.FCStd')).resolve()));Import.export(d.Objects,str((out/(name+'.step')).resolve()))
    v=sum(s.Volume for s in S.values());A.closeDocument(d.Name)
    rd=Part.read(str((out/(name+'.step')).resolve()));assert len(rd.Solids)==len(S) and abs(rd.Volume-v)<2
    d=A.openDocument(str((out/(name+'.FCStd')).resolve()))
    assert len(d.Objects)==len(S) and all(o.Shape.isValid() for o in d.Objects)
    A.closeDocument(d.Name)
def lower(x,sg,option):
    def B(a,b,y,z,dy,dz):return box(min(x+sg*a,x+sg*b),y,z,b-a,dy,dz)
    P=B(-70,50,130,-150,140,530)
    if option=='pocket':
        return {'plinth':P.fuse(B(-45,45,150,380,100,11).cut(B(-35.25,35.25,159.75,379,80.5,13))).removeSplitter(),
            'seat':B(-35,35,160,380,80,20)}
    if option=='open-rails':
        for a,b in [(-45,-35),(35,45)]:P=P.fuse(B(a,b,130,380,140,5))
        return {'plinth':P.removeSplitter(),'seat':B(-35,35,160,380,80,20)}
    # Stepped sliding seat. The undercut is open towards -Y. Rails have 0.25 mm lateral and vertical clearance.
    for a,b,c,d in [(-46,-35.25,-46,-29.25),(35.25,46,29.25,46)]:
        P=P.fuse(B(a,b,140,380,110,18)).fuse(B(c,d,140,390.25,110,7.75))
    P=P.fuse(B(-46,46,240.25,380,9.75,10)).removeSplitter()
    seat=B(-35,35,160,380,80,10).fuse(B(-29,29,160,390,80,10)).removeSplitter()
    # Lift-out keeper intentionally keyed into an open vertical socket; the inactive stop is loose by 0.25 mm.
    def keyshape(a,b,y,dy):return B(a,b,y,365,dy,25)
    K=keyshape(-34,34,132,27.75)
    P=P.cut(B(-34.25,34.25,129.9,364.75,30.1,15.25))
    pin=Part.makeCylinder(4,120,V(x-sg*69.75,143,373),V(sg,0,0))
    head=Part.makeCylinder(6,4,V(x+sg*50.25,143,373),V(sg,0,0))
    clearance=Part.makeCylinder(4.25,122,V(x-sg*70.75,143,373),V(sg,0,0))
    return {'plinth':P.cut(clearance).removeSplitter(),'seat':seat,'lower-keeper':K.cut(clearance).removeSplitter(),'keeper-peg':pin.fuse(head).removeSplitter()}
def pieces(S,side,x,sg,option='split'):
    bearing=S[side+'-bearing-1']; pin=S[side+'-pin-1']
    # Keep the historical-guide envelope, but trim Z=2146..2150 to move nominal shoulder closure to 14 mm.
    trim=bearing.common(box(x-250,100,2100,500,200,46))
    ann=cyl(x,200,2091,32,6)
    stem=cyl(x,200,2097,10,12)
    # Positive axial capture: 6 mm transverse pin through collar stem. In the normal
    # complete ring it can translate only into the existing 2 mm radial running gap.
    lock=Part.makeCylinder(3,48,V(x,176,2105),V(0,1,0))
    lockclear=Part.makeCylinder(3.15,52,V(x,174,2105),V(0,1,0))
    pin=pin.cut(cyl(x,200,2100,10.1,9)).cut(lockclear).removeSplitter()
    plug=ann.fuse(stem).cut(lockclear).removeSplitter()
    if option=='solid':return {'upper-back':trim,'upper-pivot':pin,'upper-stop':plug,'upper-lock-pin':lock}
    back=trim.common(box(x-250,200,2090,500,100,65))
    front=trim.common(box(x-250,100,2090,500,100,65))
    kk={}
    for k,(a,b,dx) in enumerate([(-110,-76,-93),(-67,-37,-52)],1):
        xx=min(x+sg*a,x+sg*b)
        # With top and bottom tabs overlapping in plan, pegs restrain front withdrawal.
        low=trim.common(box(xx,181,2100,b-a,39,23))
        high=trim.common(box(xx,181,2123,b-a,39,23))
        front=front.cut(low).fuse(high)
        back=back.cut(high).fuse(low)
        cut=cyl(x+sg*dx,200,2099,5.15,48)
        c=cyl(x+sg*dx,200,2100,5,46).fuse(cyl(x+sg*dx,200,2146,8,4)).removeSplitter()
        front=front.cut(cut);back=back.cut(cut);kk['guide-peg-'+str(k)]=c
    return {'upper-back':back.removeSplitter(),'upper-front':front.removeSplitter(),'upper-pivot':pin,'upper-stop':plug,'upper-lock-pin':lock,**kk}
def motion_key(k,side):
    return k.startswith(side+'-') and (k.split('-')[1][:1] in ('B','R') or k.endswith('pin-0') or k.endswith('upper-pivot') or k.endswith('upper-stop') or k.endswith('upper-lock-pin'))
def extents(s,z):
    return [f for f in s.Faces if abs(f.BoundBox.ZMin-z)<.0001 and abs(f.BoundBox.ZMax-z)<.0001]
def block(x,start,z):
    return box(x+start-65,138,0,130,122,z)
def mesh(s):
    vs,fs=s.tessellate(.75);return {'p':[[round(v.x,4),round(v.y,4),round(v.z,4)] for v in vs],'f':fs}
def load(path):
    d=A.openDocument(str(path.resolve()));s={o.Label:o.Shape.copy() for o in d.Objects};A.closeDocument(d.Name);return s
report={};meshes={}
for width,h in [(4200,1800),(4600,2000)]:
    raw=load(source/(str(width)+'-C.FCStd'))
    S={k:s for k,s in raw.items() if not k.endswith(('-plinth','-seat','-bearing-1','-pin-1'))}; new={}; mm={}
    for side,x,sig in [('L',-h,1),('R',h,-1)]:
        lor=lower(x,sig,'captured');up=pieces(raw,side,x,sig)
        new.update({side+'-'+k:v for k,v in {**lor,**up}.items()})
        if width==4200 and side=='L':
            for opt in ['pocket','open-rails','captured']:
                views(lower(x,sig,opt),'lower-'+opt)
            views(pieces(raw,side,x,sig,'solid'),'upper-solid')
    S.update(new)
    collisions=[]
    for (k,a),(j,b) in itertools.combinations(S.items(),2):
        if not(k in new or j in new):continue
        c=collision(a,b)
        if c>.001:collisions.append([k,j,c])
    print('nominal',width,collisions,flush=True)
    for side,x,sig in [('L',-h,1),('R',h,-1)]:
        get=lambda k:S[side+'-'+k]
        pad,pl,b,c = (get(k) for k in ('seat','plinth','upper-back','upper-stop'))
        masses=[]
        for k,s in S.items():
            if motion_key(k,side):
                m=s.Volume*1e-9*(7850 if any(y in k for y in ('pin','upper-')) else 500)
                masses.append((m,s.Solids[0].CenterOfMass))
        m=sum(i[0] for i in masses);p=sum((q*a for a,q in masses),V())/m;F=m*9.80665;e=math.hypot(p.x-x,p.y-200)
        r={'mass_kg':m,'center_mm':[p.x,p.y,p.z],'eccentric_mm':e,'gravity_kN':F/1e3,'moment_kNm':F*e/1e6,
        'reference_force_1_698m_kN':F*e/1.698e6,'notes':'Static nominal couple. Fixed guide centers Z=425 and Z=2123; no material or ground adequacy.'}
        areas=[bearing_area(get('pin-0'),pad,400),bearing_area(pad,pl,380),bearing_area(pl,get('base'),-150)]
        r.update(vertical_mm2=areas,pressures_MPa=[F/i for i in areas],floating_distance_mm=get('pin-0').distToShape(moved(pad,z=-1))[0],
                 off_axis_collision_mm3=collision(moved(get('pin-0'),x=4),get('bearing-0')))
        # Isolate translation limits of captive seat; use full-solid intersection, ignore closing clearances < tolerance as contact only.
        r['seat_absent_pin_to_platform_gap_mm']=get('pin-0').distToShape(pl)[0]
        r['upper_front_overtravel_mm3']=sum(collision(moved(get('upper-front'),y=-1),get('guide-peg-'+str(i))) for i in (1,2))
        r['seat_fault_overtravel_mm3']={k:collision(moved(pad,**o),other) for k,o,other in [
            ('forward',{'y':-1},get('lower-keeper')),('reverse',{'y':1},pl),('side',{'x':1},pl),('up',{'z':1},pl)]}
        moving={k:s for k,s in S.items() if motion_key(k,side)}
        fixed={k:s for k,s in new.items() if not motion_key(k,side)}
        upper=[get('upper-back'),get('upper-front')]
        r['wear']=[]
        for drop in [0,1,3,5,9.9,10,10.1,11,13.9,14,14.1]:
            piv=moved(get('upper-pivot'),z=-drop)
            r['wear'].append({'drop':drop,'upper_z_gap':14-drop,'upper_nominal_shaft_overlap_mm':max(0,min(46,60-drop)),
            'upper_face_mm2':sum(bearing_area(piv,br,2146) for br in upper),'upper_collision_mm3':sum(collision(piv,br) for br in upper)})
        r['guide_peg_fall_fault_intersection_mm3']={str(i):sum(collision(moved(get('guide-peg-'+str(i)),z=-1),br) for br in upper) for i in (1,2)}
        r['upper_stop_drop_with_pegged_stem_mm3']=collision(moved(c,z=-1),get('upper-lock-pin'))
        r['upper_lock_pin_escape_mm3']=sum(collision(moved(get('upper-lock-pin'),y=-4),br) for br in upper)
        r['uplift']=[{'lift':lz,'face_mm2':sum(bearing_area(moved(c,z=lz),br,2100) for br in upper),'collision_mm3':sum(collision(moved(c,z=lz),br) for br in upper)} for lz in [0,2,2.9,3,3.1,5]]
        hits=[]; o=bounds(pad)
        worn={d:pad.common(box(o[0]-1,o[1]-1,380,o[3]-o[0]+2,o[4]-o[1]+2,20-d)) for d in [1,3,5,10]}
        for drop,ang in itertools.product([0,1,3,5,10],range(0,91,2)):
            for k,s in moving.items():
                t=moved(s,z=-drop);t.rotate(V(x,200,0),Z,ang*sig)
                for j,piece in fixed.items():
                    if drop and j==side+'-seat':
                        # Wear is modeled as lost top material, not a solid pushed through the plinth.
                        piece=worn[drop]
                    vv=collision(t,piece)
                    if vv>.001:hits.append([drop,ang,k,j,vv])
        r['samples_intersection']=hits
        # Closed, laterally held in the model, two surfaces near the weight center. Above assumed Z0 base plane, not site.
        ra=get('R01');jacks={side+'-support-1':block(x,sig*550,422),side+'-support-2':block(x,sig*1300,422)}
        for idx,rr in enumerate([550,1300],3):
            jacks[side+'-support-'+str(idx)]=box(x+sig*rr-65,14,0,130,100,22)
        board_support={k:sum(bearing_area(v,moved(a,z=2),22) for j,a in moving.items() if '-B' in j) for k,v in list(jacks.items())[2:]}
        left=550;right=1300;en=sig*(p.x-x)
        r['maintenance']={'lift':2,'bearing_reaction_kN':[(right-en)*F/(right-left)/1000,(en-left)*F/(right-left)/1000],
        'com_y_inside_support_footprint':14 < p.y <260,'support_at_z422_mm2':[bearing_area(v,moved(ra,z=2),422) for v in list(jacks.values())[:2]],
        'support_at_board_z22_mm2':board_support,'transverse_front_force_fraction':(199-p.y)/(199-64),
        'no_floor_or_jacking_capacity_claim':True,'service_collisions':[]}
        for jk,jv in jacks.items():
            for sk,sv in S.items():
                if sk.endswith(side+'-R01'):continue
                sv=moved(sv,z=2) if sk in moving else sv
                vv=collision(jv,sv)
                if vv>.001:r['maintenance']['service_collisions'].append([jk,sk,vv])
        # Vertical keeper withdrawal, then seat slides with 2 mm unload; the top hold stop is still fitted.
        for label,s,steps in [('keeper-pin',get('keeper-peg'),[dict(x=sig*x0) for x0 in range(0,126,2)]),('keeper',get('lower-keeper'),[dict(y=y) for y in range(0,-63,-2)]),('seat',pad,[dict(y=y) for y in range(0,-141,-2)])]:
            for dm in steps:
                k1=moved(s,**dm)
                ob={k:v for k,v in S.items() if k not in (side+'-seat',side+'-lower-keeper',side+'-keeper-peg')}
                if label!='seat':ob[side+'-seat']=pad
                if label=='keeper-pin':ob[side+'-lower-keeper']=get('lower-keeper')
                for k2,v in {**ob,**jacks}.items():
                    if k2 in moving:v=moved(v,z=2)
                    vv=collision(k1,v)
                    if vv>.001:r['maintenance']['service_collisions'].append([label,dm,k2,vv])
        mm[side]=r
        if side=='L':
            sm={k:moved(s,z=2) if k in moving else s for k,s in S.items() if k not in (side+'-lower-keeper',side+'-keeper-peg')}
            sm[side+'-seat']=moved(pad,y=-125);sm.update(jacks)
            views(sm,str(width)+'-service')
            meshes[str(width)+'-service']={k:mesh(s) for k,s in sm.items()}
    views(S,str(width)+'-assembly')
    meshes[str(width)+'-assembly']={k:mesh(s) for k,s in S.items()}
    report[str(width)]={'nominal_new_collisions':collisions,'placements':len(S),'reused':len(raw)-8,'sides':mm}
    print(width,[(side,len(r['samples_intersection']),len(r['maintenance']['service_collisions']),r['wear'][-2:]) for side,r in mm.items()],flush=True)
(out/'measurements.json').write_text(json.dumps(report,indent=2)+'\n')
(out/'meshes.json').write_text(json.dumps(meshes,separators=(',',':')))
