#!/usr/bin/env python3
"""Flatten exact CAD tessellation as Stage 4-A reference GLB + manifest; no external assets."""
from collections import Counter
from hashlib import sha256
import json, math, struct, sys
from pathlib import Path

REV='WG-SUPPORT-P2-R1'
ROOT='cad/stage4b/west-gate-support-p2/'
ASSEMBLY='assembly/stage4b-west-gate-support-p2/'
ROLES={'plinth':'支持台','seat':'交換式受け座','lower-keeper':'下部保持材','keeper-peg':'下部保持ピン','upper-lock-pin':'抜け止め固定ピン',
       'upper-back':'上部案内・後半','upper-front':'上部案内・前半','upper-pivot':'上部軸',
       'upper-stop':'上部抜け止め','guide-peg-1':'上部案内ピン1','guide-peg-2':'上部案内ピン2',
       'support-1':'模型上の仮支持1','support-2':'模型上の仮支持2'}
BASE={
 'b':(.46,.24,.09,1), 'r':(.34,.16,.07,1), 'post':(.30,.15,.055,1), 'lintel':(.30,.15,.055,1),
 'plinth':(.37,.39,.42,1), 'seat':(.20,.28,.36,1), 'lower-keeper':(.69,.32,.075,1),'keeper-peg':(.72,.34,.075,1),'upper-lock-pin':(.78,.42,.11,1),
 'upper-back':(.20,.28,.36,1), 'upper-front':(.36,.30,.16,1),'upper-pivot':(.16,.18,.20,1),
 'upper-stop':(.69,.32,.075,1),'support-1':(.48,.34,.15,1),'support-2':(.48,.34,.15,1),
 'base':(.48,.47,.43,1), 'foot':(.49,.45,.37,1), 'guide-peg-1':(.72,.34,.075,1),'guide-peg-2':(.72,.34,.075,1),
}
def role(name):
    name=name[2:] if name[:2] in ('L-','R-') else name
    if name.startswith('B') and name[1:].isdigit():return 'b'
    if name.startswith('R') and name[1:].isdigit():return 'r'
    return name

def writejson(p,v):
    p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def bound(points):
    return [min(a) for a in zip(*points)]+[max(a) for a in zip(*points)]
def translate(data, origin):
    return {**data,'p':[[p[i]-origin[i] for i in range(3)] for p in data['p']]}
def color_mesh(label,data):
    # Faceted certified tessellation rather than applying cosmetic smoothing across hard edges.
    ps=[(p[0]*.001,p[2]*.001,-p[1]*.001) for p in data['p']]; P=[];N=[]
    for shape in data['f']:
        assert len(shape)==3
        a,b,c=(ps[i] for i in shape);d=[b[i]-a[i] for i in range(3)];e=[c[i]-a[i] for i in range(3)]
        n=[d[1]*e[2]-d[2]*e[1],d[2]*e[0]-d[0]*e[2],d[0]*e[1]-d[1]*e[0]]
        len_=math.sqrt(sum(x*x for x in n))
        if len_ < 1e-14: continue
        normal=tuple(x/len_ for x in n);P.extend((a,b,c));N.extend([normal]*3)
    assert len(P)>0,label
    return P,N

