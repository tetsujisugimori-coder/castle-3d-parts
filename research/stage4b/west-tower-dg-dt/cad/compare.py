"""DG–DL comparison from exact CS–DG owner kit. Technical reference only: not construction."""
import collections,csv,hashlib,itertools,json,math,sys
from pathlib import Path
import FreeCAD as A,Part
R=Path(sys.argv[1]); O=Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True)
V=A.Vector
def box(x,y,z,l,w,h): return Part.makeBox(l,w,h,V(x,y,z))
def bb(q):
 b=q.BoundBox; return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
def vol(q,s):
 a,b=bb(q),bb(s)
 return q.common(s).Volume if all(min(a[i+3],b[i+3])-max(a[i],b[i])>1e-7 for i in range(3)) else 0.
def patch(q,x,y,z): s=q.copy();s.translate(V(x,y,z));return s
def check(C):
 return [(a,b,round(k,4)) for (a,q),(b,s) in itertools.combinations(C.items(),2) if (k:=vol(q,s))>1e-3]
def isst(n): return n.startswith(('CS_Tread','CS_Block','CS_HalfLanding','DG_Tread','DG_Stringer','DG_Landing','DG_Step'))
def route0():
 rise=3300/19; tr=145
 y0=[-720+i*tr+tr/2 for i in range(9)]; y1=[460-i*tr+tr/2 for i in range(9)]
 return [(-350,y,(i+1)*rise) for i,y in enumerate(y0)]+[(-350,705,9*rise),(350,705,9*rise)]+[(350,y,(i+10)*rise) for i,y in enumerate(y1)]+[(350,-900,3300)]
def md(q):
 b=bb(q);return dict(boundsMm=[round(v,5) for v in b],volumeMm3=round(q.Volume,5))
def sample(C,route,models,spacing=24):
 # Support contact and transit use separate controls. Axis-aligned rigid envelopes, not articulated biomechanics.
 bounds={n:bb(s) for n,s in C.items()}
 ps=[]
 for p,q in zip(route,route[1:]):
  N=max(1,math.ceil(math.dist(p,q)/spacing))
  ps.extend(tuple(p[i]+k/N*(q[i]-p[i]) for i in range(3)) for k in range(N+1))
 out=[]
 for h,w,d in models:
  collisions=[]; full=[];details={}; minimum=math.inf
  for i,(x,y,z) in enumerate(ps):
   e=box(x-w/2,y-d/2,z+1,w,d,h); a=bb(e); around=[]; stair=[]
   for n,b in bounds.items():
    if any(min(a[j+3],b[j+3])-max(a[j],b[j])<1e-7 for j in range(3)): continue
    s=C[n]; k=e.common(s).Volume
    if k<=1e-3: continue
    (stair if isst(n) else around).append(n)
    if not isst(n):
     row=details.setdefault(n,dict(firstSample=i,lastSample=i,maxOverlapMm3=0.,maxAabbPenetrationProxyMm=0.,hits=0,firstPoseMm=[round(v,2) for v in (x,y,z)]))
     row['lastSample']=i;row['lastPoseMm']=[round(v,2) for v in (x,y,z)];row['hits']+=1
     row['maxOverlapMm3']=max(row['maxOverlapMm3'],round(k,3));row['maxAabbPenetrationProxyMm']=max(row['maxAabbPenetrationProxyMm'],round(min(min(a[j+3],b[j+3])-max(a[j],b[j]) for j in range(3)),3))
   if around: collisions.append(dict(sample=i,xyzMm=[round(v,3) for v in (x,y,z)],parts=around))
   if around or stair: full.append(dict(sample=i,parts=around+stair))
  out.append(dict(heightMm=h,widthMm=w,depthMm=d,samples=len(ps),frameHitSamples=len(collisions),allSolidHitSamples=len(full),frameHits=collisions,allSolidHits=full,partDetails=details))
 return out
def mesh(C,path):
 a=[]
 for n,s in C.items():
  verts,faces=s.tessellate(.4);role='new-wood' if n.startswith(('CS_','DG_')) else 'floor' if 'Floor' in n else 'frame'
  a.append(dict(name=n,role=role,vertices=[list(v) for v in verts],faces=[list(f) for f in faces]))
 path.write_text(json.dumps(a,separators=(',',':')))
