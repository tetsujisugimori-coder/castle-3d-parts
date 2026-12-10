import sys,math,itertools,hashlib,json
from collections import Counter
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad/lib')
import FreeCAD as A,Part
root=Path('/tmp/tower-next')
old=next((root/'drawings/baseline/CAD').glob('tower-full.FCStd'))
new=root/'core/out/tower-full.FCStd'; step=new.with_suffix('.step')
def read(p):
 d=A.openDocument(str(p)); ret={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-5}; A.closeDocument(d.Name);return ret
a,b=map(read,[old,new])
def bounds(s):
 o=s.BoundBox;return tuple(getattr(o,x+y) for y in ['Min','Max'] for x in 'XYZ')
def signature(s):
 p=s.CenterOfMass if hasattr(s,'CenterOfMass') else s.Solids[0].CenterOfMass
 return tuple(round(x,3) for x in (*bounds(s),s.Volume,*p))
def vol(x,y):
 s,t=bounds(x),bounds(y)
 if any(min(s[i+3],t[i+3])-max(s[i],t[i])<1e-7 for i in range(3)):return 0.
 return x.common(y).Volume
unch=[]; changed=[]
for n in sorted(a.keys()&b.keys()):
 x,y=a[n],b[n]
 if signature(x)==signature(y) and abs(vol(x,y)-x.Volume)<1e-4:unch.append(n)
 else: changed.append(n)
cadStepSignatures=Counter(map(signature,b.values()))==Counter(map(signature,Part.read(str(step)).Solids))
interf=[(x,y,w) for x,y in itertools.combinations(b,2) if (w:=vol(b[x],b[y]))>1e-4]
def contains_point(s,p,z):
 # Actual CAD distance to vertical interface. Probe both receiver and beam bearing.
 return s.distToShape(Part.Vertex(A.Vector(*p,z)))[0]
def z_margin(s,t,p,z,max_r=200):
 # Numerical radial probes for independent approximate in-plane patch edge distance.
 def on(center):
  return max(contains_point(s,center,z),contains_point(t,center,z))<1e-7
 if not on(p):return 0
 vals=[]
 for k in range(64):
  th=k*math.pi/32;lo=0.;hi=max_r
  for _ in range(18):
   r=(lo+hi)/2;q=(p[0]+r*math.cos(th),p[1]+r*math.sin(th))
   if on(q):lo=r
   else:hi=r
  vals.append(lo)
 return min(vals)
margins={}
for side,x in [('L',123.5),('R',776.5)]:
 s=b['BReceiver_'+side]; beam=b['Beam_N']; margins[side]={'front_lower_approx_mm':z_margin(s,beam,(x,865),3060),'rear_upper_approx_mm':z_margin(s,beam,(x,980),3165)}
restraint={}
for label,axis,val in [('x-',0,-2),('x+',0,2),('y-',1,-2),('y+',1,2),('z+',2,2)]:
 q=b['LadderTopBracket'].copy(); d=[0,0,0];d[axis]=val; q.translate(A.Vector(*d))
 restraint[label]=[(n,w) for n,t in b.items() if n!='LadderTopBracket' and (w:=vol(q,t))>1e-4]
q={"base_sha":hashlib.sha256(old.read_bytes()).hexdigest(),"new_sha":hashlib.sha256(new.read_bytes()).hexdigest(),"parts":[len(a),len(b)],"unchanged":len(unch),"modified":changed,"removed":sorted(a.keys()-b.keys()),"added":sorted(b.keys()-a.keys()),"step_same_signatures":cadStepSignatures,"pair_num":len(b)*(len(b)-1)//2,"volume_conflicts":interf,"compression_at_nominal_centers_only":margins,"bracket_single_object_shift_mm2_contacts":restraint}
print(json.dumps(q,indent=2))
