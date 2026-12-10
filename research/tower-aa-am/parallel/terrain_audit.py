# Independent fixed GLB reader and exact rectangle/triangle extrema via unordered candidate vertices,
# not the implementation's polygon clipper. Works at affine comparator transform only.
import hashlib,zipfile,json,struct,math,itertools,numpy as np, pathlib
P=pathlib.Path('/workspace/scratch/e622c1e9421e/tower-next-input/Yamanaka-Castle-R8-Windows.zip')
B=pathlib.Path('/tmp/tower-next/bridge/out')
with zipfile.ZipFile(P) as z:
 raw=z.read(next(n for n in z.namelist() if n.endswith('/honmaru-A.glb')))
assert hashlib.sha256(raw).hexdigest()=='3db8771ddc40b651c14ecb27adeaa650009f42998e1a425f96bec0af42b36f1b'
n=struct.unpack_from('<I',raw,12)[0];h=json.loads(raw[20:20+n]);p=h['meshes'][0]['primitives'][0]
def arr(i,dt,num=1):
 a=h['accessors'][i];v=h['bufferViews'][a['bufferView']];return np.frombuffer(raw,dt,count=a['count']*num,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0))
xyz=arr(p['attributes']['POSITION'],'<f4',3).reshape(-1,3).astype(float)
inds=arr(p['indices'],'<u4').reshape(-1,3)
u=np.array([188.02-171.39,-41.14+30.71]);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
xz=xyz[:,[0,2]]-np.array([171.39,-30.71]);local=np.column_stack((xz@u,xz@v,xyz[:,1]))
tri=local[inds]
lo=tri.min(axis=1);hi=tri.max(axis=1)
t=json.loads((B/'bridge-terrain.json').read_text());c=json.loads((B/'bridge-cad.json').read_text())
def extrema(rect,plane):
 xmin,ymin,xmax,ymax=rect;low=[xmin,ymin];high=[xmax,ymax];vals=[]
 sub=tri[(lo[:,0]<=xmax)&(hi[:,0]>=xmin)&(lo[:,1]<=ymax)&(hi[:,1]>=ymin)]
 cs=np.array(list(itertools.product((xmin,xmax),(ymin,ymax))))
 for p in sub:
  det=np.linalg.det(np.column_stack((p[:,:2],np.ones(3))))
  if abs(det)<1e-9:continue
  f=np.linalg.solve(np.column_stack((p[:,:2],np.ones(3))),p[:,2])
  good=lambda q:all(low[k]-1e-8<=q[k]<=high[k]+1e-8 for k in [0,1])
  def add(q):
   if good(q):vals.append(plane(q[0])-(f[0]*q[0]+f[1]*q[1]+f[2]))
  for q in p[:,:2]:add(q)
  X=np.column_stack((p[:,:2],np.ones(3))).T
  for q in cs:
   if min(np.linalg.solve(X,[*q,1]))>=-1e-8:add(q)
  for a,b in zip(p,np.roll(p,-1,axis=0)):
   d=b-a
   for k in [0,1]:
    if abs(d[k])<1e-9:continue
    for x in (low[k],high[k]):
     r=(x-a[k])/d[k]
     if -1e-8<=r<=1+1e-8:add(a+r*d)
 assert vals
 return min(vals),max(vals)
result={}
for key,cases in t['cases'].items():
 part={x['id']:x for x in c[key]['parts']}
 result[key]={}
 for label,pose in cases.items():
  base=pose['startStationM']; datum=pose['startDeckDatumM']; slope=pose['caseGradePercent']/100
  calc=[]
  for item in pose['girders']+pose['bearings']:
   p=part[item['part']];x,y,z=p['low_mm'];X,Y,Z=p['high_mm'];r=(base+x*.001,y*.001,base+X*.001,Y*.001)
   mn,mx=extrema(r,lambda s:datum+slope*(s-base)+z*.001)
   diff=max(abs(mn-item['clearanceMinM']),abs(mx-item['clearanceMaxM']))
   assert diff<1e-6,(key,label,item['part'],diff)
   calc.append([item['part'],mn,mx,diff])
  result[key][label]={'checks':len(calc),'max_error_m':max(row[3] for row in calc)}
print(json.dumps(result,indent=2))
