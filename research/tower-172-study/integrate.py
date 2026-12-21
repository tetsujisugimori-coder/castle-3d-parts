"""Castle West Tower I–M; geometric reference model, never for construction."""
from pathlib import Path
exec(compile(Path(__file__).with_name("support.py").read_text(), "support.py", "exec"))
old=read(src/'tower-full.FCStd')
assert len(old)==142
m=dict(old); audit={}
g=lambda z,x,y,l,w,h: box(x,y,z,l,w,h)
for side,x in [('L',100),('R',753)]:
 upper=g(3100,x,735,47,165,65)
 lower=g(3060,x,835,47,65,40)
 m['W23UpperSeat_'+side]=upper.fuse(lower).removeSplitter()
# Keep the baseline removable pin/key space clear at lower stair foot; stepping surface stops at its perimeter.
for i in range(12):
 x=-1068+178*i
 q=box(x,-1040,-42,178,2108,42)
 for n,t in old.items():
  if vol(q,t)>1e-4:q=q.cut(t).removeSplitter()
 clearance=box(206,274,-43,568,170,44)
 if vol(q,clearance)>1e-4:q=q.cut(clearance).removeSplitter()
 if len(q.Solids)==1:m[f'W23LowerFloor_{i+1:02}']=q
 else:
  for j,s in enumerate(q.Solids,1):m[f'W23LowerFloor_{i+1:02}_{j}']=s
# Identical six primary joists on two parallel girders and six dedicated pads. Cut back near corner pedestals only.
for i,y in enumerate([-910,-550,-220,120,540,810],1):
 q=box(-1068,y,-109,2136,60,67)
 for n,t in old.items():
  if vol(q,t)>1e-4:q=q.cut(t).removeSplitter()
 assert len(q.Solids)==1
 m[f'W23LowerJoist_{i:02}']=q
for side,x in [('W',-450),('E',938)]:
 m['W23LowerGirder_'+side]=box(x-60,-875,-239,120,1750,130)
 for j,y in enumerate([-750,0,750],1):
  m[f'W23LowerStone_{side}{j}']=box(x-84,y-84,-385,168,168,146)
# Remove tiny rectangular corner residues adjacent to posts only if robust clear rectangular planks remain (implemented by per-board solids above).
assert all(s.isValid() and len(s.Solids)==1 for s in m.values())
overlaps=[(a,b,v) for a,b in itertools.combinations(m,2) if (v:=vol(m[a],m[b]))>1e-4]
audit['count']=len(m);audit['prior_count']=len(old);audit['pairs']=len(m)*(len(m)-1)//2; audit['overlaps']=overlaps
print('overlap',len(m),overlaps,flush=True)
assert not overlaps
new={k:v for k,v in m.items() if k not in old}
directed={}
def seat(a,b):return round(contacts(m[a],m[b],-1),6)
def chain(top,base):
 result={s:{t:mm for t in base if (mm:=seat(s,t))>0} for s in top}
 assert all(result.values()),result
 directed.update(result)
