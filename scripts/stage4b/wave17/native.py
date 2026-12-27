"""Wave17 BRep source and named assembly. Output must be a new directory."""
import importlib.util, itertools, json, math, sys
from pathlib import Path

import FreeCAD as App
import Part

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
st=importlib.util.spec_from_file_location('fixed16',HERE.parent/'wave16/native.py')
w=importlib.util.module_from_spec(st); st.loader.exec_module(w)
b=w.b; V=App.Vector; box=w.box
SRC=ROOT/'cad/stage4b/timber-wall'
HEAD='707f668db6b286b1c655e2454577aa47fb93338f'
TREE='6ed53a3f46d91b42cebbff9e7113e9f0f1ffd2e6'
EPS=1e-4
DESIGN=(180,210,800,800)
ROLES={}
MOUNTS={}
TOP=3300
def bbox(s): return b.limits(s)
def valid(ok,msg):
    if not ok:raise ValueError(msg)
def inter(a,c):
    return a.common(c).Volume if w.near_box(a,c) else 0
def pressure(a,c):
    if a.distToShape(c)[0]>1e-5: return 0
    return sum(f.common(g).Area for f in a.Faces for g in c.Faces if f.BoundBox.intersect(g.BoundBox))
def shift(s,d):
    q=s.copy();q.translate(V(*d));return q
def role(n):
    if n.startswith('OpeningFloor'):return 'opening-floor'
    if n.startswith(('Ladder','OpeningTie')):return 'ladder'
    if n.startswith(('Study','Human','Route')):return 'study'
    return 'base'
def rail(x, foot_y,top_y, bottom=40, thick=68,width=55):
    rows=[(foot_y-thick/2,bottom),(foot_y+thick/2,bottom),(top_y+thick/2,TOP),(top_y-thick/2,TOP)]
    vs=[V(x,y,z) for y,z in rows]
    return Part.Face(Part.makePolygon(vs+[vs[0]])).extrude(V(width,0,0))
def probe_bounds(bounds,zlo=3240,zhi=3300):
    x,y,x1,y1=bounds
    return box(x,y,zlo,x1-x,y1-y,zhi-zlo)
def strip_floor(src,a):
    m={};removed={}
    p=probe_bounds(a,3220,3320)
    for n,s in src.items():
        volume=inter(p,s)
        if volume>EPS:
            if n.startswith('Floor_'):
                removed[n]=volume
                bits=sorted(s.cut(p).Solids,key=lambda q:tuple(bbox(q)))
                for i,q in enumerate(bits,1):m['Opening'+n+'_'+str(i)]=q.removeSplitter()
            else:m[n]=s
        else:m[n]=s
    return m,removed
def geometry(src,a,degree=83,outer=490,with_ties=True):
    x,y,x1,y1=a; mid=(x+x1)/2
    ty=y1-40; fy=ty-(TOP-40)/math.tan(math.radians(degree))
    m,removed=strip_floor(src,a)
    # Horizontal treads, axis of the two rails interpolated at height.
    railxs=(mid-outer/2,mid+outer/2-55)
    m['LadderStileA'],m['LadderStileB']=[rail(q,fy,ty) for q in railxs]
    heights=list(range(290,3291,250))
    for i,z in enumerate(heights,1):
        ry=fy+(ty-fy)*(z-40)/(TOP-40)
        m['LadderRung_%02d'%i]=box(railxs[0]+55,ry-30,z-42,outer-110,60,42)
    m['LadderFoot']=box(railxs[0]-20,fy-58,0,outer+40,116,40)
    supports=[]
    if with_ties:
        m['OpeningTieS']=box(70,y-65,3180,760,65,60)
        q=box(70,y1-64,3165,760,835-y1+64,75)
        for k in ('LadderStileA','LadderStileB'):q=q.cut(m[k])
        m['LadderTopBracket']=q.removeSplitter()
        for k in ('OpeningTieS','LadderTopBracket'):
            for j in ('Joist_C','Joist_E'):supports.append((k,j if j in src else j+'_A'))
        for k in ('LadderStileA','LadderStileB'):
            supports.extend([(k,'LadderFoot'),(k,'LadderTopBracket')])
    for i,z in enumerate(heights,1):
        for k in ('LadderStileA','LadderStileB'):supports.append(('LadderRung_%02d'%i,k))
    return m,removed,supports,dict(angle_deg=degree,top_center_y_mm=ty,foot_center_y_mm=fy,rise_mm=3260,
      length_mm=math.hypot(3260,ty-fy),run_mm=ty-fy,outer_width_mm=outer,tread_clear_mm=outer-110,
      pitch_vertical_mm=250,pitch_along_mm=250/math.sin(math.radians(degree)),rung_top_z_mm=heights)
