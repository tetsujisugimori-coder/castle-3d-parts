"""Overlay CAD parametric envelopes against unmodified, hash-pinned R8 DEM triangles. No real-world approval."""
import argparse,csv,hashlib,io,json,math,struct,zipfile
from collections import defaultdict
from pathlib import Path
R8='80f1e15a179cca81fd3482c5b2c80a173cc6e7270088abe78244e1d755f5846d'
GLB='3db8771ddc40b651c14ecb27adeaa650009f42998e1a425f96bec0af42b36f1b'
AX=((171.39,-30.71),(188.02,-41.14))
AXIS_LEN=math.dist(*AX)
U=tuple((b-a)/AXIS_LEN for a,b in zip(*AX));V=(-U[1],U[0])
POSE={'A':(0,580.56075),'B':(0,581.31036),'C':(.65,581.32496)}
GROUND_TOL=.010  # numerical visualization threshold, not field error/resolution or real fit tolerance
EPS=1e-7
def sha(b):return hashlib.sha256(b).hexdigest()
def altitude(x,z):return ((x-AX[0][0])*U[0]+(z-AX[0][1])*U[1],(x-AX[0][0])*V[0]+(z-AX[0][1])*V[1])
def read_triangles(raw):
 if sha(raw)!=GLB:raise ValueError("R8 honmaru-A.glb pin mismatch")
 magic,ver,length=struct.unpack_from('<4sII',raw)
 assert (magic,ver,length)==(b'glTF',2,len(raw))
 ln,typ=struct.unpack_from('<II',raw,12); assert typ==0x4E4F534A
 h=json.loads(raw[20:20+ln]); off=28+ln
 p=h['meshes'][0]['primitives'][0]
 assert len(h['nodes'])==len(h['meshes'])==1 and not h['nodes'][0].keys() & {'matrix','translation','rotation','scale'}
 def get(i,types):
  q=h['accessors'][i];v=h['bufferViews'][q['bufferView']]
  assert not q.get('sparse') and not v.get('byteStride')
  fmt=types[q['componentType']];n=struct.calcsize(fmt);pos=off+v.get('byteOffset',0)+q.get('byteOffset',0)
  return tuple(struct.iter_unpack(fmt,raw[pos:pos+n*q['count']]))
 pos=get(p['attributes']['POSITION'],{5126:'<3f'}); ids=get(p['indices'],{5125:'<I'})
 assert len(pos)==72000 and len(ids)==428766
 # Trim the physical coverage to a fixed capture envelope large enough for all variants and approach stubs.
 local=[(*altitude(x,z),y) for x,y,z in pos]
 flat=[q[0] for q in ids];tri=[]
 for i,j,k in zip(flat[::3],flat[1::3],flat[2::3]):
  a,b,c=local[i],local[j],local[k]; ss=(a[0],b[0],c[0]);tt=(a[1],b[1],c[1])
  if min(ss)<=22 and max(ss)>=-2 and min(tt)<=2 and max(tt)>=-2:tri.append((a,b,c))
 return tri
def clip(pp,scalar):
 if not pp:return []
 result=[]
 for x,y in zip(pp[-1:]+pp[:-1],pp):
  a,b=scalar(x),scalar(y)
  if (a>=0)!=(b>=0):result.append(tuple((k*b-l*a)/(b-a) for k,l in zip(x,y)))
  if b>=0:result.append(y)
 return result
def area(pp):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pp,pp[1:]+pp[:1])))/2 if pp else 0
def height(tri,x,t):
 found=[]
 for a,b,c in tri:
  u=(b[0]-a[0],b[1]-a[1]);v=(c[0]-a[0],c[1]-a[1]);q=(x-a[0],t-a[1])
  det=u[0]*v[1]-u[1]*v[0]
  if abs(det)<EPS:continue
  l=(q[0]*v[1]-q[1]*v[0])/det;m=(u[0]*q[1]-u[1]*q[0])/det
  if min(l,m,1-l-m)>-1e-8:found.append(a[2]+l*(b[2]-a[2])+m*(c[2]-a[2]))
 if not found:return None
 if max(found)-min(found)>1e-5:raise ValueError("Ambiguous DEM")
 return found[0]
