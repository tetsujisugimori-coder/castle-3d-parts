"""Limited model extraction paths with conservative sweeps for the seat, samples for boards."""
from pathlib import Path
exec(compile(Path(__file__).with_name('support.py').read_text(),'support.py','exec'))
m=read(src/'tower-full.FCStd')
res={}
for side,x in [('L',100),('R',753)]:
 name='W23UpperSeat_'+side
 obstacles={n:t for n,t in m.items() if n!=name}
 # Exact unions for axis-aligned two-box candidate and two axis-aligned legs.
 tr1=box(x,669,3100,47,231,65).fuse(box(x,769,3060,47,131,40))
 tr2=box(x,669,3000,47,165,165).fuse(box(x,769,2960,47,65,140))
 fault=box(x+5,750,3150,8,10,25)
 res[name]={'sweep_south_then_down_mm':[66,100],
    'fixture_fault_swept_mm3':sum(vol(q,fault) for q in [tr1,tr2]),
    'collision':{n:max(u,v) for n,t in obstacles.items() if max(u:=vol(tr1,t),v:=vol(tr2,t))>1e-4}}
for name,q in m.items():
 if 'LowerFloor' not in name:continue
 other={n:t for n,t in m.items() if n!=name and near(bb(moved(q,z=21)),bb(t),42)}
 hits={}
 for k in range(0,44,2):
  p=moved(q,z=k)
  for n,t in other.items():
   if (v:=vol(p,t))>1e-4:hits[n]=max(v,hits.get(n,0.))
 res[name]={'vertical_sample_step_mm':2,'samples':22,'max_height_mm':42,'collision':hits}
(out/'path-check.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps(res))
