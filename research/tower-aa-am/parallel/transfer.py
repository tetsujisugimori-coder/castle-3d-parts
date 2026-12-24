"""Read fixed FCStd forms; prepare GLB + visual data; check nominated lift envelopes."""
import argparse,json,struct,sys
from pathlib import Path
if sys.platform.startswith('linux'):sys.path.insert(0,'/usr/lib/freecad/lib')
import FreeCAD as App,Part
PALETTE={'deck plank':'#a08558','girder':'#694a35','crosshead':'#8e5839','post':'#a2714d','foot':'#b09c81','approach bearing block':'#888476','lateral stop':'#a45935'}
def pack_model(model,objects):
 materials=list(PALETTE)
 mats=[{'name':r,'pbrMetallicRoughness':{'baseColorFactor':[(int(PALETTE[r][i:i+2],16)/255)**2.2 for i in (1,3,5)]+[1],'metallicFactor':0,'roughnessFactor':.85}} for r in materials]
 j={'asset':{'version':'2.0','generator':'FreeCAD / bare GLB reference conversion'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':[],'materials':mats,'buffers':[{'byteLength':0}],'bufferViews':[],'accessors':[]}
 data=bytearray()
 def write(payload,kind,comp,target,rows,mm=False):
  while len(data)%4:data.append(0)
  bi=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':len(data),'byteLength':len(payload),'target':target})
  data.extend(payload)
  q={'bufferView':bi,'componentType':comp,'count':len(rows),'type':kind}
  if mm:q.update(min=list(map(min,zip(*rows))),max=list(map(max,zip(*rows))))
  j['accessors'].append(q)
  return len(j['accessors'])-1
 for o in objects:
  vv,ff=o.Shape.tessellate(.1);pts=[(v.x/1000,v.z/1000,-v.y/1000) for v in vv]
  assert len(ff)==12 and all(0<=i<len(pts) for f in ff for i in f)
  # Split tessellated vertices by face for sharp edges; attach explicit normals.
  p=[];n=[]
  for f in ff:
   a,b,c=[pts[k] for k in f]
   norm=(App.Vector(*b)-App.Vector(*a)).cross(App.Vector(*c)-App.Vector(*a));norm.normalize()
   p.extend((a,b,c));n.extend([(norm.x,norm.y,norm.z)]*3)
  into=lambda r:b''.join(struct.pack('<3f',*v) for v in r)
  attrs={'POSITION':write(into(p),'VEC3',5126,34962,p,True),'NORMAL':write(into(n),'VEC3',5126,34962,n)}
  k=len(j['nodes']);j['scenes'][0]['nodes'].append(k);j['nodes'].append({'name':o.Name,'mesh':k})
  j['meshes'].append({'primitives':[{'attributes':attrs,'material':materials.index(o.Role),'mode':4}]})
 j['buffers'][0]['byteLength']=len(data)
 head=json.dumps(j,separators=(',',':')).encode()
 head+=b' '*((-len(head))%4)
 model.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(head)+len(data))+struct.pack('<I4s',len(head),b'JSON')+head+struct.pack('<II',len(data),0x004e4942)+data)
 return {'nodes':len(j['nodes']),'triangles':len(j['nodes'])*12}
def sweep(a,others):
 b=a.Shape.BoundBox
 moved=Part.makeBox(b.XLength,b.YLength,b.ZLength+500,App.Vector(b.XMin,b.YMin,b.ZMin))
 return [o.Name for o in others if o is not a and moved.common(o.Shape).Volume>1e-4]
def run():
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('template_dir',type=Path);a=p.parse_args()
 c=json.loads((a.output/'bridge-cad.json').read_text());t=json.loads((a.output/'bridge-terrain.json').read_text())
 tests={}
 for k,study in c.items():
  d=App.openDocument(str(a.output/f'Bridge-{k}.FCStd'));o=[ob for ob in d.Objects if ob.TypeId=='Part::Box']
  # Independent artifact readback, validate against the published coordinate ledger
  for i in o:
   q=next(p for p in study['parts'] if p['id']==i.Name);bb=i.Shape.BoundBox
   assert all(abs(x-y)<1e-6 for x,y in zip([bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax],q['low_mm']+q['high_mm']))
  deck=next(x for x in o if x.Name=='D00'); girder=next(x for x in o if x.Name=='G0')
  wrong=sweep(girder,o);assert deck.Name in wrong
  deck_hits=sweep(deck,o); assert not deck_hits
  girder_hits=sweep(girder,[x for x in o if x.Role!='deck plank']); assert not girder_hits
  tests[k]={'glb':pack_model(a.output/f'Bridge-{k}.glb',o),'motion':{'stroke_mm':500,'D00_without_fixings':deck_hits,'girder_before_deck_lift_blocked_by':wrong,'girder_after_all_deck_removed':girder_hits,'note':'Nominal continuous vertical swept rectangles, no screws/pins, unloaded geometry only. No workers, equipment or supported live floor are assumed. Reverse free geometric path only.'}}
  App.closeDocument(d.Name)
 (a.output/'bridge-transfer.json').write_text(json.dumps(tests,indent=2),encoding='utf8')
 (a.output/'data.js').write_text('window.BRIDGE_DATA='+json.dumps({'model':c,'terrain':t,'tests':tests,'palette':PALETTE},ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
 for f in ('index.html','START-BRIDGE.cmd','README.md'):(a.output/f).write_bytes((a.template_dir/f).read_bytes())
if __name__=='__main__':run()