def contact(tri,extent,plane):
 # Piecewise-linear exact on every clipped triangular polygon; no claim about terrain between the source vertices.
 x0,x1,t0,t1=extent;differences=[];covered=tol_area=0
 for a,b,c in tri:
  ss=(a[0],b[0],c[0]);tt=(a[1],b[1],c[1])
  if max(ss)<x0 or min(ss)>x1 or max(tt)<t0 or min(tt)>t1:continue
  p=list((a,b,c))
  for i,v,sgn in [(0,x0,1),(0,x1,-1),(1,t0,1),(1,t1,-1)]:p=clip(p,lambda q:sgn*(q[i]-v))
  if area(p)<=1e-12:continue
  d=lambda u:plane(u[0])-u[2]
  differences.extend((d(n),n[0],n[1]) for n in p)
  covered+=area(p)
  tol_area+=area(clip(clip(p,lambda q:d(q)+GROUND_TOL),lambda q:GROUND_TOL-d(q)))
 rect=(x1-x0)*(t1-t0)
 if not differences or abs(covered-rect)>max(1e-8,rect*1e-6):
  return {'status':'UNKNOWN','coverage':covered/rect}
 lo=min(differences);hi=max(differences)
 return {'status':'MEASURED_MESH_ONLY','coverage':covered/rect,'within10mm_area_fraction':tol_area/rect,
         'clearanceMinM':lo[0],'clearanceMaxM':hi[0],'maxFloatM':max(0,hi[0]),'maxInterferenceM':max(0,-lo[0]),
         'minStationOffsetM':list(lo[1:]),'maxStationOffsetM':list(hi[1:])}
def demo_checks():
 def flat(h,c):
  return [((0,0,h),(1,0,h+c),(0,1,h)),((0,1,h),(1,0,h+c),(1,1,h+c))]
 assert abs(contact(flat(0,0),(0,1,0,1),lambda x:0)['within10mm_area_fraction']-1)<EPS
 assert abs(contact(flat(0,0),(0,1,0,1),lambda x:.03)['maxFloatM']-.03)<EPS
 assert abs(contact(flat(0,0),(0,1,0,1),lambda x:-.03)['maxInterferenceM']-.03)<EPS
 c=contact(flat(0,.05),(0,1,0,1),lambda x:.025)
 assert abs(c['maxFloatM']-.025)<EPS and abs(c['maxInterferenceM']-.025)<EPS and abs(c['within10mm_area_fraction']-.4)<EPS
 assert contact(flat(0,0),(0,2,0,1),lambda x:0)['status']=='UNKNOWN'
 c=contact([((0,0,0),(1,0,0),(.46,.52,.037)),((1,0,0),(1,1,0),(.46,.52,.037)),((1,1,0),(0,1,0),(.46,.52,.037)),((0,1,0),(0,0,0),(.46,.52,.037))],(0,1,0,1),lambda x:0)
 assert abs(c['maxInterferenceM']-.037)<EPS
 return ['exact planar contact','positive float','penetration','cross-slope and contact-band area','missing coverage is unknown','off-grid peak detectable']
def measure(cad,tri):
 result={}
 for typ,d in cad.items():
  st,z=POSE[typ];leg=d['length_mm']/1000;end=st+leg
  a,b=(height(tri,s,0) for s in (st,end))
  if None in [a,b]:raise ValueError('Missing one or both endpoints')
  parts=d['parts'];width=d['width_mm']/1000
  modes={}
  for mode in ['R6_flat_replayed_on_R8_mesh','R8_endmatched_CAD_envelope']:
   grade=(b-a)/leg if mode.startswith('R8') else 0; z0=a if grade or mode.startswith('R8') else z
   def plane(s):return z0+grade*(s-st)
   def box_measure(p):
    lo,hi=p['low_mm'],p['high_mm']
    result=contact(tri,(st+lo[0]/1000,st+hi[0]/1000,lo[1]/1000,hi[1]/1000),lambda s:plane(s)+lo[2]/1000)
    return {'part':p['id'],**result}
   gs=[box_measure(p) for p in parts if p['role']=='girder'];fs=[box_measure(p) for p in parts if p['id'] in d['base_ids']]
   bases_test=all(p.get('maxFloatM',math.inf)<=GROUND_TOL+EPS and p.get('maxInterferenceM',math.inf)<=GROUND_TOL+EPS for p in fs)
   ends=[]
   for s,dir in [(st,-1),(end,1)]:
    sides=[height(tri,s,t) for t in (-width/2,0,width/2)]; base=height(tri,s+dir,0)
    ends.append({'stationM':s,'centerStepM':plane(s)-sides[1],'deckVsMeshStepsAcrossM':[plane(s)-q if q is not None else None for q in sides],
                 'unbuilt1mApproachSampleMeshM':base, 'approachModel':'NOT MODELED; 1m centerline sample only, no access/grade approval'})
   profiles=[]
   for j in range(101):
    s=st+leg*j/100
    profiles.append({'stationM':s,'groundM':height(tri,s,0),'deckM':plane(s),'nominalGirderUndersideM':plane(s)+next(p['low_mm'][2] for p in parts if p['role']=='girder')/1000})
   modes[mode]={'startStationM':st,'endStationM':end,'startDeckDatumM':z0,'caseGradePercent':grade*100,'endSteps':ends,'girders':gs,'bearings':fs,
    'allBearingFacesWithin10mmOfMesh':bases_test,'approachContinuity':'NOT ESTABLISHED','deckContinuity':'geometrically continuous nominal CAD; terrain comparison is affine deck datum, not edited CAD','profile':profiles,'decision':'HOLD; no approved surveys, approach alignment, foundation, or design.'}
  result[typ]=modes
 return result
