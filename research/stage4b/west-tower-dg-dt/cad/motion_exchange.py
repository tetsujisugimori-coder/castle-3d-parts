"""Strict research exchange of per-route envelopes, not a human safety/structural declaration."""
import json, math, sys
from pathlib import Path
def exchange(name,t):
    if name not in ('D1','D2','D3','D4','D5','D5R','old'):raise ValueError('unknown design')
    p=t['routeMm'];m=t['models']
    if len(p)<2 or any(len(x)!=3 or any(not math.isfinite(y) for y in x) for x in p):raise ValueError('invalid route')
    frames=sum(math.ceil(math.dist(a,b)/24)+1 for a,b in zip(p,p[1:]))
    sizes=[]
    for model in m:
        hit=model['frameHits']
        dims=[model[k] for k in ('heightMm','widthMm','depthMm')]
        keys=[r['sample'] for r in hit]
        if (not all(isinstance(x,(int,float)) and math.isfinite(x) and x>0 for x in dims)
            or model['samples']!=frames or len(set(keys))!=len(keys)
            or any(not 0<=k<frames for k in keys) or len(hit)!=model['frameHitSamples']
            or any(not r['parts'] for r in hit)):raise ValueError('invalid frame evidence')
        sizes.append({'assumedBodyHeightWidthDepthMm':dims,'hitFrameCount':len(hit),'allSolidHitFrameCount':model['allSolidHitSamples'],'hitFrames':hit,'nearestClearanceMm':None})
    return {'schema':'castle-motion-envelope/0.1','designId':name,'sourceKind':'FreeCAD B-rep; rigid box assumption','units':'mm','axes':'CAD local Z-up','anchors':p,'direction':'as sampled; not biomechanics','sampleStepMaxMm':24,'sampleFrames':frames,'sharedAnchorsDuplicated':True,'check':'positive intersection volume, frame only','models':sizes,'minimumClearanceStatus':'UNKNOWN','adoption':'NOT_ACCEPTED'}
if __name__=='__main__':
    t=Path(sys.argv[2]);print(json.dumps(exchange(sys.argv[1],json.loads(t.read_text())),ensure_ascii=False,indent=2))
