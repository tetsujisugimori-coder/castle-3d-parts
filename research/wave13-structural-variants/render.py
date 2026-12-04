"""Orthographic depth-buffer render of four actual FreeCAD solids."""
import pathlib,sys
import FreeCAD as F
import numpy as np
from PIL import Image,ImageDraw,ImageFont
out=pathlib.Path(sys.argv[1]);W,H=1480,560
image=Image.new('RGB',(W,H),'#fbf8f1')
dr=ImageDraw.Draw(image)
font=lambda n,b=False:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
dr.text((40,22),'WEST TURRET / WAVE 13 · CAD ALTERNATIVES',font=font(27,True),fill='#24313b')
dr.text((40,54),'Wave 12 eave datum: 5,780 mm · one-bay geometry · not a structural analysis',font=font(15),fill='#414d56')
colors=['#3d5965','#318677','#b66532','#8055a0']
titles=['Stacked posts','Continuous corner posts','Continuous posts + braces','Continuous posts + nuki']
for i,(title,color) in enumerate(zip(titles,colors)):
 ox=185+370*i
 dr.rounded_rectangle((ox-165,90,ox+165,488),radius=12,fill='#f4f0e6',outline='#d3c9b9')
 dr.text((ox,520),f'G{i} · {title}',font=font(17,True),anchor='mm',fill=color)
rgb=np.asarray(image).copy()
depth=np.full((H,W),-np.inf)
u=np.array((.82,-.57,0)); w=np.array((.28,.40,.87)); direction=np.cross(u,w)
light=np.array((-.35,-.48,.8))
for i,color in enumerate(colors):
 ox=185+370*i; doc=F.openDocument(str(out/f'G{i}.FCStd'))
 for ob in doc.Objects:
  n=ob.Name
  c=color if n.startswith(('Through','Brace','Nuki')) else '#c5a37b' if n.startswith('Floor') else '#8f6448' if n.startswith('Upper') else '#ad845c'
  col=np.array([int(c[q:q+2],16) for q in (1,3,5)])
  pts,tris=ob.Shape.tessellate(.5)
  p=np.array([(q.x,q.y,q.z) for q in pts]); p2=np.stack((ox+p@u*.064,443-p@w*.064,p@direction),axis=-1)
  for ix,jx,kx in tris:
   a,b,c=p2[[ix,jx,kx]]
   normal=np.cross(p[jx]-p[ix],p[kx]-p[ix]); norm=np.linalg.norm(normal)
   if norm<1e-6 or normal@direction<=0:continue
   mn=np.floor(np.min([a,b,c],axis=0)).astype(int);mx=np.ceil(np.max([a,b,c],axis=0)).astype(int)
   x0,y0=np.maximum(mn[:2],0);x1,y1=np.minimum(mx[:2]+1,(W,H))
   X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
   det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
   if abs(det)<1e-9:continue
   l=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/det
   m=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/det
   n_=1-l-m
   candidate=l*a[2]+m*b[2]+n_*c[2]
   region=depth[y0:y1,x0:x1]; change=(l>=-1e-7)&(m>=-1e-7)&(n_>=-1e-7)&(candidate>region)
   region[change]=candidate[change]
   shade=.67+.33*max(0,normal@light/norm)
   rgb[y0:y1,x0:x1][change]=np.rint(col*shade)
 F.closeDocument(doc.Name)
Image.fromarray(rgb).save(out/'G-comparison.png')
