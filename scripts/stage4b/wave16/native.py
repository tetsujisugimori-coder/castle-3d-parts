"""Wave 16 measured BRep enclosure; no predecessor files are rewritten."""
import importlib.util
import itertools
import json
import math
import sys
from pathlib import Path

import FreeCAD as App
import Part

sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent
R=H.parents[2]
spec=importlib.util.spec_from_file_location('w15', H.parent/'wave15/native.py')
w15=importlib.util.module_from_spec(spec)
spec.loader.exec_module(w15)
b=w15.base
box,area,bounds,check=w15.w14.box,w15.area,w15.bounds,w15.check
V=App.Vector
SRC=R/'cad/stage4b/timber-roof-skin'
HEAD='dc80e28e1753c19680dfc91c24193ebf18e514f5'
TREE='1083fca313c022a44be1774faff0ae3fd6754a31'
TH=24
DEPTH=72
FRAME=45
E=1e-4
TYPES={}
PART_ROLES={}
def mv(s, xyz=(0,0,0), yaw=0):
    q=s.copy()
    if yaw: q.rotate(V(),V(0,0,1),90*yaw)
    q.translate(V(*xyz))
    return q
def near_box(s,t):
    a,c=bounds(s),bounds(t)
    return all(max(a[i],c[i])<min(a[i+3],c[i+3])-E for i in range(3))
def trim(s, others):
    for t in others:
        if near_box(s,t) and s.common(t).Volume>E:
            s=s.cut(t)
    return s.removeSplitter()
def cut_void(s,w,d,h,zc):
    return s.cut(box(-w/2,-1,zc,w,d+2,h)).removeSplitter()
def element(stem, role, shape):
    b.solid(shape)
    if stem in TYPES:
        b.compare_geometry(shape,[TYPES[stem]],stem)
        check(PART_ROLES[stem]==role,'role differs')
    else:
        TYPES[stem]=shape.copy()
        PART_ROLES[stem]=role
    return TYPES[stem]