g1=[n for n in m if 'LowerFloor' in n]
g2=[n for n in m if 'LowerJoist' in n]
g3=[n for n in m if 'LowerGirder' in n]
g4=[n for n in m if 'LowerStone' in n]
chain(g1,g2);chain(g2,g3);chain(g3,g4)
chain(['LadderTopBracket'],['W23UpperSeat_L','W23UpperSeat_R'])
chain(['W23UpperSeat_L','W23UpperSeat_R'],['Beam_N'])
chain(['Beam_N'],['Post_NW','Post_NE'])
chain(['Post_NW','Post_NE'],['W20Base_Post_NW','W20Base_Post_NE'])
chain(['W20Base_Post_NW','W20Base_Post_NE'],['W21Pad_Base_Post_NW','W21Pad_Base_Post_NE'])
chain(['LadderStileA','LadderStileB'],['LadderFoot','LadderTopBracket'])
chain(['LadderFoot'],['W20FootCradle']);chain(['W20FootCradle'],['W20FootStone'])
chain(['W20FootStone'],['W21Pad_FootStone'])
assert all(bb(m[n])[2]==-385 for n in g4+['W21Pad_Base_Post_NW','W21Pad_Base_Post_NE','W21Pad_FootStone'])
audit['vertical_contacts_mm2']=directed
audit['top_seat_missing_fault']={side:round(contacts(m['LadderTopBracket'],moved(m['W23UpperSeat_'+side],z=-1),-1),6) for side in ['L','R']}
audit['deck_top_mm']=0; audit['threshold_top_mm']=bb(m['Sill'])[5];audit['floor_top_patch_mm2']=sum(f.Area for n in g1 for f in m[n].Faces if abs(bb(f)[2])<E and abs(bb(f)[5])<E and f.normalAt(0,0).z>.9)
# Physical dimensions of two clear rectangular standing zones, not humanoid clearance or stairs simulation.
for tag,B in {'entry':(-300,-1045,.5,600,750,1750),'lower_approach':(250,-295,.5,240,570,1750),'upper_south_landing':(302,-450,3300.5,376,650,1750)}.items():
 q=box(*B);audit['clearance_'+tag]={'shape_mm':B,'collisions':[n for n,s in m.items() if vol(q,s)>1e-4]}
audit['lower_locks_zlift_control_mm3']={side:sum(vol(moved(m[p+'_'+side],z=1),m['W20FootCradle']) for p in ('W21Keeper','W21Pin','W22Lock')) for side in ['L','R']}
# Half area contact controls; intervals here are not proof of real joint strength.
audit['concept_loads']={'arbitrary_vertical_example_kN':1,'upper_seats_equal_share_kN_if_assumed':[.5,.5],'distribution_not_calculated':True,'lower_floor_equal_girder_split_kN_if_assumed':[.5,.5],'no_claims':'actual distribution, contact pressure, horizontal forces, vibration, anchorage, material capacity, sealing and habitability not tested'}
audit['unchanged_old_shapes_exact_in_memory']=len(old)
audit['sill_interior_edge_y_mm']=bb(m['Sill'])[4]
audit['lower_floor_actual_touch_sill_edge_mm2']=round(sum(contacts(m[n],m['Sill']) for n in g1),6)
audit['open_issues']=['Upper seat is dry bearing: extraction sequence and horizontal anchorage unsolved','Whole flight user clearance and reassembly untested','Floor is a reference independent deck, not field-ready historic detail; top-level opening perimeter degrades final landing safety','Existing prior roof, walls, and contacts preserved; not audited here as a complete assembly graph','No field load, wear, seismic, or durability test']
print('contacts',json.dumps(directed),flush=True)
(out/'tower-iz-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
geometry=[{'part_id':n,'role':role(n),'bounds_mm':bb(q),'volume_mm3':q.Volume,'vertical_contacts_mm2':directed.get(n,{})} for n,q in m.items()]
(out/'component-geometry.json').write_text(json.dumps(geometry,indent=2)+'\n')
outcad('tower-full',m);mesh('tower-full',m)
section={n:q for n,q in m.items() if not (n.startswith('Wall') and ('_S' in n or '_E' in n)) and n not in ['Deck_E','CoverBoards_E','RoofCap']}
mesh('tower-section',section)
kit={n:q for n,q in m.items() if 'Ladder' in n or 'Keeper' in n or n.startswith(('W21Pin','W22Lock','W23UpperSeat')) or n in ('Beam_N','Joist_C','Joist_E')}
mesh('tower-detail',kit)
delta={'LowerFloor':360,'LowerJoist':210,'LowerGirder':85,'LowerStone':-200}
def displace(k,s):
 for a,d in delta.items():
  if a in k:return moved(s,z=d)
 return s
baserel={k:q for k,q in m.items() if (k in new and 'UpperSeat_' not in k) or 'Pad' in k or k in ('LadderFoot','W20FootCradle','Sill')}
mesh('tower-exploded',{k:displace(k,q) for k,q in baserel.items()})
print('Geometry candidate written.',flush=True)