def audit(m,src,a,req=(),require_clear=True):
    inherited={n for n in m if n in src}; changed=set(m)-set(src)
    hits=[]
    boxes={n:bbox(q) for n,q in m.items()}
    for j,(n,s) in enumerate(m.items()):
        b.solid(s)
    for (n,s),(k,t) in itertools.combinations(m.items(),2):
        if not box_overlap(boxes[n],boxes[k]):continue
        volume=s.common(t).Volume
        if volume>EPS:hits.append([n,k,round(volume,4)])
    cut=probe_bounds(a)
    intrusion={n:round(inter(cut,t),4) for n,t in m.items() if not n.startswith('Ladder') and inter(cut,t)>EPS}
    contacts={f'{n}/{k}':round(pressure(m[n],m[k]),4) for n,k in req}
    if require_clear:
        valid(not hits,f'intersections {hits[:8]}')
        valid(not intrusion,f'aperture intrusion {intrusion}')
        valid(all(q>1 for q in contacts.values()),f'no required area: {contacts}')
    floor_seats={}
    joists={n:t for n,t in m.items() if n.startswith('Joist_')}
    for n,t in m.items():
        if not n.startswith('OpeningFloor'):continue
        floor_seats[n]={k:round(q,4) for k,j in joists.items()
            if (q:=pressure(t,j))>1}
        if require_clear:valid(bool(floor_seats[n]),n+' lacks a modeled joist face')
    for n in inherited:
        valid(m[n].isSame(src[n]),n+' inherited geometry changed')
    return dict(members=len(m),pairs=len(m)*(len(m)-1)//2,intersections=hits,open_intrusion_mm3=intrusion,
                retained=len(inherited),removed=sorted(set(src)-set(m)),new_instances=len(changed),required_contact_mm2=contacts,floor_joist_seats_mm2=floor_seats)
def plan(A,met):
    fx=(A[0]+A[2])/2
    fy,ty=met['foot_center_y_mm'],met['top_center_y_mm']
    return [(0,-1420,0),(0,-600,0),(240,-340,0),(240,235,0),(fx,235,0),
       (fx,fy-125,0),(fx,fy-125,40),
       (fx,ty-125,3300),(fx,ty-125,3400),(fx,300,3400),(fx,145,3325),(fx,-260,3300)]
def sample(rows,step=28):
    for l,r in zip(rows,rows[1:]):
        count=max(1,math.ceil(math.dist(l,r)/step))
        for j in range(count):
            yield tuple(a+(bb-a)*j/count for a,bb in zip(l,r))
    yield rows[-1]
# Part envelopes, dimensions in mm; Z origin under feet. Limbs are
# simplified clearance proxies; grasp/palm contact and foot-to-rung loads are not solved.
BODIES={
 'small':(400,210,1550,90,65),
 'reference':(490,238,1730,120,70),
 'clothed-large':(580,310,1850,130,85),
}
def human(pos, dims, climbing):
    x,y,z=pos
    shoulder,depth,h,leg,arm=dims
    shoulder_z=h*.72
    torso=box(x-shoulder/2,y-depth/2,z+h*.49,shoulder,depth,h*.32)
    head=box(x-95,y-86,z+h*.82,190,172,h*.18)
    legs=box(x-leg,y-75,z+5,leg*2,150,h*.48)
    # Forearms forward during climb; use narrower hand allowance than shoulders.
    hands=[box(x+sg*(shoulder/2-arm)-arm/2,y+depth/2,z+shoulder_z-85,arm,100,95) for sg in (-1,1)] if climbing else []
    return dict(zip(('Legs','Torso','Head','HandW','HandE'),[legs,torso,head]+hands))