def panel(w,h,style,z0,z1,mode='boards',center=0):
    outer=0 if mode in ('boards','hybrid') else 12
    lo=-w/2
    if mode=='hybrid':
        shell=box(lo,0,0,w,TH,min(950,h)).fuse(box(lo,12,min(950,h),w,TH-12,h-min(950,h))).removeSplitter()
    else: shell=box(lo,outer,0,w,TH-outer,h)
    if mode in ('boards','hybrid'):
        score=min(h,950) if mode=='hybrid' else h
        for x in range(-int(w//2)+150,int(w//2)-100,150):
            shell=shell.cut(box(x-1.5,-1,-1,3,3,score+1))
        shell=shell.removeSplitter()
    if style:
        shell=shell.cut(box(center-wd(style)/2-FRAME,-1,z0-(FRAME if style=='win' else 0),
            wd(style)+2*FRAME,TH+2,z1-z0+FRAME*(2 if style=='win' else 1))).removeSplitter()
    return shell
def wd(style): return {'door':840,'win':650}[style]
def surround(style,z0,z1,center=0):
    w=wd(style)
    q=box(center-w/2-FRAME,0,z0-(FRAME if style=='win' else 0),w+2*FRAME,DEPTH,z1-z0+FRAME*(2 if style=='win' else 1))
    return q.cut(box(center-w/2,-1,z0,w,DEPTH+2,z1-z0)).removeSplitter()
def support(w,h,style):
    # Perimeter rear Z supports separated from finish. For door omit bottom in
    # the passable width; side rails let the panel and surround contact.
    lo=-w/2
    rs=[box(lo,TH,0,40,DEPTH-TH,h),box(w/2-40,TH,0,40,DEPTH-TH,h),
        box(lo+40,TH,h-50,w-80,DEPTH-TH,50)]
    if style=='door':
        g=wd(style)/2+FRAME
        for x in (lo+40,g): rs.append(box(x,TH,0,w/2-40-g,DEPTH-TH,50))
    else: rs.append(box(lo+40,TH,0,w-80,DEPTH-TH,50))
    return rs[0].multiFuse(rs[1:]).removeSplitter()
def openings(style):
    return {'door':(0,1900),'win':(950,1470)}[style]
def expected(variant):
    return [(-1050,1050),(1050,3150)] if variant=='two' else [(-1050,1050)]
def form(src, variant, mode='boards', pattern='balanced', register=True):
    rows=expected(variant)
    low,high=rows[0][0]-90,rows[-1][1]+90
    m=dict(src); pl=[]; contracts=[]; attachments={}
    def add(stem,n,role,shape,xyz,yaw=0,attach=None):
        check(n not in m,n+' duplicated')
        if register:
            tg=element(stem,role,shape)
            pl.append(dict(stem=stem,role=role,xyz_mm=list(xyz),yaw_quarters=yaw,nodes={'Part_001':n}))
        else: tg=shape
        m[n]=mv(tg,xyz,yaw)
        if attach: attachments[n]=list(attach)
    def bay(edge,idx,floor,xyz,yaw,w,h,style):
        n=f'{edge}_{idx}_L{floor}'
        z0,z1= openings(style) if style else (0,0)
        center=240 if style=='win' and pattern=='shift' else 0
        tail=('entry' if style=='door' else 'window' if style=='win' else 'solid')+f'-{h}-{w}'
        skin='WallSkin_'+n; sub='WallSubstrate_'+n
        add('wall-panel-'+tail,skin,'wall-finish',panel(w,h,style,z0,z1,mode,center),xyz,yaw,[sub])
        add('wall-substrate-'+str(w)+'-'+str(h)+('-entry' if style=='door' else ''),sub,'wall-substrate',support(w,h,style),xyz,yaw)
        if not style: return
        frame='WallOpening_'+n
        add('wall-frame-'+style,frame,'wall-opening',surround(style,z0,z1,center),xyz,yaw,[skin])
        q=mv(box(center-wd(style)/2,-1,z0,wd(style),DEPTH+2,z1-z0),xyz,yaw)
        c=mv(Part.Vertex(V(center,0,z0)),xyz,yaw).Point
        contracts.append({'id':n,'kind':style,'side':edge,'floor':floor,'clear_width_mm':wd(style),
            'clear_height_mm':z1-z0,'sill_z_mm':xyz[2]+z0,'head_z_mm':xyz[2]+z1,
            'wall_plane_origin_mm':[c.x,c.y,c.z],'rotation_quarters_z':yaw,'mount_depth_mm':DEPTH,
            'rough_opening_width_mm':wd(style)+2*FRAME,
            'rough_opening_height_mm':z1-z0+FRAME*(2 if style=='win' else 1),
             'no_leaf_this_wave':True,'clear_bbox_mm':bounds(q),
            'wall_local_frame':{'u':'width toward positive local X', 'v':'depth inward (+local Y)', 'w':'height (+Z)'},
            'next_wave_candidates':{'mount_plane_v_mm':DEPTH,
                'pivot_local_u_v_mm':[[-wd(style)/2,DEPTH],[wd(style)/2,DEPTH]],
                'swing_radius_mm':wd(style),'inward_clearance_target_mm':wd(style)+60,
                'slide_local_u_range_mm':[-wd(style)*1.5,wd(style)*1.5],
                'motion_checked':False}})
    for i,(a,c) in enumerate(rows):
        cy=(a+c)/2
        for end,yaw in [('E',1),('W',3)]:
            x=1140 if end=='E' else -1140
            bay(end,i+1,1,(x,cy,0),yaw,1800,3000,None)
            # Upper longitudinal wall finishes at underside of girder (5600).
            style='win' if (pattern!='minimal' or (i==0 and end=='E')) else None
            bay(end,i+1,2,(x,cy,3300),yaw,1920,2300,style)
            # Floor edge between lower enclosure head and projecting floor flags.
            fbase=(x,cy,3000)
            fb=trim(mv(box(-900,0,0,1800,TH,240),fbase,yaw),src.values())
            q=mv(mv(fb,tuple(-v for v in fbase)),yaw=-yaw)
            gd='single' if variant!='two' else 'mid-left' if (i==0)==(end=='W') else 'mid-right'
            add('wall-band-floor-'+gd,f'WallBandFloor_{end}_{i+1}','wall-finish',q,fbase,yaw)
    for i,(end,y,yaw) in enumerate([('S',low,0),('N',high,2)],1):
        bay(end,i,1,(0,y,0),yaw,1800,3000,'door' if end=='S' else None)
        bay(end,i,2,(0,y,3300),yaw,1920,2100,None)
        # The girder does not carry through the middle of the gable face.
        # A separate infill spans between upper ties, without entering the side girders.
        add('wall-band-gable',f'WallBandGable_{end}','wall-finish',
            box(-960,0,0,1920,TH,180),(0,y,5600),yaw)
        # End beam (up to 5980) is the sill. Shape the soffit on actual 5:10
        # underside datum; subtract roof members in place without patching them.
        yz=V(0,y,5980)
        g=w15.prism([(-1116,0),(1116,0),(1116,182),(0,740),(-1116,182)],0,TH)
        world=mv(g,yz,yaw)
        fixed=[s for n,s in src.items() if n.startswith(('Roof','Ridge','Eave','Rafter','Deck'))]
        fitted=trim(world,fixed)
        shaped=mv(fitted,(-yz.x,-yz.y,-yz.z)); shaped=mv(shaped,yaw=-yaw)
        gsub=box(-990,TH,0,1980,40,90)
        tg=trim(mv(gsub,yz,yaw),fixed)
        tg=mv(mv(tg,(-yz.x,-yz.y,-yz.z)),yaw=-yaw)
        add('wall-gable-rail',f'WallSubstrate_Gable_{end}','wall-substrate',tg,(0,y,5980),yaw)
        add('wall-gable-skin',f'WallGable_{end}','wall-gable',shaped,(0,y,5980),yaw,[f'WallSubstrate_Gable_{end}'])
    for end,yaw in [('E',1),('W',3)]:
        # At local y=24 the soffit is 12 mm higher (X 1116). Rotated
        # extruded section then subtract the intersecting rafters/end beams.
        cy=(low+high)/2; L=high-low
        # Local Y/Z prism; build face at x=-L/2 and extrude along local x.
        p=[V(-L/2,0,0),V(-L/2,TH,0),V(-L/2,TH,382),V(-L/2,0,370)]
        q=Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(L,0,0))
        origin=(1140 if end=='E' else -1140,cy,5780)
        world=trim(mv(q,origin,yaw),[s for n,s in src.items() if n.startswith(('Roof','Rafter','Eave','Deck'))])
        q=mv(mv(world,tuple(-v for v in origin)),yaw=-yaw)
        add('wall-eave-'+('long' if variant=='two' else 'short'),'WallEave_'+end,'wall-finish',q,origin,yaw)
    return m,pl,contracts,attachments
def scale(s,k):
    t=s.copy();t.scale(k);return t
def get_box(B): return box(*(list(B[:3])+[B[i+3]-B[i] for i in range(3)]))
def overlap(s,t): return s.common(t).Volume if near_box(s,t) else 0
def require_close(a,b,tag):
    check(abs(a-b)<=E, f'{tag} value {a} != expected {b}')
def reserve_volume(row):
    return get_box(row['clear_bbox_mm'])
def validate(s,m,contract,attach,reference=None):
    check(set(s)<set(m),'inherited inventory loss')
    if reference is not None:
        check(set(reference)==set(m),'assembly inventory')
        for n,q in m.items():
            b.compare_geometry(q,[reference[n]],n+' placement/shape')
    dim={}
    for c in contract:
        q=reserve_volume(c)
        for k,t in m.items():
            check(overlap(q,t)<E,f"opening intrusion {c['id']} / {k}")
        dim[c['id']]=[c['clear_width_mm'],c['clear_height_mm']]
        bounds_q=bounds(q)
        widths=sorted([bounds_q[i+3]-bounds_q[i] for i in (0,1)])
        require_close(max(widths),c['clear_width_mm'],'opening width')
        require_close(bounds_q[5]-bounds_q[2],c['clear_height_mm'],'opening height')
    a=b.measure(m)
    check(not a['intersections'],'unintended intersections: '+str(a['intersections']))
    for n,ks in attach.items():
        for k in ks:
            check(area(m[n],m[k])>100,n+' missing independent mounting face '+k)
    # All new shapes must connect to unchanged framing by full-face contact
    # directly or via another part (does not certify fasteners).
    graph={n:set() for n in m}
    for contact,ar in a['face_contacts'].items():
        n,k=contact.split('→')
        if ar>E: graph[n].add(k);graph[k].add(n)
    reached=set(s); todo=list(s)
    while todo:
        for n in graph[todo.pop()]-reached:
            reached.add(n);todo.append(n)
    check(reached==set(m),'unsupported / no path: '+str(set(m)-reached))
    a['clear_openings_mm']=dim
    a['directed_layer_contacts_mm2']={n:{k:area(m[n],m[k]) for k in ks} for n,ks in attach.items()}
    return a
def braces(kind):
    if kind=='nuki':return box(1030,-960,4430,72,1920,100)
    yz=[(-960,3350),(-960,3460),(960,5350),(960,5240)]
    p=[V(1030,y,z) for y,z in yz]
    return Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(72,0,0))
