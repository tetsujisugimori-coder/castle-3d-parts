"""FreeCAD model-only reference; no strength or field-design claim."""
import json, math,itertools,sys
from pathlib import Path
import FreeCAD as A,Part
V=A.Vector
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
E=1e-5
def box(x,y,z,l,w,h):return Part.makeBox(l,w,h,V(x,y,z))
def read(p):
 d=A.openDocument(str(p)); m={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>E};A.closeDocument(d.Name);return m
def bb(q):
 b=q.BoundBox;return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)
def moved(s,x=0,y=0,z=0):t=s.copy();t.translate(V(x,y,z));return t
def near(a,b,eps=E):return all(max(a[i],b[i])<=min(a[i+3],b[i+3])+eps for i in range(3))
def vol(a,b):return a.common(b).Volume if near(bb(a),bb(b),-E) else 0.
def contacts(a,b,zdir=None):
 if not near(bb(a),bb(b)):return 0.
 u=0.
 for f,g in itertools.product(a.Faces,b.Faces):
  if not near(bb(f),bb(g)):continue
  p,q=f.normalAt(0,0),g.normalAt(0,0)
  if p.dot(q)<-.9999 and (zdir is None or p.z*zdir>1e-4):u+=f.common(g).Area
 return u
def sig(q):
 c=tuple(sum(getattr(s.CenterOfMass,k)*s.Volume for s in q.Solids)/q.Volume for k in ("x","y","z"));return bb(q)+(q.Volume,)+c
def outcad(stem,items):
 d=A.newDocument('TowerReference'); features=[]
 for name,q in items.items():
  o=d.addObject('Part::Feature',name);o.Label=name;o.Shape=q;features.append(o)
 d.recompute(); d.saveAs(str(out/(stem+'.FCStd'))); Part.export(features,str(out/(stem+'.step')))
 A.closeDocument(d.Name)
 copy=read(out/(stem+'.FCStd')); assert list(copy)==list(items);
 for n,q in items.items():
  a,b=sig(q),sig(copy[n]); assert all(abs(x-y)<max(.005,abs(y)*1e-8) for x,y in zip(a,b)),(n,a,b)
 q=Part.read(str(out/(stem+'.step'))); wanted=sorted((sig(s) for t in items.values() for s in t.Solids), key=lambda x:tuple(round(i,4) for i in x));got=sorted((sig(s) for s in q.Solids),key=lambda x:tuple(round(i,4) for i in x))
 assert len(wanted)==len(got)
 assert all(all(abs(a-b)<max(.005,abs(b)*1e-8) for a,b in zip(i,j)) for i,j in zip(wanted,got))
def role(n):
 return ('new-stone' if n.startswith('W21Pad') or 'Stone' in n or 'Base' in n else 'new-wood' if n.startswith('W21') or 'Cradle' in n else 'ladder' if n.startswith('Ladder') else 'wall' if n.startswith('Wall') else 'sill' if 'Sill' in n or n in ('SeatE','SeatW') else 'roof' if any(x in n for x in ['Roof','Rafter','Deck','Verge','Cover','Eave','Ridge','Gable']) else 'floor' if 'Floor' in n else 'frame')
def mesh(stem,items):
 data=[]
 for n,q in items.items():
  v,t=q.tessellate(.12);data.append(dict(name=n,role=role(n),vertices=[[w.x/1000,w.y/1000,w.z/1000] for w in v],faces=t,bounds_mm=bb(q)))
 (out/(stem+'.mesh.json')).write_text(json.dumps(data))
m=read(src/'tower-full.FCStd'); assert len(m)==123
old={k:v.copy() for k,v in m.items()}; mods={}; audit={}
# AH model terrain interface: separate dry set pads under the eight existing local supports.
ends=[n for n in m if n.startswith('W20Base_') or n in ('W20FootStone','W20SillStoneW','W20SillStoneE')]
for n in ends:
 x,y,z,X,Y,Z=bb(m[n]); assert abs(z+320)<E
 mods['W21Pad_'+n[3:]]=box(x-18,y-18,z-65,X-x+36,Y-y+36,65)
audit['foundation_top_contact_mm2']={n:contacts(m[n],mods['W21Pad_'+n[3:]],-1) for n in ends}
assert len(ends)==9 and min(audit['foundation_top_contact_mm2'].values())>0
# AI Removable mock keeper with explicit small cylindrical nominal attachment interfaces.
base=m['W20FootCradle']
foot=m['LadderFoot']; fy=bb(foot)[1]; y=fy+44
pins=[]
for label,px,lx,sx in [('L',218,211,211),('R',762,735.5,755)]:
 head=box(lx,y,40,33.5,25,11)
 stem=box(sx,y,14,14,25,26)
 pin=Part.makeCylinder(3,46,V(px,y+12.5,-20))
 keep=head.fuse(stem).removeSplitter()
 mods['W21Keeper_'+label]=keep.cut(pin)
 mods['W21Pin_'+label]=pin
 base=base.cut(pin)
 pins.append(pin)
