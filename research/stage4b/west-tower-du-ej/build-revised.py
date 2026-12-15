import sys,os,json,csv,hashlib,struct,math
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as F,Part
from FreeCAD import Vector as V
from scipy.spatial import ConvexHull
import numpy as np
import itertools
p=Path(__file__).resolve().parent; os.chdir(p)
sys.argv=['compare','cad','revised']
t=Path('source/compare.py').read_text()
g={};exec(t.split('orig=R/')[0]+'\ndef top_area'+t.split('def top_area',1)[1].split('def load_edges')[0],g)
box,bb,check,docsave,sample,top=[g[k] for k in ('box','bb','check','docsave','sample','top_area')]
b=Path('cad/WestTower-B-D5R.FCStd')
q=F.openDocument(str(b.resolve())); base={o.Name:o.Shape.copy() for o in q.Objects if hasattr(o,'Shape') and o.Shape.Volume>1e-8}; F.closeDocument(q.Name)
trace=json.loads(Path('cad/D5R-trace.json').read_text()); route=trace['routeMm']; profiles=[(1500,380,260),(1700,440,300),(1850,500,330)]
g['_isst_old']=g['isst']; g['isst']=lambda n:g['_isst_old'](n) and not n.startswith('DG_LandingLeg_')
src=Path('review/sweep_audit.py').read_text();exec('def bounds'+src.split('def bounds',1)[1].split('boundsS=')[0]+'def envelope'+src.split('def envelope',1)[1].split('hits={}')[0])
envs={str(h):[envelope(a,b,h,w,k) for a,b in zip(route,route[1:])] for h,w,k in profiles}
def sweep(C):
 B={n:bounds(o) for n,o in C.items()};out={}
 for key,items in envs.items():
  temp={}
  for i,e in enumerate(items):
   eb=bounds(e)
   H={n:round(v,3) for n,s in C.items() if not g['isst'](n) and can(eb,B[n]) and (v:=abs(e.common(s).Volume))>1e-3}
   if H:temp[str(i)]=H
  out[key]=temp
 return out
def glb(C,path):
 buf=bytearray();a=[];views=[];meshes=[];nodes=[]
 def add(fmt,values,ct,typ):
  j=len(views);raw=b''.join(struct.pack(fmt,*v) for v in values);views.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(raw)));buf.extend(raw)
  d=dict(bufferView=j,componentType=ct,count=len(values),type=typ)
  if typ=='VEC3': d.update(min=[min(x[i] for x in values) for i in range(3)],max=[max(x[i] for x in values) for i in range(3)])
  a.append(d);return j
 for n,o in C.items():
  verts,tri=o.tessellate(.6)
  pos=add('<3f',[(v.x/1000,v.z/1000,-v.y/1000) for v in verts],5126,'VEC3')
  idx=add('<I',[(i,) for f in tri for i in f],5125,'SCALAR')
  nodes.append(dict(name=n,mesh=len(meshes)));meshes.append(dict(primitives=[dict(attributes=dict(POSITION=pos),indices=idx)]))
 js=json.dumps(dict(asset=dict(version='2.0',generator='WT-DUEJ FreeCAD tessellation'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,accessors=a,bufferViews=views,buffers=[dict(byteLength=len(buf))]),separators=(',',':')).encode()
 js+=b' '*((-len(js))%4);path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
def write(C,id,edges):
 o=Path('revised'); rows={n:dict(boundsMm=[round(v,4) for v in bb(s)],volumeMm3=round(s.Volume,3)) for n,s in C.items()}
 solids=docsave(C,id);glb(C,o/(id+'.glb')); overlaps=check(C)
 print(id,'static',overlaps,flush=True)
 tests=sweep(C);sampled=sample(C,route,profiles)
 bearing=[dict(upper=u,lower=l,areaMm2=top(C[u],C[l])) for u,l in edges if u in C and l in C]
 result=dict(id=id,baseSHA256=hashlib.sha256(b.read_bytes()).hexdigest(),routeMm=route,solids=solids,staticPositiveOverlaps=overlaps,continuousHitIntervals=tests,discreteHits=[m['frameHitSamples'] for m in sampled],sampleCount=[m['samples'] for m in sampled],bearing=bearing,parts=rows,warning='Fixed-axis rigid geometric tests only; no as-built loading, restraint, or field safety claim.')
 (o/(id+'.json')).write_text(json.dumps(result,indent=2))
 print(id,'intervals',[len(x) for x in tests.values()],'bearing',bearing,flush=True)
 with (o/(id+'.csv')).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['id','xmin','ymin','zmin','xmax','ymax','zmax','volume_mm3']);w.writerows((n,*r['boundsMm'],r['volumeMm3']) for n,r in sorted(rows.items()))
old='DG_LandingLeg_W_Near'
legs=[n for n in base if n.startswith('DG_LandingLeg_')]
for mode in sys.argv[3:] or ['A','B','C','D']:
 C=dict(base);edges=[]
 if mode=='A':
  C[old]=box(-620,555,0,39,75,1590)
  edges+=[('DG_Landing',n) for n in legs]+[(n,k) for n in legs for k in C if k.startswith('W23LowerFloor')]
 if mode=='B':
  for n in legs:C.pop(n)
  C['EJ_Transfer']=box(-620,555,1490,1240,100,100)
  for side,x in [('W',-620),('E',520)]:C['EJ_Post_'+side]=box(x,555,0,100,100,1490)
  edges+=[('DG_Landing','EJ_Transfer')]+[('EJ_Transfer',f'EJ_Post_{s}') for s in ['W','E']]+[(f'EJ_Post_{s}',k) for s in ['W','E'] for k in C if k.startswith('W23LowerFloor')]
 if mode=='C':
  C.pop(old)
  # Sloped box section, cropped to exact horizontal seat and outside remaining members.
  x=-650;y=665;pts=[V(x,y,0),V(x,y+80,0),V(x,395,1590),V(x,315,1590)]
  C['EJ_Brace']=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(50,0,0)).removeSplitter()
  edges+=[('DG_Landing','EJ_Brace')]+[('EJ_Brace',k) for k in C if k.startswith('W23LowerFloor')]
 if mode=='D':
  C.pop(old)
  C['EJ_WestIntegrated']=box(-620,380,1500,80,235,90)
  # Notch receiver against integral side member; keep the shared face, not overlapping volumes.
  C['DG_LandingLeg_W_Far']=box(-580,540,0,75,75,1500)
  edges += [('DG_Landing','EJ_WestIntegrated'),('EJ_WestIntegrated','DG_LandingLeg_W_Far')]
 # Modified upper seat: tied geometrically into old southern beam by a shared vertical face.
 for side,x in [('W',80),('E',601)]:
  n='EJ_Seat_'+side
  C[n]=box(x,-875,3210,19,125,30)
  C['DG_HD_S']=C['DG_HD_S'].cut(C[n]).removeSplitter()
  edges.extend([('DG_StepUpper',n),(n,'DG_HD_S')])
 edges.append(('DG_StepUpper','Beam_S'))
 write(C,'WestTower-D5R-'+mode,edges)