def glb(scene):
    j={'asset':{'version':'2.0','generator':'FreeCAD tessellation / workshop export'},
       'scene':0,'scenes':[{'nodes':list(range(len(scene)))}], 'nodes':[], 'meshes':[],
       'materials':[],'buffers':[{'byteLength':None}],'bufferViews':[],'accessors':[]}
    data=bytearray()
    def acc(seq,extents):
        l=len(j['bufferViews']);size=len(seq)*12
        j['bufferViews'].append({'buffer':0,'byteOffset':len(data),'byteLength':size,'target':34962})
        data.extend(b''.join(struct.pack('<fff',*x) for x in seq))
        v={'bufferView':l,'componentType':5126,'count':len(seq),'type':'VEC3'}
        if extents:
            v['min']=bound(seq)[:3];v['max']=bound(seq)[3:]
        j['accessors'].append(v)
        return len(j['accessors'])-1
    for label,s in scene.items():
        clr=BASE.get(role(label),(.31,.25,.18,1))
        mi=len(j['materials']);j['materials'].append({'name':role(label),'pbrMetallicRoughness':
            {'baseColorFactor':clr, 'roughnessFactor':.8,'metallicFactor':.05},'doubleSided':True})
        p,n=color_mesh(label,s)
        unique={}; points=[];normals=[];indices=[]
        for src,normal in zip(p,n):
            key=(src,tuple(round(x,8) for x in normal))
            index=unique.get(key)
            if index is None:
                index=len(points);unique[key]=index;points.append(src);normals.append(normal)
            indices.append(index)
        pa,na=acc(points,True),acc(normals,False)
        view=len(j['bufferViews']);size=len(indices)*4
        j['bufferViews'].append({'buffer':0,'byteOffset':len(data),'byteLength':size,'target':34963})
        data.extend(struct.pack('<'+'I'*len(indices),*indices))
        j['accessors'].append({'bufferView':view,'componentType':5125,'count':len(indices),'type':'SCALAR','min':[0],'max':[len(points)-1]})
        j['meshes'].append({'primitives':[{'attributes':{'POSITION':pa,'NORMAL':na},
                                           'indices':len(j['accessors'])-1,'material':mi}]})
        j['nodes'].append({'name':label,'mesh':len(j['meshes'])-1,
            'extras':{'assembly_revision':REV,'basis':'D','cad_eligibility':'reference_only'}})
    j['buffers'][0]['byteLength']=len(data)
    h=json.dumps(j,separators=(',',':')).encode()
    h+=b' '*((-len(h))%4)
    return struct.pack('<IIIII',0x46546c67,2,12+8+len(h)+8+len(data),len(h),0x4e4f534a)+h+struct.pack('<II',len(data),0x004e4942)+data

def generate(mpath,target):
    models=json.loads(mpath.read_text());catalog=[];single_seen=set()
    (target/ROOT).mkdir(exist_ok=True,parents=True);(target/ASSEMBLY).mkdir(exist_ok=True,parents=True)
    def add(stem,label,scene):
        raw=glb(scene); dest=ROOT+stem;sha=sha256(raw).hexdigest(); (target/(dest+'.glb')).write_bytes(raw)
        ident='WG-P2-'+stem.upper()
        parts=[{'glb_node':name,'unit_id':role(name),'bounds_m':[round(v*.001,7) for v in bound(s['p'])]}
            for name,s in scene.items()]
        writejson(target/(dest+'.manifest.json'), {'schema_version':1,'assembly_id':ident,
             'revision':REV,'basis':'D','cad_eligibility':'reference_only','unit':'m','frame':'right-handed-Z-up',
             'files':{'glb':{'path':stem+'.glb','sha256':sha,'size_bytes':len(raw)}},'parts':parts})
        catalog.append({'id':ident,'upstream_id':ident,'revision':REV,'basis':'D','pose':None,'subset':None,
            'eligibility':'reference_only','label':label,'nodes':list(scene),'ports':{},
            'manifest':dest+'.manifest.json','glb':dest+'.glb','glb_sha256':sha})
    for msg in ['assembly','service']:
        for width in ['4200','4600']:
            name=width+'-'+msg; model=models[name]
            add(name,'西木戸口｜'+width+' mm '+('参考組立' if msg=='assembly' else '仮支持・受け座を外した中間状態'),model)
    for name,mesh in (*models['4200-assembly'].items(),*models['4200-service'].items()):
        r=role(name)
        if r not in ROLES or name in single_seen:continue
        single_seen.add(name)
        b=bound(mesh['p']);add(name.lower(),('左側' if name.startswith('L-') else '右側')+'｜'+ROLES[r],
            {name:translate(mesh,b[:3])})
    for name in sorted(set(models)-set(['4200-assembly','4600-assembly','4200-service','4600-service'])):
        if name.lower().startswith(('lower-','upper-')):
            add(name.lower(),'比較模型｜'+name,models[name])
    c={'schema_version':1,'unit':'m','frame':'right-handed-Z-up','basis':'D',
       'baseline_commit':'fa4782474d191e92139b144d4708a2eb14b695b3','definitions':catalog}
    writejson(target/(ASSEMBLY+'catalog.json'),c)
    writejson(target/(ASSEMBLY+'workshop-catalog.json'),
         {**c,'definitions':[d for d in catalog if '-SERVICE' not in d['id'] and not d['id'].startswith(('WG-P2-LOWER-','WG-P2-UPPER-'))]})
    print({k:len(v) for k,v in models.items()}, 'defs',len(catalog))

if __name__=='__main__': generate(Path(sys.argv[1]),Path(sys.argv[2]))