def box_overlap(a,c):
    return all(max(a[i],c[i])<min(a[i+3],c[i+3])-EPS for i in range(3))
def path_audit(m,A,met):
    rows=list(sample(plan(A,met)));out={}
    occ=[(n,bbox(q),q) for n,q in m.items()]
    for name,dims in BODIES.items():
        hits=[{}, {}, {}]
        gaps=0
        for p in rows:
            stage=0 if p[2]<40 else 1 if p[2]<3299.9 else 2
            for part,e in human(p,dims,stage==1).items():
                eb=bbox(e)
                for n,qb,q in occ:
                    if not box_overlap(eb,qb):continue
                    if n.startswith(('LadderRung','LadderStile','LadderFoot')) and stage<2:
                        # Proxy limb contact: retain audit of the torso/head against ladder.
                        if part not in ('Torso','Head'):continue
                    volume=e.common(q).Volume
                    if volume>1:
                        k=f'{part}/{n}';hits[stage][k]=max(hits[stage].get(k,0),round(volume,2))
        out[name]={'directions':['approach','climb','transfer'],'count':len(rows),'peak_overlap_mm3':hits,
            'pass_by_phase':[not hit for hit in hits],
            'clearance_in_aperture_x_mm':A[2]-A[0]-dims[0]}
    return out
def slim_export(name,shapes,stand=False):
    # Numerically stable STEP comparison for oblique fasteners.
    b.out_model(name,shapes)
    if stand:ROLES[name]=role(next(iter(shapes)))
