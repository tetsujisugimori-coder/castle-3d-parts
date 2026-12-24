"""Independent reopen of native CAD and tessellation into metric Y-up glTF/GLB."""
import sys,json,struct,math
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad/lib') if sys.platform=='linux' else None
import FreeCAD as App,Part
root=Path(__file__).resolve().parent
m=json.loads((root/'assessment.json').read_text())
for key,val in m.items():
 source=root/'cad'/(key+'.FCStd');doc=App.openDocument(str(source))
 obj={o.Name:o for o in doc.Objects}; assert set(obj)=={x['id'] for x in val['parts']}
 step=Part.read(str(source.with_suffix('.step')))
 assert len(step.Solids)==len(obj), (key,len(step.Solids),len(obj))
 assert abs(step.Volume-sum(o.Shape.Volume for o in obj.values()))<1e-3
 b=bytearray(); buf=[]; acc=[]; meshes=[]; nodes=[]; mats=[]
 palette={role:j for j,role in enumerate(['deck panel','girder','crosshead','pier or bearing seat','bearing foot','approach block'])}
 for rgb in ((.63,.37,.19),(.33,.15,.05),(.57,.25,.08),(.40,.20,.10),(.37,.44,.33),(.55,.51,.40)):
  mats.append({'pbrMetallicRoughness':{'baseColorFactor':[*rgb,1],'metallicFactor':0,'roughnessFactor':.9},'doubleSided':False})
 def store(items,fmt,component,kind,target,mins=None,maxs=None):
  while len(b)%4:b.append(0)
  start=len(b); n=len(buf); b.extend(b''.join(struct.pack('<'+fmt,*x) for x in items))
  buf.append({'buffer':0,'byteOffset':start,'byteLength':len(b)-start,'target':target})
  acc.append(dict(bufferView=n,componentType=component,count=len(items),type=kind,**({'min':mins,'max':maxs} if mins else {})))
  return len(acc)-1
 for item in val['parts']:
  o=obj[item['id']];shape=o.Shape
  bb=shape.BoundBox
  assert all(abs(a-b)<1e-6 for a,b in zip((bb.XMin,bb.YMin,bb.ZMin,bb.XLength,bb.YLength,bb.ZLength),item['origin']+item['size']))
  verts,tris=shape.tessellate(.1)
  p=[(v.x/1000,v.z/1000,-v.y/1000) for v in verts]
  assert len(tris)==12
  x=store(p,'fff',5126,'VEC3',34962,[min(x) for x in zip(*p)],[max(x) for x in zip(*p)])
  y=store([(i,) for t in tris for i in t],'H',5123,'SCALAR',34963)
  meshes.append({'primitives':[{'attributes':{'POSITION':x},'indices':y,'material':palette[item['role']]}]})
  nodes.append({'mesh':len(meshes)-1,'name':item['id'],'extras':{'role':item['role'],'supportIDs':item['support']}})
 g=dict(asset={'version':'2.0','generator':'Castle bridge reference mockup from native FreeCAD'},scene=0,scenes=[{'nodes':list(range(len(nodes)))}],nodes=nodes,meshes=meshes,materials=mats,bufferViews=buf,accessors=acc,buffers=[{'byteLength':len(b)}])
 s=json.dumps(g,separators=(',',':')).encode();s+=b' '*((-len(s))%4);b+=b'\0'*((-len(b))%4)
 raw=struct.pack('<4sII',b'glTF',2,28+len(s)+len(b))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(b),b'BIN\0')+b
 source.with_suffix('.glb').write_bytes(raw)
 print(key,len(obj),len(step.Solids),len(meshes)*12,len(raw))
 App.closeDocument(doc.Name)
