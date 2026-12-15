"""One focused D5 revision. Preserve all five experiment files and the previous source."""
from pathlib import Path
import sys,runpy,math,json,hashlib,itertools,csv
import FreeCAD as A,Part
home=Path(sys.argv[1]); post=(len(sys.argv)>2 and sys.argv[2]=="post"); R=home/'old'; O=home/'out'
namespace=dict(__name__='geometry_functions',sys=sys)
# Execute only utilities, not the original benchmark loop; preserve the frozen six-input evidence.
frozen=(home/'compare.py').read_text()
s=frozen.split("orig=R/")[0]+"\ndef exportdraw"+frozen.split("def exportdraw",1)[1].split("oldrows=",1)[0]
sys.argv=['compare.py',str(R),str(O)]
s=s+"\ndef top_area"+frozen.split("def top_area",1)[1].split("def load_edges",1)[0]
exec(compile(s,'comparison utilities','exec'),namespace)
box=namespace['box']; bb=namespace['bb']; vol=namespace['vol']; patch=namespace['patch']
def load(path):
 d=A.openDocument(str(path)); C={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape')};A.closeDocument(d.Name);return C
original=O/'WestTower-B-D5.FCStd'
C=load(original);prior=load(R/'cad/WestTower-B-Installed-D.FCStd')
record=dict(originalD5Sha256=hashlib.sha256(original.read_bytes()).hexdigest(),removedVolumeAtNotches={},supportAdded=[])
for n in ('DG_Floor_01','DG_Floor_08'):
 q=C[n]; v=q.Volume
 for post in (s for name,s in prior.items() if name.startswith('UpperPost_')):
  if vol(q,post)>1e-3:q=q.cut(post).removeSplitter()
 C[n]=q;record['removedVolumeAtNotches'][n]=round(v-q.Volume,4)
for n in ('DG_Stringer_L0','DG_Stringer_L1'):
 C[n]=C[n].cut(box(-1000,-1200,-500,2000,2400,500)).removeSplitter()
for n,q in list(C.items()):
 if n.startswith(('DG_Tread_R','DG_Stringer_R')):C[n]=patch(q,0,60,0)
 # Upper movement finishes away from south wall. Existing S beam and wall not cut.
for n in ('DG_Stringer_R0','DG_Stringer_R1'):
 # Study bearing relief removes only the exact overlap at the landing, leaving the landing solid intact.
 C[n]=C[n].cut(C['DG_Landing']).removeSplitter()
origclass=namespace['isst']
namespace['isst']=lambda n: origclass(n) and not n.startswith('DG_LandingLeg_')
C['DG_StepUpper']=box(80,-825,3240,540,190,60)
P=json.loads((O/'D5-trace.json').read_text())['routeMm']
# Move upper tread centres and align upper walking way with narrow upper step.
P=[(x,y+60,z) if x>0 and 1650<z<3300 else (x,y,z) for x,y,z in P[:-3]]
P += [(350,-635,3300),(350,-760,3300),(350,-875,3300)]
# Explicit geometric landing reactions to the model's lower boards, not ground capacity.
# Bases are tied neither to the floor frame nor to uplift/bracing in this isolated prototype.
for a,x in [('W',-580),('E',500)]:
 for b,y in [('Near',280),('Far',540)]:
  n=f'DG_LandingLeg_{a}_{b}'; C[n]=box(x,y,0,75,75,1590)
  record['supportAdded'].append(n)
# Project upper-flight stringer heel to ground study. Distinguish treads from hand/grasp provision (none).
for i,x in enumerate([80,560]):
 n=f'DG_RHeelLeg_{i}';z=bb(C[f'DG_Stringer_R{i}'])[2]
 C[n]=box(x,155,0,60,62,z);record['supportAdded'].append(n)
name='WestTower-B-D5R'
hits=namespace['check'](C);poses=namespace['sample'](C,P,[(1500,380,260),(1700,440,300),(1850,500,330)]);print(hits,flush=True)
if post:
 loaded=load(O/(name+'.FCStd'))
 assert set(loaded)==set(C) and all(abs(loaded[n].Volume-C[n].Volume)<.01 and loaded[n].isValid() and max(abs(a-b) for a,b in zip(bb(loaded[n]),bb(C[n])))<.0001 for n in C)
 step=Part.read(str(O/(name+'.step')))
 assert step.isValid() and len(step.Solids)==sum(len(s.Solids) for s in C.values())
 solids=len(step.Solids)
else:solids=namespace['docsave'](C,name)
record.update(staticPositiveOverlaps=hits,stepSolids=solids,parts=len(C),routeMm=P,models=poses)
namespace['mesh'](C,O/'D5R-mesh.json');namespace['exportdraw'](C,P,'D5R')
with (O/'D5R-parts.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['id','xmin','ymin','zmin','xmax','ymax','zmax','volume_mm3']);w.writerows([n,*bb(s),s.Volume] for n,s in sorted(C.items()))
section=(home/'detail.py').read_text().split("d5=document")[0].replace("if not n.startswith", "if n.startswith('DG_LandingLeg_') or not n.startswith"); extra=dict(__name__='fine_clearance')
exec(compile(section,'section utilities','exec'),extra)
record['actualSectionEdges']={key:extra['section'](C,O/f'D5R-Actual-{key}.svg',axis,k) for key,axis,k in [('Floor',2,3100),('Longitudinal',0,350),('Transverse',1,400)]}
# Pair observations only: exact common face of the identified coplanar top/bottom faces.
top=namespace['top_area']; landing=[]
for n in record['supportAdded']:
 upper='DG_Landing' if 'LandingLeg' in n else 'DG_Stringer_R'+n[-1]
 landing.append(dict(node=n,upper=upper,upperArea=top(C[upper],C[n]),lower=[(b,top(C[n],s)) for b,s in C.items() if b.startswith('W23LowerFloor') and top(C[n],s)>0]))
record['geometricSupports']=landing;record['landingsLoadedToGround']='UNKNOWN: lower-floor board load distribution, descending foot contacts, hand support, restraint/uplift, connection detailing and ground stiffness not established.'
record['declaration']='D5R lead for targeted further work only. CAD engineering/clearance screen, not physical or historical acceptance.'
(O/'D5R-trace.json').write_text(json.dumps(record,ensure_ascii=False,indent=2))
print('D5R',[(p['heightMm'],p['samples'],p['frameHitSamples'],p['allSolidHitSamples']) for p in poses],landing,flush=True)
scaled=extra['anatomy'](C,P)
(O/'D5R-body-part-screen.json').write_text(json.dumps(dict(method='Segmented synthetic envelope, discretized <=12mm with yaw per route segment; no own-stair contacts, complete dynamic control, or smooth turn analysis.',models=scaled),ensure_ascii=False,indent=2))
print('D5R finer',[(x['heightMm'],x['direction'],x['samples'],x['hitSamples']) for x in scaled],flush=True)

