"""Nominal recheck of fixed B CAD; no scope expansion or physical safety claim.
Arguments candidate.FCStd audit.json output.json; run in FreeCAD Python.
"""
import itertools,math,json,sys,hashlib
from pathlib import Path
import FreeCAD as A, Part
P=Path(sys.argv[1]); audit=json.loads(Path(sys.argv[2]).read_text())
V=A.Vector
d=A.openDocument(str(P))
M={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-5}
A.closeDocument(d.Name)
def B(a): 
 b=a.BoundBox;return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
E=1e-5
def box(x,y,z,dx,dy,dz):return Part.makeBox(dx,dy,dz,V(x,y,z))
def near(a,b,eps=0):return all(max(a[k],b[k])<=min(a[k+3],b[k+3])+eps for k in range(3))
MB={n:B(q) for n,q in M.items()}
def vol(a,b):
 return a.common(b).Volume if near(B(a),B(b),-E) else 0
def boxdist(a,b):return math.sqrt(sum(max(a[k]-b[k+3],b[k]-a[k+3],0)**2 for k in range(3)))
def facepatch(a,b,p,sign):
 z=p[2];f=Part.Face(Part.Wire([Part.makeCircle(5.,V(*p),V(0,0,1))]))
 cover=0.
 for aa,bb in itertools.product(a.Faces,b.Faces):
  if tuple(aa.normalAt(0,0))[2]*sign<.9999 or tuple(bb.normalAt(0,0))[2]*sign>-.9999:continue
  if not near(B(aa),B(f),E) or not near(B(bb),B(f),E):continue
  cover+=aa.common(bb).common(f).Area
 return {'center_xyz_mm':p,'disk_radius_mm':5,'intersection_area_mm2':cover,'expected_area_mm2':f.Area,'full_disk_inside':abs(cover-f.Area)<.0001}
detail={}
for side,x in [('L',100),('R',753)]:
 n='BReceiver_'+side
 p=x+23.5
 detail[side]={'lower':facepatch(M[n],M['Beam_N'],[p,865,3060],-1),
               'upper':facepatch(M[n],M['Beam_N'],[p,980,3165],1)}
 # Four-component rectangular union plus keeper disk ignored, an exact over-envelope for the unloaded straight axis path.
 S=305.
 boxes=[(x,713,3100,47,301.5,65),(x,835,3060,47,179.5,40),(x,713,3165,47,22.5,33),(x,835.5,3165,47,12.5,33)]
 qs=[box(a,b-S,c,l,w+S,h) for a,b,c,l,w,h in boxes]
 for q in qs:assert q.isValid()
 excluded={n,'BKeeper_'+side,'LadderTopBracket'}
 detail[side]['receiver_unloaded_sweep_mm']=S
 detail[side]['receiver_unloaded_sweep_hits']={t:max(vol(q,s) for q in qs) for t,s in M.items() if t not in excluded and any(vol(q,s)>1e-4 for q in qs)}
 # Only geometry; lifting Floor_08 itself can remain blocked. Pin service cycle cannot be inferred by staged pose.
 key=Part.makeCylinder(5.95,374.,V(p,957,3053))
 detail[side]['keeper_sweep_after_Floor_08_removal_hits']={t:u for t,s in M.items() if t not in {n,'Beam_N','BKeeper_'+side,'Floor_08'} and (u:=vol(key,s))>1e-4}
 # Small finite rotations: not a contact model or rotational continuum proof.
 rr={}
 for j,sign in itertools.product(range(3),[-1,1]):
  xyz=[0,0,0];xyz[j]=1
  q=M[n].copy();q.rotate(V(p,900,3112),V(*xyz),.25*sign)
  rr['XYZ'[j]+'%+d'%sign]={t:u for t in ['Beam_N','BKeeper_'+side,'LadderTopBracket'] if (u:=vol(q,M[t]))>1e-4}
 detail[side]['sampled_orientation_025deg_hits']=rr