def save(p,data):p.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False,parents=True);b.OUT=out
    b.equal=lambda a,z:abs(a-z)<=max(EPS,1e-10*max(abs(a),abs(z)))
    report=dict(source_head=HEAD,source_tree=TREE,tools={'FreeCAD':App.Version()[:3],'OCCT':Part.OCC_VERSION},variants={},comparisons={},faults={})
    it=dict(schema_version=1,source_head=HEAD,source_tree=TREE,frames={'cad':'Z-up mm','workshop':'Z-up m','glb':'(X,Z,-Y)/1000'},lower_deck=False,variants={})
    cache={}
    for v in ('one','two','slope'):
        print(v,'read baseline',flush=True)
        src,meta=w.w15.w14.roof.upper.read_fixed('wall-'+v,SRC)
        print(v,'audit',flush=True)
        m,rem,contacts,met=geometry(src,DESIGN)
        counts=audit(m,src,DESIGN,contacts)
        print(v,'motion',flush=True)
        measurement=path_audit(m,DESIGN,met)
        print(v,{k:o['pass_by_phase'] for k,o in measurement.items()},flush=True)
        valid(all(measurement['reference']['pass_by_phase']), 'reference route must pass named sampled phases')
        report['variants'][v]={**counts,'removed_floor_volume_mm3':rem,'ladder':met,'motion':measurement}
        x,y,X,Y=DESIGN
        blank_lid=box(x,y,3275,X-x,Y-y,25)
        lid_intersections={n:round(inter(blank_lid,t),4) for n,t in m.items()
            if n.startswith('Ladder') and inter(blank_lid,t)>EPS}
        it['variants'][v]=dict(opening_bbox_mm=[x,y,3240,X,Y,3300],opening_board_cut_mm=[X-x,Y-y],
            opening_clearance_note="Nominal floor-board cut; stiles occupy the north edge. Use verified route envelope, not an unobstructed rectangle.",
            bearing_members=[next(j for j in src if j in (name,name+'_A')) for name in ('Joist_C','Joist_E')]+['OpeningTieS','LadderTopBracket'],lower_pad_datum_mm=0,local_ground_not_verified=True,
            trajectory_mm=plan(DESIGN,met),ladder=met,
            lid_candidate={'hinge_axis_mm':[[x,Y,3300],[X,Y,3300]], 'axis_role':'candidate; collision/latching/operation not tested',
               'closed_leaf_volume_reference_mm':[x,y,3275,X,Y,3300],
               'reserved_operating_region_mm':[x,y,3300,X,Y,3890],
               'closure_during_access':False,'test_against_route_required':True,
               'full_flush_leaf_feasible_as_modelled':False,'flush_leaf_negative_intersections_mm3':lid_intersections,
               'next_candidates':['notched lid with guarding','raised cover','offset ladder or upper treads']},
            doors_windows={'wave16_opening_interface':'../timber-wall/wall-interface.json','status':'poses and movement deferred'})
        slim_export('ladder-'+v,m)
        cache[v]=(src,m)
    src,full=cache['one']
    for label,a,degree,outer,ties in [
     ('minimal',(300,250,700,780),83,360,False),('steep',DESIGN,88,490,True),
     ('stair',DESIGN,62,490,True),('open-no-ties',DESIGN,83,490,False),('board-aligned',(180,300,800,900),83,490,False)]:
        m,rem,req,met=geometry(src,a,degree,outer,ties)
        report['comparisons'][label]={**audit(m,src,a,req,False),'opening_mm':[a[2]-a[0],a[3]-a[1]],'ladder':met,
                'motion':path_audit(m,a,met), 'method': 'straight incline occupancy surrogate, steps not modeled' if label=='stair' else 'CAD ladder'}
        if label not in ('board-aligned','open-no-ties'):slim_export('study-'+label,m)
    local={'ladder-stile':'LadderStileA','ladder-rung':'LadderRung_01','ladder-top-bracket':'LadderTopBracket',
      'ladder-foot':'LadderFoot','opening-south-tie':'OpeningTieS'}
    for n in full:
        if n.startswith('OpeningFloor'):local[n.replace('OpeningFloor_','opening-floor-').replace('_','-')]=n
    for stem,n in local.items():
        q=full[n]; bb=bbox(q); MOUNTS[stem]={'source_node':n,'assembly_translation_mm':bb[:3]}
        slim_export(stem,{n:shift(q,[-i for i in bb[:3]])},True)
    access={n:q for n,q in full.items() if role(n) in ('ladder','opening-floor')}
    slim_export('ladder-kit-one',access)
    exploded={n:shift(q,(350 if n.startswith('OpeningFloor') else -350,0,0)) for n,q in access.items()}
    slim_export('study-exploded',exploded)
    section={n:q for n,q in full.items() if n.startswith(('Joist_C','Joist_E','Beam_','Ladder','Opening'))}
    for tag,p in zip(('Approach','Climb','Exit'),[(240,235,0),(490,450,1800),(490,145,3325)]):
        for n,q in human(p,BODIES['reference'],False).items(): section[f'Human{tag}{n}']=q
    slim_export('study-section',section)
    ca=cache['one'][0];m,_,req,_=geometry(ca,DESIGN)
    for tag in ('rung_missing','frame_foot_shift','legacy_floor_replaced','unit_or_dimension_wrong'):
        q=dict(m)
        if tag=='rung_missing':q.pop('LadderRung_01')
        if tag=='frame_foot_shift':q['LadderFoot']=shift(q['LadderFoot'],(0,0,-1))
        if tag=='legacy_floor_replaced':q['Floor_06']=ca['Floor_06']
        if tag=='unit_or_dimension_wrong':q['LadderRung_01']=shift(q['LadderRung_01'],(0,1000,0))
        try:audit(q,ca,DESIGN,req)
        except (KeyError,ValueError) as e:report['faults'][tag]=str(e)
        else:raise ValueError(tag+' escaped')
    save(out/'cad-report.json',report);save(out/'ladder-interface.json',it)
    save(out/'standalone-roles.json',ROLES);save(out/'standalone-placements.json',MOUNTS)
    for a,v in report['variants'].items():print(a,v['members'],v['retained'],v['intersections'],{k:o['pass_by_phase'] for k,o in v['motion'].items()})
if __name__=='__main__':main()
