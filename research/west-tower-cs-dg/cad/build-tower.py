"""Historic reference-model experiment, not a structure or stair for construction."""
import FreeCAD as A,Part,csv,hashlib,itertools,json,math,sys
from pathlib import Path
root=Path(sys.argv[1]); outf=Path(sys.argv[2]);outf.mkdir(parents=True,exist_ok=True)
source=root/'cad/results/Tower-CC-A-KeyPocket.FCStd'; v=A.Vector
def box(x,y,z,l,w,h):return Part.makeBox(l,w,h,v(x,y,z))
def bb(s):
 b=s.BoundBox;return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
def shape_map(doc):return {o.Name:o.Shape.copy() for o in doc.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-6}
def add(doc,id,s,role):
 o=doc.addObject('Part::Feature',id);o.Shape=s;o.addProperty('App::PropertyString','ResearchRole','Reference');o.ResearchRole=role
 return o
def pvol(a,b):
 A0=bb(a);B0=bb(b)
 if any(min(A0[k+3],B0[k+3])-max(A0[k],B0[k])<1e-7 for k in range(3)):return 0.
 return a.common(b).Volume
def check(shapes):
 info=[[a,b,round(w,5)] for (a,x),(b,y) in itertools.combinations(shapes.items(),2) if (w:=pvol(x,y))>1e-3]
 return dict(shapeCount=len(shapes),solids=sum(len(s.Solids) for s in shapes.values()),invalid=[n for n,s in shapes.items() if not s.isValid()],positiveOverlaps=info)
before=hashlib.sha256(source.read_bytes()).hexdigest();base=A.openDocument(str(source));Q=shape_map(base)
assert len(Q)==178
scheme={}
for suffix in ('NW','NE','SW','SE'):
 post=Q['Post_'+suffix];x,y,z,l,w,h=bb(post)
 assert abs(z)<1e-5 and abs(l-x-300)<1e-5 and abs(w-y-300)<1e-5
 ext=box(x,y,-450,l-x,w-y,450)
 base.getObject('Post_'+suffix).Shape=post.fuse(ext).removeSplitter()
 for n in ('W20Base_Post_','W21Pad_Base_Post_'):base.removeObject(n+suffix)
 scheme[suffix]=dict(insertedMm=450,toePlaneMm=-450,contactAreaProxyMm2=(l-x)*(w-y),historicDepth=None,soilCapacity=None)
base.recompute()
base.Label='West Tower B whole model + historic A stair retained for comparison'
base.saveAs(str(outf/'WestTower-B-Baseline.FCStd'))
B=shape_map(base); baseline=check(B)
ground=A.newDocument('SoilReferences')
for suffix,datum in scheme.items():
 x,y,*_=bb(B['Post_'+suffix]);x+=150;y+=150
 ring=box(x-280,y-280,-450,560,560,450).cut(box(x-150,y-150,-451,300,300,452))
 add(ground,'SoilDomain_'+suffix,ring,'reference perimeter only; not measured soil or building member')
 add(ground,'SoilToe_'+suffix,box(x-280,y-280,-515,560,560,65),'conceptual toe datum only')
ground.recompute();ground.saveAs(str(outf/'B-Soil-Proxies.FCStd'));A.closeDocument(ground.Name)
# Candidate D: two opposing steep flights, new opening and provisional load receivers.
remove=set()
for n in B:
 if n.startswith(('Ladder','ANShearKey','BReceiver','W20Foot','W21Pad_Foot','W21Keeper','W21Pin','W22Lock','OpeningTie')) or n=='Joist_C':remove.add(n)
for n in sorted(remove):base.removeObject(n)
# Old foot slots in lower floor were voids, not usable stairs; rejoin to original nominal strip only.
for i in (9,10):
 n=f'W23LowerFloor_{i:02}'
 orig=[m for m in B if m.startswith(n+'_')]
 if len(orig)==2:
  q=[bb(B[k]) for k in orig];lo=[min(c[k] for c in q) for k in range(3)]; hi=[max(c[k] for c in q) for k in range(3,6)]
  for k in orig:base.removeObject(k)
  q=box(*lo,*[hi[k]-lo[k] for k in range(3)])
  for part,member in B.items():
   if part.startswith(('W20Base_Pier_','Pier_')) and pvol(q,member)>1e-6:q=q.cut(member)
  add(base,n,q.removeSplitter(),'old ladder-foot slot infill with clearance around retained piers')
opening=(-615,-770,1230,1590); X,Y,W,L=opening
cutout=box(X,Y,3239,W,L,62)
modified=[]
for n,q in B.items():
 if n not in remove and n.startswith(('Floor_','OpeningFloor_')):
  sq=q.cut(cutout).removeSplitter()
  if sq.Volume<q.Volume-1e-3:
   base.getObject(n).Shape=sq;modified.append(n)
# Narrow bearing members immediately outside the open rectangle, at the old joist depth.
for n,p in {'CS_Trimmer_W':(-725,-770,3060,110,1590,180),'CS_Trimmer_E':(615,-770,3060,110,1590,180),'CS_Header_S':(-830,-830,3060,1660,60,180),'CS_Header_N':(-830,820,3060,1660,15,180)}.items():
 q=box(*p)
 if n.startswith('CS_Trimmer'):
  retained=B['Girder_C']
  q=q.cut(retained).removeSplitter()
 add(base,n,q,'geometric receiver with geometric clearance; notch strength and fit unverified')
