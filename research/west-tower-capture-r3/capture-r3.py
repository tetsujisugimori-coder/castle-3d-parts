from pathlib import Path
import sys
helpers=Path(sys.argv[3]).read_text(encoding='utf8').split("m=read(src/'tower-full.FCStd'); assert len(m)==123")[0]
exec(compile(helpers,sys.argv[3],'exec'))
m=read(src/'tower-full.FCStd'); assert len(m)==140
old={n:s.copy() for n,s in m.items()}; C=m['W20FootCradle']; F=m['LadderFoot']; fy=bb(F)[1]; cy0,cy1=bb(C)[1],bb(C)[4]; audit={}
for side,x,rx,kx in [('L',218,211,211),('R',762,755,735.5)]:
 yy=fy+44; oldY=yy+12.5
 C=C.fuse(Part.makeCylinder(3,34,V(x,oldY,-20))).removeSplitter()
 C=C.cut(box(rx,yy-.25,2,14,25.5,12.1))
 bar=Part.makeCylinder(2.25,cy1-cy0+13,V(x,cy0-6,7),V(0,1,0)).fuse(Part.makeCylinder(3.9,2,V(x,cy0-8,7),V(0,1,0))).removeSplitter()
 keyY=cy1+3.5
 key=Part.makeCylinder(.8,10,V(x,keyY,2)).fuse(Part.makeCylinder(1.4,1.3,V(x,keyY,11))).removeSplitter()
 bore=Part.makeCylinder(2.35,cy1-cy0+2,V(x,cy0-1,7),V(0,1,0))
 C=C.cut(bore).removeSplitter()
 keeper=box(kx,yy,40,33.5,25,11).fuse(box(rx,yy,14,14,25,26)).fuse(box(rx+.25,yy,2.15,13.5,25,11.85)).removeSplitter()
 m['W21Keeper_'+side]=keeper.cut(bore).removeSplitter()
 m['W21Pin_'+side]=bar.cut(Part.makeCylinder(.85,12,V(x,keyY,1))).removeSplitter()
 m['W22Lock_'+side]=key
m['W20FootCradle']=C
pairs=list(itertools.combinations(m,2)); clashes=[(a,b,r) for a,b in pairs if (r:=vol(m[a],m[b]))>1e-4]; print('nominal',clashes,flush=True)
audit.update(count=len(m),pairs=len(pairs),nominal_overlap=clashes,foot_seat_mm2=contacts(F,C,-1),old_contact_mm2=contacts(F,old['W20FootCradle'],-1))
for side in ['L','R']:
 k='W21Keeper_'+side;p='W21Pin_'+side;l='W22Lock_'+side
 K,P,L=m[k],m[p],m[l]; ids=[k,p,l]; others={n:q for n,q in m.items() if n not in ids}
 r={'old_combined_lift_1mm_clash':sum(vol(moved(q,z=1),old['W20FootCradle']) for q in (old[k],old[p])), 'new_lift_1mm_clash':sum(vol(moved(q,z=1),C) for q in (K,P,L)), 'keeper_retention_by_pin_1mm_clash':vol(moved(K,z=1),P), 'foot_up_bearing_mm2': contacts(F,K,+1), 'bar_with_key_retract_6mm_collision':sum(vol(moved(q,y=-6),C) for q in (P,L)), 'bar_head_reverse_7mm_collision':vol(moved(P,y=7),C)}
 r["key_down_3_5mm_collision"]=vol(moved(L,z=-3.5),P); print(side,r,flush=True)
 def path(q,delta,n,fixtures):
  mx=0; fault=[]
  for i in range(n+1):
   v=moved(q,*[d*i/n for d in delta])
   for a,b in fixtures.items():
    w=vol(v,b);mx=max(w,mx)
    if w>1e-4 and len(fault)<5:fault.append([i,a,w])
  return dict(sample_count=n+1,max_collision=mx,first_faults=fault)
 r['key_service']=path(L,(0,0,11),44,{**others,k:K,p:P})
 r['bar_service']=path(P,(0,-(cy1-cy0+16),0),int(4*(cy1-cy0+16))+1,{**others,k:K})
 r['keeper_service']=path(K,(0,0,60),240,others)
 r['rung_seats_mm2']=[contacts(m[f'LadderRung_{j:02}'],m[s],-1) for j in range(1,14) for s in ['LadderStileA','LadderStileB']]
 print(side,r['key_service'],r['bar_service'],r['keeper_service'],flush=True)
 audit[side]=r
(out/'capture-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
if clashes or abs(audit['foot_seat_mm2']-audit['old_contact_mm2'])>1e-5:
 print('FAIL nominal or support',audit['foot_seat_mm2'],audit['old_contact_mm2'],flush=True);raise SystemExit(2)
outcad('tower-full',m);mesh('tower-full',m)
show={n:q for n,q in m.items() if not (n.startswith('Wall') and ('_S' in n or '_E' in n)) and n not in ['Deck_E','CoverBoards_E','RoofCap']};mesh('tower-section',show)
kit={n:q for n,q in m.items() if 'Foot' in n or 'Keeper' in n or n.startswith(('W21Pin','W22Lock'))};outcad('tower-kit',kit);mesh('tower-detail',kit)
mesh('tower-exploded',{n:(moved(q,z=70) if 'Keeper' in n else moved(q,y=-167) if 'Pin' in n else moved(q,z=24) if 'Lock' in n else q) for n,q in kit.items()})
print('Geometry candidate written',audit['count'],audit['pairs'])
