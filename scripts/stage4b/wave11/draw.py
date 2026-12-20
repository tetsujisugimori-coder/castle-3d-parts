"""Draw native CAD sections and axonometric views; no guide dimensions invented."""
import json
from pathlib import Path
import sys
import FreeCAD as A
import Part
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.font_manager import FontProperties
import numpy as np

R=Path(__file__).resolve().parents[3]
p=Path(sys.argv[1])
v=A.Vector
colors={'Beam':'#32857c','Floor':'#d5a66b','Joist':'#9e6541','Post':'#876046','Girder':'#6a462f','Pier':'#9b7552'}
jp=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
f=FontProperties(fname=jp) if jp.exists() else None

def read(q):
    d=A.openDocument(str(q)); ss={o.Name:o.Shape.copy() for o in d.Objects}; A.closeDocument(d.Name); return ss

def section(ax, path, title):
    s=read(path)
    # Oversized Y–Z plane through the centre joist (absolute CAD X = 0 mm).
    cut=Part.makePlane(700,510,v(0,-1310,2800),v(1,0,0),v(0,1,0))
    for n,b in s.items():
        polygons=[]
        for face in b.common(cut).Faces:
            points=[(i.Y,i.Z) for i in face.OuterWire.OrderedVertexes]
            polygons.append(points)
        if polygons:
            ax.add_collection(PolyCollection(polygons,facecolor=colors.get(n.split('_')[0],'#b8956f'),
                              edgecolor='#453d31',linewidth=.85))
    ax.set(xlim=(-1250,-760),ylim=(2950,3350),aspect='equal',xlabel='Y (mm)',ylabel='Z (mm)')
    ax.set_title(title,fontproperties=f)
    ax.axhline(3060,color='#365b6a',linestyle=':',linewidth=.55)

fig,aa=plt.subplots(1,2,figsize=(8.8,4.4),layout='constrained')
fig.patch.set_facecolor('#faf7f0')
a,b=aa
section(a,R/'cad/stage4b/timber-joist-restraint/joist-c2.FCStd','第10便：端部は梁側面に接触')
section(b,p/'edge-one.FCStd','第11便：梁の65 mmの棚が端部を支持')
b.annotate('65 mm',xy=(-867.5,3055),xytext=(-875,2973),fontsize=10,
           arrowprops=dict(arrowstyle='->',color='#22383a'))
fig.suptitle('根太中央を通るCAD断面（X＝0、南側端部）',fontproperties=f,fontsize=15)
fig.savefig(p/'wave11-cad-sections.png',dpi=190)
plt.close(fig)

def axono(ax,path,title):
    data=json.loads(path.read_text())
    ex=np.array([1.,-.76,0]); ey=np.array([.36,.46,1.]); ez=np.cross(ex,ey)
    cand=[]
    for n,obj in data.items():
        typ=n.split('_')[0]
        xyz=np.asarray(obj['points_m']); xy=np.stack([xyz@ex,xyz@ey],axis=1)
        depths=xyz@ez
        count={}
        for tri in obj['triangles']:
            a,b,c=xyz[tri]
            direction=np.cross(b-a,c-a)
            length=np.linalg.norm(direction)
            if length<1e-10: continue
            light=max(0., np.dot(direction/length, np.array([-.40,-.60,.67])))
            tint=np.array(matplotlib.colors.to_rgb(colors.get(typ,'#a88563')))
            rgb=tint*(.58+.42*light)
            cand.append((depths[tri],xy[tri],rgb))
    lo=np.min(np.concatenate([x[1] for x in cand]),axis=0)-.04
    hi=np.max(np.concatenate([x[1] for x in cand]),axis=0)+.04
    w,h=np.ceil((hi-lo)*220).astype(int)
    scale=np.array([w,h])/(hi-lo)
    pixels=np.ones((h,w,4),dtype=np.uint8)
    pixels[:,:,3]=0
    zbuffer=np.full((h,w),-np.inf)
    for depth,points,rgb in cand:
        t=(points-lo)*scale
        low=np.maximum(np.floor(np.min(t,axis=0)).astype(int),0)
        high=np.minimum(np.ceil(np.max(t,axis=0)).astype(int),[w,h])
        xx,yy=np.meshgrid(np.arange(low[0],high[0])+.5,np.arange(low[1],high[1])+.5)
        e,j=(t[1]-t[0]),(t[2]-t[0])
        den=e[0]*j[1]-e[1]*j[0]
        if abs(den)<1e-8: continue
        dx,dy=xx-t[0][0],yy-t[0][1]
        b=(dx*j[1]-dy*j[0])/den
        c=(e[0]*dy-e[1]*dx)/den
        a=1-b-c
        z=a*depth[0]+b*depth[1]+c*depth[2]
        cut=np.s_[low[1]:high[1],low[0]:high[0]]
        mask=(np.minimum(np.minimum(a,b),c)>=-1e-9)&(z>zbuffer[cut])
        zbuffer[cut][mask]=z[mask]
        pixels[cut][mask]=np.r_[rgb*255,255].astype(np.uint8)
    ax.imshow(pixels,origin='lower',extent=[lo[0],hi[0],lo[1],hi[1]])
    ax.set_aspect('equal');ax.set_axis_off();ax.set_title(title,fontproperties=f)
fig,aa=plt.subplots(1,3,figsize=(11.5,5),layout='constrained')
fig.patch.set_facecolor('#faf7f0')
for ax,stem,title in zip(aa,['edge-one','edge-two','edge-slope'],['一間｜20配置','二間共有列｜36配置','支持面高低差120 mm｜20配置']):
    axono(ax,p/(stem+'.mesh-transfer.json'),title)
fig.suptitle('第11便　FreeCAD実形状による参考組立',fontproperties=f,fontsize=17)
fig.savefig(p/'wave11-cad-assemblies.png',dpi=190)