def run():
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--r8-zip',type=Path);p.add_argument('--dem-glb',type=Path);p.add_argument('--r8-legacy-json',type=Path);a=p.parse_args()
 if a.r8_zip and a.dem_glb:raise SystemExit('Use only one terrain input.')
 result={'nominalSyntheticControls':demo_checks(),'axes':'R8 local scene meters; X east, Z grid south, Y absolute height. Bridge positive transverse is defined by [-U_z,U_x]; source station 0→19.63012 reference only, not historical bearings.',
         'r8Reference':{'head':'7c51e8759ead0cb20242524e0ea3c9e76617dc31','tree':'6b89dce636d4db69d5c669c4ab67ba28451d5f9d','hash':R8},
         'r6Reference':{'head':'0f521739fb55ba296b0235914c888af8df6cb314','oldEndStepsM':{'A':[1.114688,.699783],'B':[1.864298,1.883543],'C':[2.104751,1.887993]},
                        'oldBasis':'PR #106 exact R6 honmaru-A.glb and R6 placement; not same measurement as R8 end-matched interior'}
        }
 if a.r8_zip:
  if sha(a.r8_zip.read_bytes())!=R8:raise SystemExit('Wrong pinned R8 package.')
  with zipfile.ZipFile(a.r8_zip) as z:
   name,=[n for n in z.namelist() if n.endswith('/honmaru-A.glb')]
   raw=z.read(name)
  result['inputEvidence']='pinned R8 ZIP + pinned GLB SHA'
 elif a.dem_glb:
  raw=a.dem_glb.read_bytes();result['inputEvidence']='Pinned preserved DEM GLB shared by R6/R8, standalone bytes only; R8 package itself not materialized'
 else:raw=None
 result['rawMesh']={'assetSha256':GLB,'method':'clip actual projected triangles to oriented rectangles; compare affine height residual on clipped vertices; x=station, y=transverse (mm CAD→m scene). Supports near contact band ±0.010 m. Reference threshold only. Ground geotechnical/microtopography unknown. CAD parts are not rebuilt to slope; overlay is an affine datum comparison.'}
 result['cases']=measure(json.loads((a.output/'bridge-cad.json').read_text()),read_triangles(raw)) if raw else None
 if result['cases'] is None:result['inputEvidence']='Terrain asset not available; synthetic controls only; real comparisons NOT_RUN.'
 if a.r8_legacy_json:
  legacy=json.loads(a.r8_legacy_json.read_text())
  result['legacyR8']=legacy
 out=a.output/'bridge-terrain.json';out.write_text(json.dumps(result,indent=2),encoding='utf-8')
 if result['cases']:
  cols=['type','pose','start_step_m','end_step_m','max_girder_interference_m','max_base_float_m','max_base_burial_m','footprints_within_threshold','access_continuity']
  with (a.output/'terrain-summary.csv').open('w',newline='',encoding='utf-8-sig') as f:
   w=csv.writer(f);w.writerow(cols)
   for k,rows in result['cases'].items():
    for pose,r in rows.items():
     mx=lambda v,n:max((x[n] for x in v if n in x),default=None) if all(n in x for x in v) else None
     w.writerow([k,pose,*(x['centerStepM'] for x in r['endSteps']),mx(r['girders'],'maxInterferenceM'),mx(r['bearings'],'maxFloatM'),mx(r['bearings'],'maxInterferenceM'),r['allBearingFacesWithin10mmOfMesh'],r['approachContinuity']])
if __name__=='__main__':run()
