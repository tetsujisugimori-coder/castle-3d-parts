import sys,json,struct,math,numpy as np
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad/lib')
import FreeCAD as A
r=Path('/tmp/tower-next')
for fc,p in [(r/'core/out/tower-full.FCStd',r/'core/out'/n) for n in ['tower-full.glb','tower-detail.glb','tower-section.glb']]+[(r/'bridge/out'/f'Bridge-{b}.FCStd',r/'bridge/out'/f'Bridge-{b}.glb') for b in 'ABC']:
 d=A.openDocument(str(fc));cad={o.Name:o.Shape.BoundBox for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-5}
 raw=p.read_bytes(); magic,ver,nn=struct.unpack_from('<4sII',raw,0); assert (magic,ver,nn)==(b'glTF',2,len(raw))
 n=struct.unpack_from('<I',raw,12)[0];J=json.loads(raw[20:20+n]); names=set();worst=0;verts=0
 for node in J['nodes']:
  assert not {'translation','rotation','scale','matrix','children'}&set(node)
  name=node['name'];assert name not in names and name in cad; names.add(name)
  pos=[]
  for prim in J['meshes'][node['mesh']]['primitives']:
   a=J['accessors'][prim['attributes']['POSITION']]; bv=J['bufferViews'][a['bufferView']]
   assert a['componentType']==5126 and a['type']=='VEC3' and not a.get('sparse') and not bv.get('byteStride')
   pos.extend(np.frombuffer(raw,'<f4',count=a['count']*3,offset=28+n+bv.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3))
  vals=np.asarray(pos)[:,[0,2,1]]*np.array([1000,-1000,1000]); verts+=len(vals)
  b=cad[name]; source=[getattr(b,x+end) for end in ('Min','Max') for x in 'XYZ']; disp=np.r_[vals.min(axis=0),vals.max(axis=0)]
  delta=max(abs(a-b) for a,b in zip(source,disp)); assert delta<.5,(name,delta)
  worst=max(worst,delta)
 if p.name not in ['tower-detail.glb','tower-section.glb']:assert len(names)==len(cad)
 print(json.dumps({'file':p.name,'nodes':len(names),'vertices':verts,'worst_extent_difference_mm':worst}))
 A.closeDocument(d.Name)