# Nineteen equal rises reach existing top floor datum. Uppermost level is the old floor outside opening.
rise=3300/19; tread=145.; fl=[]
for i in range(1,10):
 y=-720+(i-1)*tread; z=i*rise
 fl.append((f'CS_Tread_L{i:02}',-590,y,z,485))
for i in range(10,19):
 y=460-(i-10)*tread; z=i*rise
 fl.append((f'CS_Tread_R{i:02}',105,y,z,485))
for n,x,y,z,w in fl:
 add(base,n,box(x,y,z-45,w,tread,45),'tread envelope; not executable construction')
add(base,'CS_HalfLanding',box(-590,605,9*rise-45,1180,205,45),'half landing envelope; insufficient turning allowance may remain')
# Tracks under treads: demonstrate support paths as separate solids; report contacts/crossings, no safety.
for side,x0,idx in [('L',-590,0),('R',105,1)]:
 for suffix,x in [('a',x0),('b',x0+425)]:
  for j,(n,_,y,z,_) in enumerate([a for a in fl if ('_'+side) in a[0]]):
   add(base,f'CS_Block_{side}{suffix}_{j+1:02}',box(x,y,z-130,60,tread,85),'receiver study block only; not physically linked stringer or installed support')
base.recompute()
base.Label='West Tower B + installed stair D (geometry only; independent failures retained)'
code=base
C=shape_map(base);study=check(C)
poses=[]
# Swept bounding envelopes at 20mm-ish interpolation as a conservative geometric check, not biomechanics.
anchors=[(-350,y+tread/2,z) for _,_,y,z,_ in fl[:9]]+[(-350,705,9*rise),(350,705,9*rise)]+[(350,y+tread/2,z) for _,_,y,z,_ in fl[9:]]+[(350,-900,3300)]
# Lower bound: omit the whole stair assembly; retain surrounding structure.
# Separate all-solid control keeps the assembly so intended support must be interpreted independently.
components={n:s for n,s in C.items() if not n.startswith(('CS_Tread','CS_Block','CS_HalfLanding'))}
for h,w,d in ((1500,380,260),(1700,440,300),(1850,500,330)):
 result=[];assembly_result=[];step=0
 for P,Q0 in zip(anchors,anchors[1:]):
  N=max(1,math.ceil(math.dist(P,Q0)/24))
  for k in range(N+1):
   t=k/N;x,y,z=(P[i]+t*(Q0[i]-P[i]) for i in range(3))
   env=box(x-w/2,y-d/2,z+1,w,d,h)
   coll=[name for name,member in components.items() if pvol(env,member)>1e-3]
   if coll:result.append([step,round(x,2),round(y,2),round(z,2),coll])
   extra=[name for name,member in C.items() if name not in components and pvol(env,member)>1e-3]
   if coll or extra:assembly_result.append([step,round(x,2),round(y,2),round(z,2),coll+extra])
   step+=1
 poses.append(dict(bodyHeightMm=h,widthMm=w,depthMm=d,poses=step,collisions=result,allSolidEnvelopeOverlaps=assembly_result))
base.saveAs(str(outf/'WestTower-B-Installed-D.FCStd'))
Part.export([o for o in base.Objects if hasattr(o,'Shape') and not o.Shape.isNull()],str(outf/'WestTower-B-Installed-D.step'))
reloaded=Part.read(str(outf/'WestTower-B-Installed-D.step'))
assert reloaded.isValid() and len(reloaded.Solids)==study['solids']
meshes=[]
for n,s in C.items():
 vs,fs=s.tessellate(.35)
 role='new-stone' if ('Stone' in n or 'Pad' in n) else 'new-wood' if n.startswith('CS_') else 'floor' if 'Floor' in n else 'frame'
 meshes.append(dict(name=n,role=role,vertices=[list(i) for i in vs],faces=[list(i) for i in fs]))
(outf/'mesh-tower.json').write_text(json.dumps(meshes,separators=(',',':')))
with (outf/'Part-Schedule.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['research_part_id','x0_mm','y0_mm','z0_mm','x1_mm','y1_mm','z1_mm','volume_mm3'])
 for n,s in C.items():w.writerow([n,*[round(v,4) for v in bb(s)],round(s.Volume,4)])
auth=dict(reference='not construction or historical evidence',originalSha256=before,tools={'freecad':A.Version()[:3],'occ':Part.OCC_VERSION,'python':sys.version},foundation=scheme,baseline=baseline,D=study,section={'oldOpeningMm':[620,300],'newOpeningMm':[1230,1590],'openingOriginMm':[X,Y],'floorMm':3300,'centresMm':2100,'riserMm':rise,'treadMm':tread,'treadWidthMm':485,'landDepthMm':205,'removed':sorted(remove),'floorCuts':modified},poses=poses,stepSolids=len(reloaded.Solids),unchangedSource=hashlib.sha256(source.read_bytes()).hexdigest()==before)
(outf/'CAD-Review.json').write_text(json.dumps(auth,ensure_ascii=False,indent=2)+'\n')
print('baseline',baseline,'candidate',study)
print('poses',[(x['bodyHeightMm'],x['poses'],len(x['collisions'])) for x in poses])
print('step',len(reloaded.Solids),'source unchanged',auth['unchangedSource'])