def docsave(C,name):
 d=A.newDocument('DG'+name)
 for n,s in C.items():
  ob=d.addObject('Part::Feature',n);ob.Label=n;ob.Shape=s
 d.recompute(); d.saveAs(str(O/(name+'.FCStd')))
 A.closeDocument(d.Name)
 d=A.openDocument(str(O/(name+'.FCStd')))
 loaded={o.Name:o.Shape for o in d.Objects if hasattr(o,'Shape')}
 assert set(loaded)==set(C) and all(abs(loaded[n].Volume-C[n].Volume)<.01 and loaded[n].isValid() for n in C)
 Part.export([o for o in d.Objects if hasattr(o,'Shape')],str(O/(name+'.step')))
 step=Part.read(str(O/(name+'.step')))
 assert step.isValid() and len(step.Solids)==sum(len(s.Solids) for s in C.values())
 A.closeDocument(d.Name)
 return len(step.Solids)
orig=R/'cad/WestTower-B-Installed-D.FCStd'
d=A.openDocument(str(orig)); B={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-6};A.closeDocument(d.Name)
models=[(1500,380,260),(1700,440,300),(1850,500,330)]
oldpublished=json.loads((R/'cad/CAD-Review.json').read_text())
P0=route0();old=sample(B,P0,models);assert [s['frameHitSamples'] for s in old]==[len(s['collisions']) for s in oldpublished['poses']]
scheme={}
C=dict(B);C['Girder_C']=patch(B['Girder_C'],0,-620,0)
scheme['D1']=C,P0,'中央大引を南へ移動',(-615,-770,1230,1590),'中央大引移動だけでは柱受けが移動しない。'
def ret(C):
 for n in ('Girder_C','CS_Trimmer_W','CS_Trimmer_E','CS_Header_N','CS_Header_S','Pier_W','Pier_E'): C.pop(n,None)
 return C
def ring(C,N,S,w=80):
 # Edge-only members, intentionally a geometric screen. No mortise or verified supported link.
 x0,x1,y0,y1=N,S,w[0],w[1]
 for n,p in {'DG_TR_W':(x0-80,y0,3060,80,y1-y0,180),'DG_TR_E':(x1,y0,3060,80,y1-y0,180),'DG_HD_S':(x0,y0-60,3060,x1-x0,60,180),'DG_HD_N':(x0,y1,3060,x1-x0,60,180)}.items():C[n]=box(*p)
C=ret(dict(B));ring(C,-615,615,(-770,820))
scheme['D2']=C,P0,'開口周囲に受替え枠',(-615,-770,1230,1590),'開口枠→外周架構の仕口・接触・水平拘束が未検証。'
C=ret(dict(B));C['DG_Split_W']=box(-830,-110,2820,215,220,300);C['DG_Split_E']=box(615,-110,2820,215,220,300)
scheme['D3']=C,P0,'大引を左右に分割',(-615,-770,1230,1590),'開口縁の受梁と両小梁の荷重連鎖が未成立。'
C=dict(B)
for n,q in B.items():
 if isst(n):
  s=q.copy();s.rotate(V(0,0,0),V(0,0,1),180);C[n]=s
P=[(-x,-y,z) for x,y,z in P0]
scheme['D4']=C,P,'階段を180°折返し反転',(-615,-770,1230,1590),'既存の開口縁には干渉と支持位置の不整合が残る。'
C=ret({n:q for n,q in B.items() if not isst(n) and not n.startswith(('Floor_','OpeningFloor_'))})
X,Y,W,L=-740,-830,1480,1570
for i in range(8):
 y=-1200+300*i
 q=box(-1200,y,3240,2400,300,60).cut(box(X,Y,3239,W,L,62)).removeSplitter()
 if q.Volume>0:C[f'DG_Floor_{i+1:02}']=q