# Same mandatory/reference oracle, revised *route* only. Foot placement/handling remain unproven.
route=[(-180,-1250,1),(-180,-625,1),(225,-625,1),(225,40,1),(225,40,52),(225,116,52),(310,116,52),(310,460,3260),(310,260,3301),(310,-130,3301)]
def envelope(a,b,d):return box(*(min(x,y) for x,y in zip(a,b)),*(abs(x-y)+v for x,y,v in zip(a,b,d)))
baseline=[360,245,1650]
reference=[460,300,1800]
def check_path(route,size):
 r=[]
 for j,(a,b) in enumerate(itertools.pairwise(route)):
  delta=[y-x for x,y in zip(a,b)]
  count=math.ceil(max(abs(v) for v in delta)/5) if sum(bool(k) for k in delta)>1 else 1
  hits={};minD=float('inf');closest=None
  for k in range(count):
   q=envelope([a[n]+delta[n]*k/count for n in range(3)],[a[n]+delta[n]*(k+1)/count for n in range(3)],size)
   bounds=B(q)
   for lo,n in sorted((boxdist(bounds,bb),n) for n,bb in MB.items()):
    if lo>=minD and lo>0:break
    if lo==0:
     hit=vol(q,M[n])
     if hit>1e-4:hits[n]=max(hit,hits.get(n,0.))
    if lo<minD:
     dist=q.distToShape(M[n])[0]
     if dist<minD: minD,closest=dist,n
  r.append({'segment':j,'sweeps':count,'hits_mm3':hits,'minimum_separation_lower_bound_mm':minD,'closest':closest})
 return r
paths={n:check_path(route,size) for n,size in [('mandatory',baseline),('reference',reference)]}
routeC=[(-180,-1250,1),(-180,-625,1),(225,-625,1),(225,40,1),(225,40,52),(225,75,52),(225,460,3260),(225,260,3301),(225,-130,3301)]
pathsC={n:check_path(routeC,size) for n,size in [('mandatory',baseline),('reference',reference)]}
A8=M['Floor_08']
faces=[f for f in A8.Faces if tuple(f.normalAt(0,0))[2]<-.999 and abs(B(f)[2]-3240)<E]
lift=[f.extrude(V(0,0,260)) for f in faces]
board={n:u for n,s in M.items() if n!='Floor_08' and (u:=max([vol(q,s) for q in lift],default=0))>1e-4}
# Explicit equilibrium faults. Reduced oracle, scope not full structure or contacts under wear.
C=audit['equilibrium']['cases']
faults={'rear_cap_removed':{'expected':'all fail reduced pitch balance','observed':sum(c['unresisted_without_rear_moment_Nmm']>.01 for c in C)},
        'left_receiver_removed':{'expected':'near-center test cannot close transverse moment with only right fixed load station','example_projected_X':C[0]['equivalent_Z0_position_mm'][0],
                                 'right_station_mm':776.5,'residual_from_right_station_Nmm':abs((C[0]['equivalent_Z0_position_mm'][0]-776.5)*500)},
        'keeper_removed_unilateral_path':{'expected':'at least one outward load cannot be reacted by pocket rear stop (no friction; other hypothetical restraints not counted)',
                                        'observed_positive_Y_reaction_cases':sum(any(e['y']>1e-6 for e in c['reactions']) for c in C)},
        'artificial_geometry_injection':{'expected':'axis sweep definite volume when fixture placed inside certified B path','measured_mm3':vol(box(105,712,3110,12,20,12),box(100,408,3100,47,606.5,65))}}
out={'candidate_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'bearing_by_CAD_disk':detail,'original_route_failures_preserved':{n:p['detected_stage_failures'] for n,p in audit['AC'].items()},
     'revised_same_envelopes_route':route,'paths':paths,'alternate_route_c':routeC,'paths_c':pathsC,'protocol':'Axis-aligned full-size envelope. Subsegment boxes contain entire continuous translation. Separation is a conservative lower bound; no articulated limbs or assurance of weight transfer/climb; 51 mm lift needs an explicit contact model. PASS geometry does not certify human use.',
     'Floor_08_upward_sweep_200mm_hits':board,'full_maintenance_route':'HOLD; direct floor lift under wall is blocked, loaded support transfer unverified, geometry alone is not authorization.',
     'faults':faults}
Path(sys.argv[3]).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('bearing',[(k,v['lower']['full_disk_inside'],v['upper']['full_disk_inside']) for k,v in detail.items()])
for name,r in list(paths.items())+[('C-'+k,v) for k,v in pathsC.items()]:
 print(name,'collision segments',[(j['segment'],list(j['hits_mm3'])) for j in r if j['hits_mm3']],'minimum',min(j['minimum_separation_lower_bound_mm'] for j in r))
print('AD',{s:(d['receiver_unloaded_sweep_hits'],d['keeper_sweep_after_Floor_08_removal_hits']) for s,d in detail.items()},'floor 08',board)
