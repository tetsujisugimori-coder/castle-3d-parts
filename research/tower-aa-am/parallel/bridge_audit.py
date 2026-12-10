import sys,json,hashlib,itertools,math
from collections import Counter
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad/lib')
import FreeCAD as A,Part
src=Path('/tmp/tower-next/bridge/out')
spec={'A':(7600,1200),'B':(19630,1450),'C':(18130,1550)}
def bounds(o):
 b=o.BoundBox;return tuple(getattr(b,a+d) for d in ['Min','Max'] for a in 'XYZ')
def fp(s):return tuple(round(x,3) for x in (*bounds(s),s.Volume))
def facecontact(s,t):
 # CAD planar faces exact common, not labels or bounding-box contact inference.
 u=s.BoundBox.ZMin
 return sum(f.common(g).Area for f in s.Faces if abs(f.BoundBox.ZMin-u)<1e-7 and abs(f.BoundBox.ZMax-u)<1e-7 for g in t.Faces if abs(g.BoundBox.ZMax-u)<1e-7 and abs(g.BoundBox.ZMin-u)<1e-7)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
summary={}
for t,(L,W) in spec.items():
 p=src/f'Bridge-{t}.FCStd'; sp=src/f'Bridge-{t}.step'; d=A.openDocument(str(p)); parts={o.Name:o for o in d.Objects if o.TypeId=='Part::Box'}
 assert all(o.Shape.isValid() and len(o.Shape.Solids)==1 for o in parts.values())
 sh={n:o.Shape for n,o in parts.items()}; shape=Part.read(str(sp))
 assert Counter(map(fp,sh.values()))==Counter(map(fp,shape.Solids)),t
 pairs=0; candidates=0
 for (n,s),(m,q) in itertools.combinations(sh.items(),2):
  pairs+=1; b,c=bounds(s),bounds(q)
  if all(min(b[i+3],c[i+3])-max(b[i],c[i])>1e-7 for i in range(3)):
   candidates+=1; assert s.common(q).Volume<1e-4,(n,m)
 cs={(n,k):facecontact(sh[n],sh[k]) for n,o in parts.items() for k in o.SupportIDs}
 assert cs and min(cs.values())>1e-4
 deck=sorted((s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.ZMax,s.BoundBox.YLength) for n,s in sh.items() if n.startswith('D'))
 assert abs(deck[0][0])<1e-7 and abs(deck[-1][1]-L)<1e-7
 assert all(abs(r[2])<1e-7 and abs(r[3]-W)<1e-7 for r in deck) and all(abs(a[1]-b[0])<1e-7 for a,b in zip(deck,deck[1:]))
 D=sh['D00'].copy();D.translate(A.Vector(0,0,1))
 assert all(facecontact(D,sh[k])<1e-7 for k in ('G0','G1'))
 D.translate(A.Vector(0,0,-2)); assert all(D.common(sh[k]).Volume>100 for k in ('G0','G1'))
 G=sh['G0'].copy();G.translate(A.Vector(0,3.1,0))
 assert sum(G.common(q).Volume for n,q in sh.items() if n.startswith('K') and n[2]=='0')>0
 G=sh['G0'].copy();G.translate(A.Vector(0,2.9,0))
 assert sum(G.common(q).Volume for n,q in sh.items() if n.startswith('K') and n[2]=='0')<1e-7
 summary[t]={'parts':len(parts),'allPairs':pairs,'CADCommonCandidates':candidates,'exactSupportFacePairs':len(cs),'minAreaMm2':min(cs.values()),'stepCADSignaturesSame':True,'deck':list(map(float,(deck[-1][1],W,deck[-1][2]))),'floatBurialStopFaults':4,'sha256':[digest(f) for f in (p,sp)]}
 A.closeDocument(d.Name)
print(json.dumps(summary,indent=2))