ring(C,-740,740,(-825,740))
rise=3300/16; pitch=135; landing=8*rise
P5=[(-350,-860,0)]
for i in range(1,8):
 y=-740+(i-1)*pitch;z=i*rise;C[f'DG_Tread_L{i:02}']=box(-620,y,z-45,540,pitch,45)
 P5.append((-350,y+pitch/2,z))
C['DG_Landing']=box(-620,205,landing-60,1240,470,60)
P5 += [(-350,400,landing), (0,465,landing), (350,400,landing)]
for i in range(9,16):
 y=205-(i-8)*pitch;z=i*rise;C[f'DG_Tread_R{i:02}']=box(80,y,z-45,540,pitch,45)
 P5.append((350,y+pitch/2,z))
# Last riser and upper transfer: geometry-only added step within opening.
C['DG_StepUpper']=box(80,-825,3240,540,85,60)
P5 += [(350,-695,3300),(350,-780,3300),(350,-950,3300)]
# Cut triangular continuous stringer housings to fit tread underside. These remain a study,
# not verified installed stringers; rests and fastening are unresolved.
for lane in ['L','R']:
 rows=[(n,bb(q)) for n,q in C.items() if n.startswith('DG_Tread_'+lane)]
 for side in [0,1]:
  s=None
  for n,b in rows:
   x=b[0]+(480 if side else 0); y=b[1]; z=b[2]
   g=box(x,y,z-rise-65,60,pitch,rise+65)
   s=g if s is None else s.fuse(g)
  C[f'DG_Stringer_{lane}{side}']=s.removeSplitter()
scheme['D5']=C,P5,'通行空間起点の一体再設計',(X,Y,W,L),'開口拡張・中央支柱撤去は比較用。鉛直接触と水平拘束の連鎖が未成立、採用不可。'
def top_area(q,s):
 a,b=bb(q),bb(s)
 if abs(a[2]-b[5])>1e-5:return 0.
 c=q.common(s)
 if c.Area>1e-6:return round(c.Area,5)
 # OCC common of solids need not return a touching face. Use explicit boundary faces.
 area=0.
 for f in q.Faces:
  if abs(bb(f)[2]-a[2])>1e-5 or abs(bb(f)[5]-a[2])>1e-5:continue
  for g in s.Faces:
   if abs(bb(g)[2]-a[2])>1e-5 or abs(bb(g)[5]-a[2])>1e-5:continue
   area+=f.common(g).Area
 return round(area,5)
def load_edges(C):
 edges=[]
 for a,q in C.items():
  if not a.startswith(('Floor_','OpeningFloor','DG_Floor','DG_TR','DG_HD','DG_Split','Girder','Joist','Pier','Beam_','Post','DG_Tread','DG_Landing','DG_Stringer','DG_Step')):continue
  for b,s in C.items():
   if a==b or not b.startswith(('Pier','Beam_','Post','Joist','Girder','DG_TR','DG_HD','DG_Split','DG_Stringer','W23LowerFloor')):continue
   k=top_area(q,s)
   if k>1e-3:edges.append([a,b,k])
 return edges
def exportdraw(C,P,identifier):
 for dims,sc,note in [((0,1),'plan','床伏図（床板は非表示）'),((1,2),'section','縦断面（投影・断面抽出ではない）'),((0,2),'cross','横断面（投影・断面抽出ではない）')]:
  i,j=dims
  if j==1: yr=(-1300,1300); xr=(-1300,1300)
  else: yr=(-500,5400); xr=(-1300,1300)
  sx=560/(xr[1]-xr[0]); sy=380/(yr[1]-yr[0]); tx=lambda x:20+(x-xr[0])*sx;ty=lambda y:425-(y-yr[0])*sy
  s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 455" width="600" height="455"><title>{identifier} {note}</title><rect width="600" height="455" fill="#fcf8ef"/><text x="20" y="24" font-size="15">{identifier} {note}</text>']
  for n,q in C.items():
   if not n.startswith(('CS_','DG_','Post_','Beam_','Girder','Joist','Pier')):continue
   if j==1 and 'Floor' in n:continue
   b=bb(q); co='#007f79' if isst(n) else '#775029'
   s.append(f'<rect x="{tx(b[i]):.2f}" y="{ty(b[j+3]):.2f}" width="{(b[i+3]-b[i])*sx:.2f}" height="{(b[j+3]-b[j])*sy:.2f}" fill="{co}" fill-opacity=".14" stroke="{co}" stroke-width=".55"><title>{n}</title></rect>')
  points=' '.join(f'{tx(p[i]):.1f},{ty(p[j]):.1f}' for p in P)
  s.append(f'<polyline points="{points}" fill="none" stroke="#b52c32" stroke-width="2"/><text x="20" y="448" font-size="13">赤：検査経路、矩形：CAD外接境界（材の実断面を保証しない）</text></svg>')
  (O/(identifier+'-'+sc+'.svg')).write_text(''.join(s))
 rows=[]
 for i,p in enumerate(P):rows.append([i,*p])
 with (O/(identifier+'-route.csv')).open('w') as f:w=csv.writer(f);w.writerow(['seq','x_mm','y_mm','z_mm']);w.writerows(rows)