m['W20FootCradle']=base
audit['ladder_underseat_mm2']=contacts(foot,base,-1)
audit['ladder_keep_up_mm2']={k:contacts(foot,s,+1) for k,s in mods.items() if 'Keeper' in k}
audit['ladder_lift_1mm_collision_mm3']={k:vol(moved(foot,z=1),s) for k,s in mods.items() if 'Keeper' in k}
audit['ladder_side_1mm_collision_mm3']={str(i):vol(moved(foot,x=i),base) for i in [-1,1]}
audit['ladder_pin_axial_note']='pins are nominal interfaces, fastening/pull-out capacity not tested'
assert min(audit['ladder_keep_up_mm2'].values())>0 and min(audit['ladder_lift_1mm_collision_mm3'].values())>0
assert audit['ladder_underseat_mm2']==contacts(foot,old['W20FootCradle'],-1)
# AJ From unchanged verge underside (z=6605 - |x|/2) to matching beam top at z=5980.
for ns,verge,beam,y0,y1 in [('N','Verge_Hi','RoofBeam_N',1060,1237.5),('S','Verge_Lo','RoofBeam_S',-1237.5,-1060)]:
 for ew,abslo,abshi in [('E',1120,1140),('W',1120,1140)]:
  xa,xb=(abslo,abshi) if ew=='E' else (-abshi,-abslo)
  zz=lambda x:6605-.5*abs(x)
  pts=[V(xa,y0,5980),V(xb,y0,5980),V(xb,y0,zz(xb)),V(xa,y0,zz(xa))]
  q=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,y1-y0,0))
  name=f'W21VergeLedger_{ns}{ew}'
  mods[name]=q
  lining='WallEave_'+ew
  clash=vol(m[lining],q)
  if clash>1e-4:
   m[lining]=m[lining].cut(q).removeSplitter()
  audit[name+'_old_cladding_control_mm3']=clash
  u=contacts(m[verge],q,-1);b=contacts(q,m[beam],-1)
  audit[name]={'verge_bearing_mm2':u,'beam_seat_mm2':b,'gap_1mm_bearing':contacts(m[verge],moved(q,z=-1),-1)}
  assert u>0 and b>0 and audit[name]['gap_1mm_bearing']<=E,(name,audit[name])
m.update(mods)
audit['collisions']=[(a,b,v) for a,b in itertools.combinations(m,2) if (v:=vol(m[a],m[b]))>1e-4]
audit['counts']={'original':len(old),'edited':sum(1 for n in old if abs(old[n].Volume-m[n].Volume)>1e-4),'added':len(mods),'current':len(m),'pairs':len(m)*(len(m)-1)//2}
audit['reference_plane_mm']=-385.
audit['ground_pad_gap_1mm_mm2']=contacts(m[ends[0]],moved(mods['W21Pad_'+ends[0][3:]],z=-1),-1)
audit['rung_seats_mm2']=[contacts(m[f'LadderRung_{j:02}'],m[s],-1) for j in range(1,14) for s in ['LadderStileA','LadderStileB']]
audit['normal_floor_opening_envelope_mm3']=sum(vol(q,box(302,215,3240,376,520,60)) for n,q in mods.items())
audit['warnings']=['Bench plane, not site or strength.', 'Dry supports do not establish lateral anchorage.', 'Existing lower-level full flooring and continuous access envelope are unverified.', 'Four new seats require local notches in two reference eave linings; not retained as a field/rain design. Fastening/removal/continuous motion are untested.']
(out/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
assert not audit['collisions'],audit['collisions']
assert audit['ground_pad_gap_1mm_mm2']<=E and len(audit['rung_seats_mm2'])==26 and min(audit['rung_seats_mm2'])>0
outcad('tower-full',m);mesh('tower-full',m)
section={n:q for n,q in m.items() if not (n.startswith('Wall') and ('_S' in n or '_E' in n)) and n not in ['Deck_E','CoverBoards_E','RoofCap']}
mesh('tower-section',section)
det={n:q for n,q in m.items() if n in mods or 'Cradle' in n or n in ['LadderFoot','SeatW','SeatE','Sill','Verge_Lo','Verge_Hi','RoofBeam_N','RoofBeam_S']}
outcad('tower-kit',det); mesh('tower-detail',det)
baseview={n:q for n,q in det.items() if bb(q)[5]<200}
mesh('tower-x490-section',baseview);mesh('tower-exploded',{n:(moved(q,z=55) if 'Keeper' in n else moved(q,z=125) if 'Pin' in n else q) for n,q in baseview.items()})
print('PASS',audit['counts'],audit['ladder_keep_up_mm2'])
