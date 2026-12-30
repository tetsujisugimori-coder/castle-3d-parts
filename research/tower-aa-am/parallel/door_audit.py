import json,numpy as np
from scipy.optimize import linprog
from pathlib import Path
base=Path('/tmp/tower-next/door')
d=json.loads((base/'AJ-input.json').read_text())
r=json.loads((base/'AJ-results.json').read_text())
delta=[];agree=0;coverage={}
for c in r['result']:
 k=str(c['width_mm']); w=d[k];a=c['alpha'];F=w['W_N'];cg=w['cg_mm'];ax=w['axis_xy_mm'];stage=c['stage']
 Vseat=(1-a)*F if c['seat'] else 0.
 lever=r['lever_mm']; H=[(v-u)*(1-a)*F/lever if c['ideal_couple'] else 0 for v,u in zip(cg,ax)]
 b=np.array([F-Vseat,cg[0]*F-ax[0]*Vseat-H[0]*lever,cg[1]*F-ax[1]*Vseat-H[1]*lever])
 bb=[w['pads_r0_xy_bounds_and_top_mm'][x] for x in c['pad_points']]
 def solve(points):
  if abs(F-Vseat-a*F)>1e-6:return False
  xy=np.array(points)
  return bool(linprog(np.zeros(len(points)), A_eq=np.array([np.ones(len(points)),xy[:,0],xy[:,1]]),b_eq=b,bounds=(0,None),method='highs').success)
 center=solve([((x+x2)/2,(y+y2)/2) for x,y,_,x2,y2 in bb])
 full=solve([(xp,yp) for x,y,_,x2,y2 in bb for xp in (x,x2) for yp in (y,y2)])
 agree+=center==c['compression_equilibrium']
 if full!=center:delta.append([k,stage,c['kind'],center,full])
 coverage[(k,c['kind'])]=coverage.get((k,c['kind']),0)+1
print(json.dumps(dict(center_agreement=agree,total=len(r['result']),full_face_new_equilibria=delta,case_coverage={' '.join(k):v for k,v in coverage.items()}),indent=2))
assert agree==len(r['result'])
