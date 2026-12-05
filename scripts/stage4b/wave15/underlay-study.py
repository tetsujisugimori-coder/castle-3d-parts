"""CAD-only underside comparisons U1/U2/U3; no comparators are formal parts."""
import json
import math
import sys
from pathlib import Path
from native import *
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=False,parents=True); base.OUT=out
src,_=w14.roof.upper.read_fixed('rafter-one',S)
ylo,yhi,_=params(src)
lo,hi=ylo-VERGE,yhi+VERGE
ratios={}
for a in ('U1','U2','U3'):
    if a=='U1':
        # 185mm nominal strips along the roof slope, with the residual board at the high-Y edge.
        e=[slope(0,TIP,y,min(y+185,hi),0,DECK) for y in [lo+185*i for i in range(math.ceil((hi-lo)/185))]]
        # A 70mm remnant is enough for this CAD comparison; not woodworking guidance.
    elif a=='U2':
        e=[deck(hi-lo)]
    else:
        # Representative battens are set across the rafters. No continuous base or roofing.
        e=[slope(x,x+50,lo,hi,0,35) for x in [50,255,460,665,870,1075,1280,1485]]
    sh={f'{a}_{side}_{i:02d}':place(p,0,0,RZ,side=='W')
        for side in ('E','W') for i,p in enumerate(e)}
    rafterContact={n:sum(area(p,q) for q in sh.values()) for n,p in src.items() if n.startswith('Rafter')}
    result=base.measure({**src,**sh})
    assert not result['intersections'] and all(area_>0 for area_ in rafterContact.values())
    ratios[a]={'parts':len(sh),'solids_total':len(src)+len(sh),'pairs':result['pairs'],
              'rafter_contacts_mm2':rafterContact, 'full_surface_backing':a!='U3'}
    base.out_model('underlay-study-'+a.lower(),sh)
(out/'underlay-study-report.json').write_text(json.dumps(ratios,indent=2)+'\n')
print({k:(d['parts'], min(d['rafter_contacts_mm2'].values()), max(d['rafter_contacts_mm2'].values())) for k,d in ratios.items()})
