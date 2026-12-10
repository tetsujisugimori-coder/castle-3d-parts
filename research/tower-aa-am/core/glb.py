"""JSON debug mesh to glTF 2 GLB, deliberately stock-Python and reference only."""
import array,json,math,struct,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:3])
parts=json.loads(src.read_text())
data=bytearray()
v=[]; acc=[]; m=[]
g={'asset':{'version':'2.0','generator':'Castle CAD model-only reference'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':m,'bufferViews':v,'accessors':acc,'buffers':[{}],
   'materials':[{'name':name,'pbrMetallicRoughness':{'baseColorFactor':color,'roughnessFactor':.82,'metallicFactor':.0},'doubleSided':True} for name,color in [
       ('timber-frame',[.54,.35,.19,1]),('floor',[.61,.45,.27,1]),('ladder',[.39,.25,.1,1]),('new receiver',[.94,.42,.08,1]),('pin/reference stone',[.42,.49,.6,1])]]}
roleid=dict(frame=0,floor=1,ladder=2,**{'new-wood':3,'new-stone':4})
def add(seq,role,minmax=False):
 b=array.array('f',seq)
 if sys.byteorder!='little': b.byteswap()
 off=len(data);data.extend(b.tobytes());v.append({'buffer':0,'byteOffset':off,'byteLength':len(data)-off,'target':34962})
 a={'bufferView':len(v)-1,'componentType':5126,'count':len(seq)//3,'type':'VEC3'}
 if minmax:
  a['min']=[min(seq[i::3]) for i in range(3)];a['max']=[max(seq[i::3]) for i in range(3)]
 acc.append(a);return len(acc)-1
for row in parts:
 vs=[(x,z,-y) for x,y,z in row['vertices']]
 ps=[];ns=[]
 for f in row['faces']:
  a,b,c=[vs[i] for i in f]
  u=[b[i]-a[i] for i in range(3)]; w=[c[i]-a[i] for i in range(3)]
  n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]]
  l=math.sqrt(sum(x*x for x in n))
  if l<1e-11:continue
  ps+=list(a)+list(b)+list(c);ns+=[x/l for x in n]*3
 if ps:
  m.append({'name':row['name'],'primitives':[{'attributes':{'POSITION':add(ps,'position',True),'NORMAL':add(ns,'normal')},'material':roleid.get(row['role'],0)}]})
  g['scenes'][0]['nodes'].append(len(g['nodes']))
  g['nodes'].append({'name':row['name'],'mesh':len(m)-1})
g['buffers'][0]['byteLength']=len(data)
inp=json.dumps(g,separators=(',',':')).encode()
inp+=b' '*(-len(inp)%4)
res=struct.pack('<4sII',b'glTF',2,28+len(inp)+len(data))+struct.pack('<I4s',len(inp),b'JSON')+inp+struct.pack('<I4s',len(data),b'BIN\0')+data
assert len(res)==struct.unpack_from('<I',res,8)[0]
out.write_bytes(res)
print(len(g['nodes']),len(res))
