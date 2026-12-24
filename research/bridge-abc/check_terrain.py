"""Overlay reference box extents against a supplied exact R6 honmaru-A.glb (not a survey)."""
import hashlib,math,struct,sys,json
from pathlib import Path
D=Path(__file__).resolve().parent
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=='3db8771ddc40b651c14ecb27adeaa650009f42998e1a425f96bec0af42b36f1b'
length,typ=struct.unpack_from('<II',raw,12)
meta=json.loads(raw[20:20+length]); assert typ==0x4E4F534A
off=28+length;P=tuple(struct.iter_unpack('<fff',raw[off:off+72000*12]))
X,Z,W,H=-109.5,-154.5,300,240
assert all((p[0],p[2])==(X+i%W,Z+i//W) for i,p in enumerate(P))
ix0=off+meta['bufferViews'][3]['byteOffset']; ix=struct.unpack_from('<428766I',raw,ix0)
for j in range(H-1):
 for i in range(W-1):
  k=6*(j*(W-1)+i);a=j*W+i
  assert ix[k:k+6]==(a,a+W,a+1,a+1,a+W,a+W+1)
def elevation(x,z):
  ix,iz=math.floor(x-X),math.floor(z-Z);u,v=x-X-ix,z-Z-iz;k=iz*W+ix
  assert 0<=ix<W-1 and 0<=iz<H-1
  a,b,c,d=(P[i][1] for i in (k,k+1,k+W,k+W+1))
  return a+u*(b-a)+v*(c-a) if u+v<=1 else d+(1-u)*(c-d)+(1-v)*(b-d)
atlas=json.loads((D/'r6-placement-source.json').read_text())
a,b=[(x,z) for x,_,z in atlas['anchorsScene']];L=math.dist(a,b);U=tuple((n-m)/L for m,n in zip(a,b));V=(-U[1],U[0])
def xyzt(s,t):return tuple(a[i]+s*U[i]+t*V[i] for i in range(2))
def h(s,t=0):return elevation(*xyzt(s,t))
def sampling(a,b,maxstep=.05):
 n=max(1,math.ceil((b-a)/maxstep));return [a+(b-a)*i/n for i in range(n+1)]
art=json.loads((D/'assessment.json').read_text())
out={}; profile={}
for r in atlas['variants']:
 ident=r['id']; m=r['metrics'];d=art[ident]; st=m['woodRangeStationM'][0]; deck=m['woodDeckElevationM']; end=st+d['length']/1000
 def pr(ob):
  x,y,z=[k/1000 for k in ob['origin']];dx,dy,dz=[k/1000 for k in ob['size']]
  grid=[h(s,t) for s in sampling(st+x,st+x+dx) for t in sampling(y-d['width']/2000,y+dy-d['width']/2000)]
  return {'part':ob['id'],'points':len(grid),'bottomToDemM':[round(deck-.032+z-max(grid),6),round(deck-.032+z-min(grid),6)]}
 bases=[pr(ob) for ob in d['parts'] if ob['id'] in d['base_ids']]
 ends=[round(deck-h(s),6) for s in (st,end)]
 girders=[pr(ob) for ob in d['parts'] if ob['role']=='girder']
 out[ident]={'stationStartM':st,'stationEndM':end,'floorElevationM':deck,'endStepsM':ends,'bases':bases,'girders':girders,'route':'NOT FIT: no wood-to-terrain route','classification':'Numerical reference, not historic or field surveyed'}
 profile[ident]={'length':end-st,'deck':deck,'edges':ends,'samples':[(round(s-st,6),round(h(s),6)) for s in sampling(st,end,.125)]}
(D/'terrain-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
(D/'terrain.js').write_text('window.TERRAIN='+json.dumps(profile)+';\n')