oldrows=[dict(heightMm=x['heightMm'],frameHitSamples=x['frameHitSamples'],allSolidHitSamples=x['allSolidHitSamples'],samples=x['samples']) for x in old]
(O/'old-route-replay.json').write_text(json.dumps(dict(models=old,routeMm=P0,solidCount=len(B),staticPositiveOverlaps=check(B)),indent=2))
def counts(a):return [{k:x[k] for k in ('heightMm','samples','frameHitSamples','allSolidHitSamples')} for x in a]
out=[]
for a,(C,P,label,opening,fail) in scheme.items():
 name='WestTower-B-'+a
 overlaps=check(C)
 poses=sample(C,P,models)
 pairs=load_edges(C); known=collections.Counter(x[0] for x in pairs)
 additions=sorted(C.keys()-B.keys()); removals=sorted(B.keys()-C.keys())
 revised=[n for n in C.keys()&B.keys() if md(C[n])!=md(B[n])]
 sol=docsave(C,name);mesh(C,O/(a+'-mesh.json'));exportdraw(C,P,a);print(a,sol,len(overlaps),counts(poses), flush=True)
 (O/(a+'-trace.json')).write_text(json.dumps(dict(models=poses,routeMm=P,sampleSpacingMm=24),indent=2))
 with (O/(a+'-parts.csv')).open('w') as f:
  w=csv.writer(f);w.writerow(['part_id','x0','y0','z0','x1','y1','z1','volume_mm3']);w.writerows([n,*md(s)['boundsMm'],md(s)['volumeMm3']] for n,s in sorted(C.items()))
 out.append(dict(id=a,label=label,openingMm=opening,parts=len(C),stepSolids=sol,collisionSummary=counts(poses),staticPositiveOverlaps=overlaps,partDeltas=dict(added=additions,removed=removals,changed=sorted(revised)),woodVolumeMm3=None,loadEvidence=dict(bearingSurfacePairsMm2=pairs,geometricContactOnly=True,unsupportedModeledParts=[n for n in C if n.startswith(('CS_Tread','CS_HalfLanding','DG_Tread','DG_Landing','DG_Step','DG_TR','DG_HD','DG_Split','Girder')) and not known[n]],contactLimits='Coincident faces at bottom/top datum only; bearings can be missing from this screen or have unresolved fit, restraint and continuity.',status='HOLD',notes=fail),decision='NOT_ACCEPTED',meshFile=a+'-mesh.json',modelFile=name+'.FCStd'))
(O/'DG-DT-CAD.json').write_text(json.dumps(dict(protocol='FreeCAD/OCCT Boolean positive volume, prior rigid envelopes in three sizes; uniform segment samples <=24 mm, duplicates at shared anchors retained to reproduce baseline. Foot/support and sustained gait unresolved; all-solid flags include use-envelope intersections with stairs, not automatic harmful contacts.',dateUtc=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),FreeCAD=A.Version(),occt=Part.OCC_VERSION,sourceSha256=hashlib.sha256(orig.read_bytes()).hexdigest(),old=oldrows,schemes=out,candidate=None),indent=2,ensure_ascii=False))