def set_comparison(src,m,contracts):
    study={}
    for kind in ('brace','nuki'):
        q=braces(kind)
        key='StudyBrace' if kind=='brace' else 'StudyNuki'
        trial={**m,key:q}
        hits={c['id']:overlap(q,reserve_volume(c)) for c in contracts}
        hits={k:v for k,v in hits.items() if v>E}
        old={k:overlap(q,t) for k,t in m.items()}
        old={k:v for k,v in old.items() if v>E}
        # A second comparator keeps the transverse member near the post axis.
        # Its direct open volume can be clear even while obstructing the
        # explicitly reserved inside space for future joinery/access.
        centered=mv(q,(-50,0,0))
        window=next(c for c in contracts if c['id']=='E_1_L2')
        aperture=reserve_volume(window)
        in_bbox=list(window['clear_bbox_mm']);in_bbox[0]-=150
        inward=get_box(in_bbox)
        study[kind]={'opening_intersection_mm3':hits,'member_intersection_mm3':old,
            'centred_candidate':{'x_span_mm':[980,1052],'direct_mm3':overlap(centered,aperture),
                                 'opening_plus_inward_access_mm3':overlap(centered,inward),
                                 'inward_extension_mm':150},'adopted':False}
        b.out_model('study-'+kind,trial)
    q=dict(m); new=[]; vols={}
    for s in ('SW','SE','NW','NE'):
        lo=src['Post_'+s];hi=src['UpperPost_'+s];bb=bounds(hi);bb0=bounds(lo)
        peg=box(bb[0],bb[1],3000,180,180,240)
        full=lo.fuse(peg).fuse(hi).removeSplitter()
        q.pop('Post_'+s);q.pop('UpperPost_'+s)
        new.append(('StudyThrough_'+s,full))
    for n,t in new:
        vols[n]={k:overlap(t,s) for k,s in q.items() if k.startswith(('Beam_','Floor_','Wall'))}
        vols[n]={k:v for k,v in vols[n].items() if v>E}
    study['through-post']={'comparison_collisions_mm3':vols,'stock_envelope_mm':[300,300,5400],
        'lower_bearing_section_changes': 'none; G1 retains lower 300 square and upper 180 square. The no-relief condition is explicit in this comparison.', 'adopted':False}
    b.out_model('study-through-post',{**q,**dict(new)})
    return study
