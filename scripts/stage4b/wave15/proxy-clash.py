"""Recreate the Yamanaka #83 roof proxy mathematically and check intersection with fixed Wave 14."""
import json
import sys
from pathlib import Path
from native import *
src,_=w14.roof.upper.read_fixed('rafter-one',S)
d={}
for side in ('E','W'):
    proxy=place(slope(0,1600,-1520,1520,0,60),0,0,6620,side=='W')
    d[side]={'per_rafter_mm3':{}}
    for n,q in src.items():
        if n.startswith('Rafter_'+side+'_'):
            d[side]['per_rafter_mm3'][n]=proxy.common(q).Volume
    d[side]['total_mm3']=sum(d[side]['per_rafter_mm3'].values())
    assert abs(d[side]['total_mm3']-50_085_000)<.01
print(json.dumps({'proxy_source':'yamanaka-historical-terrain 4d0aedaa66f4052ee6a1598e28a1e34d83689fa3 research/issue82-west-tower/make_roof_proxy.py','subject_basis':W14_HEAD,'proxy_interference':d},indent=2))
