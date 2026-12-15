import copy, json, sys
from pathlib import Path
from motion_exchange import exchange
t=json.loads(Path(sys.argv[1]).read_text())
x=exchange('D3',t)
assert x['sampleFrames']==244 and [i['hitFrameCount'] for i in x['models']]==[13,51,54]
assert x['adoption']=='NOT_ACCEPTED' and all(i['nearestClearanceMm'] is None for i in x['models'])
def change(field,i):return lambda v:v['models'][0].__setitem__(field,i)
for mutate in [change('samples',0),change('heightMm',-1),change('frameHitSamples',0),lambda t:t['models'][0]['frameHits'].append(t['models'][0]['frameHits'][0]),lambda t:t['routeMm'][0].__setitem__(1,float('inf'))]:
 y=copy.deepcopy(t);mutate(y)
 try:exchange('D3',y)
 except ValueError:pass
 else:raise AssertionError('invalid evidence accepted')
print('DQ exchange: normal 2/2, synthetic fault 5/5; no structural verdict derived')