def emit(name,data,p): (p/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def baseline(s,v):
    ends=[-1050,1050,3150] if v=='two' else [-1050,1050]
    p={n:bounds(q) for n,q in s.items() if n.startswith(('Post_','UpperPost_','Beam_','UpperBeam_','UpperGirder_','RoofBeam_','RoofPost_','RidgePost_','EaveSeat_'))}
    low=[q for n,q in p.items() if n.startswith('Post_')]
    up=[q for n,q in p.items() if n.startswith('UpperPost_')]
    check({(x[0]+x[3])/2 for x in low}=={-1050,1050},'lower X centers')
    check({(x[1]+x[4])/2 for x in up}==set(ends),'upper Y centers')
    check({x[3]-x[0] for x in low}=={300} and {x[3]-x[0] for x in up}=={180},'measured post sections')
    check({x[2] for x in low}==({-120,0} if v=='slope' else {0}),'foundation offset')
    check({bounds(q)[5] for n,q in s.items() if n.startswith('Floor_')}=={3300},'floor')
    check({x[5] for n,x in p.items() if n.startswith('UpperGirder_')}=={5780},'girder')
    check(abs(bounds(s['RoofCap'])[5]-6808)<E,'ridge')
    for n,q in s.items():
        if n.startswith('Rafter_'):
            check(all(min(abs(z.Point.z-(6720-.5*abs(z.Point.x))),abs(z.Point.z-(6620-.5*abs(z.Point.x))))<E for z in q.Vertexes),n+' plane')
    return {'measured_frame_bounds_mm':p,'floor_top_mm':3300,'roof_top_mm':6808,'girder_top_mm':5780,'wall_outside_x_mm':[-1140,1140],
        'eaves_x_mm':[-1590,1590], 'roof_eave_over_vertical_wall_mm':450,
        'verge_mm': bounds(s['Deck_E'])[4]-max(bounds(q)[4] for n,q in s.items() if n.startswith('Rafter_'))}
def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=False,parents=True); b.OUT=out
    old_equal=b.equal;b.equal=lambda a,z:abs(a-z)<=max(E,1e-10*max(abs(a),abs(z)))
    rep={'source_head':HEAD,'source_tree':TREE,'tools':{'FreeCAD':App.Version()[:3],'OCCT':Part.OCC_VERSION},'assets':{},'faults':{},'studies':{}}
    interface={'schema_version':1,'status':'参考模型・史実／実物安全未確定','variants':{},
        'frames':{'cad':'Z-up mm','workshop':'Z-up m','glb':'(X,Z,-Y)/1000'},
        'lower_datum_mm':0,'lower_deck_exists':False,'upper_finished_floor_mm':3300,
        'upper_beam_low_mm':5400,'side_wall_girder_bottom_mm':5600,
        'upper_underside_height_by_plane_mm':'Z=6720-0.5*abs(X), less 100 at rafters',
        'door_candidate':'south generic, rotate/adapt only after terrain and access study',
        'stairs_candidate':'No demonstrated stair; survey floor partitions and beam slots; avoid x±900/0 axes and y at frame rows. No cutting of fixed floor authorised.'}
    placement={'variants':{}}
    selected=sys.argv[2] if len(sys.argv)>2 else 'all'
    for v,cnt in [('one',62),('two',97),('slope',62)]:
        if selected not in ('all',v):continue
        print('Wave16',v,'start',flush=True)
        s,meta=w15.w14.roof.upper.read_fixed('cover-'+v,SRC)
        check(len(s)==cnt,'Wave15 placements count')
        measured=baseline(s,v)
        m,pls,cs,at=form(s,v)
        rep['assets'][v]={**measured,'source_files':meta['files'],'inherited':len(s),'added':len(m)-len(s),'checks':validate(s,m,cs,at)}
        ladder=box(300,250,2820,400,530,480)
        cuts={n:overlap(ladder,q) for n,q in s.items()}
        cuts={n:vol for n,vol in cuts.items() if vol>E}
        check(cuts and all(n.startswith('Floor_') for n in cuts),'ladder candidate intersects framing')
        interface['variants'][v]={'openings':cs,
             'ladder_aperture_candidate':{'status':'volume probe only: floor not opened, ladder/clearance/guard not approved',
             'bbox_mm':bounds(ladder),'floor_derivation_needed':cuts,'foot_to_deck_mm':3300,
             'headroom':{'lower_bottom_of_occupied_floor_mm':3240,
                         'lower_crossbeam_soffit_mm':3000,
                         'upper_transverse_beam_soffit_mm':5400,'roof_varies_with_X':True}}}
        placement['variants'][v]=pls
        b.out_model('wall-'+v,m)
        print('Wave16',v,'adopted CAD verified',flush=True)
        if v!='one':continue
        for name,mode,pat in [('truewall','true','balanced'),('hybrid','hybrid','balanced'),('opening-minimal','boards','minimal'),('opening-shift','boards','shift')]:
            q,_,oc,mt=form(s,v,mode,pat,register=False)
            rep['studies'][name]={'checks':validate(s,q,oc,mt),'openings':oc}
            b.out_model('study-'+name,q)
            print('Wave16',name,'CAD comparator verified',flush=True)
        rep['studies']['structure']=set_comparison(s,m,cs)
        exploded={}
        for n,q in m.items():
            if n.startswith(('WallSkin','WallSubstrate','WallOpening','WallGable','WallEave','WallBand')):
                if 'Gable' in n: shift=(0,300 if n.endswith('N') else -300,400)
                elif n.startswith(('WallBand','WallEave')): shift=(500 if '_E' in n else -500,0,150)
                else:
                    edge=n.split('_')[1]
                    d=100 if 'Substrate' in n else 250 if 'Opening' in n else 420
                    shift={'S':(0,-d,0),'N':(0,d,0),'E':(d,0,0),'W':(-d,0,0)}[edge]
                exploded[n]=mv(q,shift)
            elif n.startswith(('Post_','UpperPost_','Beam_','UpperBeam_','UpperGirder_')):exploded[n]=q
        b.out_model('study-wall-exploded',exploded)
        test='WallSkin_E_1_L2'
        faults={
            'wall_missing':lambda q:q.pop(test),
            'wall_float':lambda q:q.update({test:mv(q[test],(0,0,1))}),
            'wall_buried':lambda q:q.update({test:mv(q[test],(-1,0,0))}),
            'gable_bad_slope':lambda q:q.update(WallGable_N=mv(q['WallGable_N'],(0,0,1))),
            'opening_dimension_bad':lambda q:q.update(WallOpening_E_1_L2=q['WallOpening_E_1_L2'].fuse(box(1068,-330,4250,72,8,520)).removeSplitter()),
            'brace_in_clear_opening':lambda q:q.update(StudyBrace=braces('brace')),
            'support_missing':lambda q:q.pop('WallSubstrate_E_1_L2'),
            'origin_shift':lambda q:q.update(WallGable_N=mv(q['WallGable_N'],(25,0,0))),
            'geometry_wrong_units':lambda q:q.update({test:scale(q[test],.001)}),
        }
        for tag,fn in faults.items():
            n=dict(m)
            fn(n)
            try:
                if tag=='brace_in_clear_opening':
                    check(overlap(n['StudyBrace'],reserve_volume(next(r for r in cs if r['id']=='E_1_L2')))<E,'brace crosses the clear window solid')
                validate(s,n,cs,at,reference=m)
            except ValueError as ex:rep['faults'][tag]=str(ex)
            else:raise ValueError(tag+' escaped')
    for stem,t in TYPES.items():
        b.out_model(stem,{'Part_001':t})
    emit('wall-native-report.json',rep,out)
    emit('wall-interface.json',interface,out)
    emit('placements.json',placement,out)
    emit('standalone-roles.json',PART_ROLES,out)
    print('Wall counts:',{v:(r['inherited'],r['added'],r['checks']['members']) for v,r in rep['assets'].items()})
if __name__=='__main__':main()
