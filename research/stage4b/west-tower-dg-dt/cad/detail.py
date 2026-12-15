"""Measured geometry supplement. Isolated research; not human or structural certification."""
import json,zipfile,math,collections,sys,hashlib
from pathlib import Path
sys.path.append('/usr/lib/freecad/lib')
import FreeCAD as A,Part
base=Path(sys.argv[1]);out=base/'out'; V=A.Vector
def bbox(q):
 b=q.BoundBox;return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
def document(file):
 doc=A.openDocument(str(file)); C={o.Name:o.Shape.copy() for o in doc.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-6}; A.closeDocument(doc.Name);return C
def section(C,path, axis, coordinate):
 p=V(); p[axis]=coordinate
 ij=[x for x in range(3) if x!=axis]
 p[ij[0]]=-4000;p[ij[1]]=-4000
 n=V();n[axis]=1
 pts=[]
 for u,v in [(-4000,-4000),(4000,-4000),(4000,4000),(-4000,4000),(-4000,-4000)]:
  r=V();r[axis]=coordinate;r[ij[0]]=u;r[ij[1]]=v;pts.append(r)
 plane=Part.Face(Part.makePolygon(pts))
 a=[]; vals=[]
 for id,q in C.items():
  b=bbox(q)
  if not b[axis]-1e-7<=coordinate<=b[axis+3]+1e-7:continue
  for e in q.section(plane).Edges:
   vs=e.discretize(Deflection=.6)
   if len(vs)>=2:
    xy=[(v[ij[0]],v[ij[1]]) for v in vs];vals+=xy;a.append((id,xy))
 if not vals:raise RuntimeError(str(path)+' is empty')
 xx,yy=zip(*vals);loX,loY,hiX,hiY=min(xx),min(yy),max(xx),max(yy);s=min(560/max(100,hiX-loX),370/max(100,hiY-loY));ox=(600-(hiX-loX)*s)*.5;oy=(370-(hiY-loY)*s)*.5+50
 def pt(x,y):return f"{ox+(x-loX)*s:.2f},{oy+(hiY-y)*s:.2f}"
 unit=['X','Y','Z'][axis];v=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 455" width="600" height="455"><title>西櫓レイヤ断面 {unit}={coordinate}mm</title><rect width="600" height="455" fill="#fdf7ed"/><text x="20" y="28" font-size="15">西櫓D5 実CAD切断線 {unit}={coordinate} mm</text>']
 for id,xy in a:
  color='#c85b26' if id.startswith('DG_') else '#684629'
  v.append(f'<polyline points="{" ".join(pt(x,y) for x,y in xy)}" fill="none" stroke="{color}" stroke-width="1.15"><title>{id}</title></polyline>')
 v.append('<text x="20" y="438" font-size="12">実形状のCAD断面／橙：D5部材／参考模型・実施工図ではない</text></svg>')
 path.write_text(''.join(v));return len(a)
def vol(e,q,a,b):
 if any(min(a[j+3],b[j+3])-max(a[j],b[j])<=1e-7 for j in range(3)):return 0.
 return e.common(q).Volume
def anatomy(C, route, flags='upper'):
 # Offset levels are synthetic ergonomic probes. Contact of the foot against the path is not modeled.
 shapes={n:(s,bbox(s)) for n,s in C.items() if not n.startswith(('CS_Tread','CS_Block','CS_HalfLanding','DG_Tread','DG_Stringer','DG_Landing','DG_Step'))}
 res=[]
 for h,w,d in [(1500,380,260),(1700,440,300),(1850,500,330)]:
  for direction,P in [('up',route),('down',route[::-1])]:
   rs=[];hitparts=collections.Counter();fp=None;lp=None;k=0
   poses=[]
   for p,q in zip(P,P[1:]):
    L=math.dist(p,q); m=max(1,math.ceil(L/12))
    yaw=math.degrees(math.atan2(q[1]-p[1],q[0]-p[0]))-90
    for j in range(m+1):
     xyz=[p[i]+j/m*(q[i]-p[i]) for i in range(3)]
     poses.append([*xyz,yaw])
   for x,y,z,yaw in poses:
    hit=[]
    for name,zb,zt,wb,db in [('feet',.005,.17,.62,.93),('knees',.17,.43,.64,.8),('waist',.43,.69,.83,.85),('shoulders',.69,.86,1,.76),('head',.86,1,.48,.65)]:
     width=w*wb;depth=d*db
     a0=Part.makeBox(width,depth,h*(zt-zb),V(x-width/2,y-depth/2,z+zb*h))
     a0.rotate(V(x,y,z),V(0,0,1),yaw)
     b0=bbox(a0)
     for n,(s,b) in shapes.items():
      v=vol(a0,s,b0,b)
      if v>1e-3:
       hitparts[n,name]+=1
       hit.append([n,name,round(v,2)])
    if hit:rs.append([k,round(x,2),round(y,2),round(z,2),round(yaw,3),hit])
    k+=1
   res.append(dict(heightMm=h,widthMm=w,depthMm=d,direction=direction,samples=k,hitSamples=len(rs),partAndBodyCounts=[[*ids,n] for ids,n in hitparts.most_common()],hits=rs))
 return res
d5=document(out/'WestTower-B-D5.FCStd')
ss={name:section(d5,out/f'D5-Actual-{name}.svg',axis,pos) for name,axis,pos in [('Floor',2,3100),('Longitudinal',0,350),('Transverse',1,400)]}
B=document(base/'old/cad/WestTower-B-Installed-D.FCStd')
def path(n):return json.loads((out/n).read_text())['routeMm']
D=anatomy(d5,path('D5-trace.json'))
print('D5 anatomy',[(i['heightMm'],i['direction'],i['samples'],i['hitSamples']) for i in D],flush=True)
old=anatomy(B,path('old-route-replay.json'))
print('Old anatomy',[(i['heightMm'],i['direction'],i['samples'],i['hitSamples']) for i in old],flush=True)
(out/'D5-articulated-screen.json').write_text(json.dumps(dict(method='Segmented synthetic boundary envelopes with heading per segment; reversal and segment changes are discrete poses, no continuous turn or foot placements and no own stair-assembly collision. Up/down use symmetric path and boxes, not real gait evidence. Samples <=12mm.',axes='CAD X,Y,Z mm',D5=D,old=old,actualSectionEdges=ss),ensure_ascii=False,indent=2))

