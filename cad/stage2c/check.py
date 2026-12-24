"""Portable artifact verification, NOT a substitute for real CAD execution."""
import json,hashlib,math,sys,zipfile,xml.etree.ElementTree as E
from pathlib import Path
if not __debug__:
 raise RuntimeError("preservation checks require Python assertions enabled")
ROOT=Path(__file__).resolve().parents[2]
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def same(a,b):assert a==b,(a,b)
def finite(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def expected(rev):
 s=next(x for x in json.loads((ROOT/'cad/stage2b/spec.json').read_text())['revisions'] if x['id']==rev);out={}
 for u in s['units']:
  uid=u['instance_id'];p=u['parameters'];height=p['height'];width=p['width'];L=(p['count']-1)*p['spacing']+width
  out.update({uid+'-post-height':height,uid+'-post-centres':p['spacing'],uid+'-post-width':width,uid+'-post-depth':width,uid+'-unit-width':L})
  for i in range(1,3):out[uid+f'_Rail_{i:03d}-length']=L;out[uid+f'_Rail_{i:03d}-elevation']=height*i/3
 lo=min(u['position_m'][0]-((u['parameters']['count']-1)*u['parameters']['spacing']+u['parameters']['width'])/2 for u in s['units']);hi=max(u['position_m'][0]+((u['parameters']['count']-1)*u['parameters']['spacing']+u['parameters']['width'])/2 for u in s['units']);out['assembly-width']=hi-lo
 return out

def validate_dimensions(rows,rev,field='value_m',scale=1):
 ex=expected(rev);same(len(rows),19);same(set(x['id'] for x in rows),set(ex))
 for d in rows:assert finite(d[field]) and abs(d[field]/scale-ex[d['id']])<1e-8,d['id'];same(d['kind'],'true')

def validate_xml(xml,rows):
 r=E.fromstring(xml);objs={o.attrib['name']:o for o in r.findall('./ObjectData/Object')}
 def prop(obj,p):return objs[obj].find(f'./Properties/Property[@name="{p}"]')
 for d in rows:
  n=d['native_object'];w=d['witness'];same([(x.attrib['obj'],x.attrib['sub']) for x in prop(n,'References3D').findall('.//Link')],[(w,'Edge1')]);same([(x.attrib['obj'],x.attrib['sub']) for x in prop(n,'References2D').findall('.//Link')],[(d['view'].capitalize()+'View','')]);same(prop(n,'MeasureType').find('Integer').attrib['value'],'0');same(prop(n,'Arbitrary').find('Bool').attrib['value'],'false');same(prop(n,'FormatSpec').find('String').attrib['value'],'%.1f')
  expr={x.attrib['path']:x.attrib['expression'] for x in prop(w,'ExpressionEngine').findall('.//Expression')};same(expr,d['expressions'])
  pts=[float(prop(w,k).find('Float').attrib['value']) for k in ['X1','Y1','Z1','X2','Y2','Z2']];assert abs(math.dist(pts[:3],pts[3:])-d['value_mm'])<1e-6
 return True

def strict_object(pairs):
 out={}
 for k,v in pairs:
  assert k not in out,('duplicate approval field',k)
  out[k]=v
 return out

def validate_structural_receipt(root,current,actual,completion_policy,checker_path="cad/stage2c/check.py"):
 migration='evidence/stage4b/policy-migration/'
 archive_agents=migration+'AGENTS-pr81.md.txt'
 archive_checker=migration+'stage2c-check-pr81.py.txt'
 checker_before='b7992699ea60f7d827e6d1d8a1bfc56bebbe9e35e753477767b58352c67f697e'
 document_hash='81d343cf70fcc2c9a8d3d4179871e203c5dbb5dcb715cf8335cd3806d1e0a3b1'
 expected={
  'approved_policy_head':'baa870d908381d52d697b2a0b6132165ecc6cde0',
  'approved_policy_issue':95,
  'policy_document_sha256':document_hash,
  'files':{
   'AGENTS.md':{'previous':archive_agents,'before_sha256':completion_policy,'after_sha256':actual},
   'cad/stage2c/check.py':{'previous':archive_checker,'before_sha256':checker_before,'after_sha256':'07e95ba8d225dccd42df60bef221e0619225974d5f7f0d9f783bb65c47311612'},
  },
 }
 received=(root/(migration+'pr96-structural-policy.json')).read_bytes()
 same(json.loads(received,object_pairs_hook=strict_object),expected)
 same(received,(json.dumps(expected,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
 same(h(root/'docs/structural-design-principles.md'),document_hash)
 same(h(root/archive_checker),checker_before)
 same(h(root/checker_path),expected['files']['cad/stage2c/check.py']['after_sha256'])
 preceding=(root/archive_agents).read_bytes()
 same(hashlib.sha256(preceding).hexdigest(),completion_policy)
 assert len(current)>len(preceding) and current.startswith(preceding),'not the approved structural append'
 return preceding

def validate_aggregate_receipt(root,current):
 expected={'predecessor_head': 'c7c31d32a4364460fea07395b45d310b4e0bf023', 'source_pr_heads': {'45': '0db6e62c63df863447dc28f8f8ec3e7d818d9110', '73': '7fccf8fe3aa8c1d6687964d9c295daef98b2a93b'}, 'policy_append_sha256': '0487822a30fe212fb761aa0c339f6e5dc8cc4b6644f46efe16a88bf7da28fbdb', 'original_section_sha256': {'45': '39e1236a61f0f92647162bca9c95c18dfbe712a8de0b5572db8ed1d416e56804', '73': 'b731d52fc3813f1512750ecb79a53cc5a0fe74cc992d5af5db4313a9aa5a5117'}}
 expected['files']={'AGENTS.md':{'previous':'evidence/stage4b/policy-migration/AGENTS-pr96.md.txt','before_sha256':'7dfef3c32d4919c3ef2b2ed7d8f43b48c19c5f77d04903ce2b789968da559695','after_sha256':'946d7d6245f8fdcea599db05b2739791f0eb6639b24e8cd5c03ca18d99f25f16'},'cad/stage2c/check.py':{'previous':'evidence/stage4b/policy-migration/stage2c-check-pr96.py.txt','before_sha256':'07e95ba8d225dccd42df60bef221e0619225974d5f7f0d9f783bb65c47311612','after_sha256':h(Path(__file__))}}
 received=(root/'evidence/stage4b/policy-migration/pr73-aggregate-policy.json').read_bytes()
 same(json.loads(received,object_pairs_hook=strict_object),expected)
 same(received,(json.dumps(expected,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
 preceding=(root/'evidence/stage4b/policy-migration/AGENTS-pr96.md.txt').read_bytes()
 same(hashlib.sha256(preceding).hexdigest(),'7dfef3c32d4919c3ef2b2ed7d8f43b48c19c5f77d04903ce2b789968da559695')
 same(h(root/'evidence/stage4b/policy-migration/stage2c-check-pr96.py.txt'),'07e95ba8d225dccd42df60bef221e0619225974d5f7f0d9f783bb65c47311612')
 same(h(root/'cad/stage2c/check.py'),expected['files']['cad/stage2c/check.py']['after_sha256'])
 assert current.startswith(preceding) and len(current)>len(preceding),'not the approved aggregate append'
 same(hashlib.sha256(current[len(preceding):]).hexdigest(),expected['policy_append_sha256'])
 return preceding

def validate_policy_append(prior,current,baseline_hash,root=ROOT,checker_path='cad/stage2c/check.py'):
 # Both approved policy revisions and the historical prefix have fixed hashes.
 same(hashlib.sha256(prior).hexdigest(),baseline_hash)
 assembly_policy='9e369db30e5ec846a046be5ffbe3905b0bf8d860a0cb3d439bb0aa1c4d8285fe'
 completion_policy='a7243eb26d42c92ca9f524ef2f18155b6478bb389b584b026951e92ee428ee3f'
 actual=hashlib.sha256(current).hexdigest()
 if actual=='946d7d6245f8fdcea599db05b2739791f0eb6639b24e8cd5c03ca18d99f25f16':
  preceding=validate_aggregate_receipt(root,current)
  validate_policy_append(prior,preceding,baseline_hash,root,'evidence/stage4b/policy-migration/stage2c-check-pr96.py.txt')
  return
 if actual=='7dfef3c32d4919c3ef2b2ed7d8f43b48c19c5f77d04903ce2b789968da559695':
  preceding=validate_structural_receipt(root,current,actual,completion_policy,checker_path)
  validate_policy_append(prior,preceding,baseline_hash,root)
  return
 if actual==completion_policy:
  same(hashlib.sha256(current[:7717]).hexdigest(),assembly_policy)
 else:
  same(actual,assembly_policy)
 assert current.startswith(prior) and len(current)>len(prior),'not the approved append'

def check(root=ROOT,outputs=None):
 same(h(root/'design/stage2c/baseline.json'),'57f2855f39fb1642be5d838f53dd226e02a1e024505d912dedda69d79d53d47a');base=json.loads((root/'design/stage2c/baseline.json').read_text());same(base['commit'],'d1c367ca4b143cacc45ba8848b026701abf03b9c');same(len(base['hashes']),839)
 for p,hash in base['hashes'].items():
  if h(root/p)==hash:continue
  if p=='AGENTS.md':
   validate_policy_append((root/'evidence/stage4b/policy-migration/AGENTS.md.txt').read_bytes(),(root/p).read_bytes(),hash,root)
   continue
  allowed={'.github/workflows/pages.yml','scripts/research-cad.mjs','scripts/stage2b.mjs','tests/hypothesis-preservation.test.mjs','scripts/cad-prototype.mjs','scripts/design-register.mjs','scripts/verification-register.mjs','scripts/hypothesis-evidence.mjs','cad/stage2c/check.py'}
  assert p in allowed,('ORIGINAL_CHANGED',p)
  migration=json.loads((root/'design/stage2d/code-migrations.json').read_text())['files'];same(set(migration),allowed);entry=migration[p]
  same(entry['archive'],'design/stage2d/originals/'+p+'.txt');same(h(root/entry['archive']),hash);same(entry['before_sha256'],hash);same(h(root/p),entry['after_sha256'])
 results=[];outputs=outputs or root/'cad/stage2c/generated'
 for rev in ['B0','B1','B2']:
  p=outputs/rev;m=json.loads((p/'generation-manifest.json').read_text());same(m['revision'],rev);same(m['source_commit'],base['commit']);same(m['spec_sha256'],h(root/'cad/stage2b/spec.json'))
  required=['assembly.FCStd','assembly.step','assembly.blend','assembly.glb','native-audit.json','link-manifest.json','drawing.svg','native-front.svg','native-top.svg','native-side.svg']
  assert all(k in m['outputs'] for k in required)
  for f,hash in m['outputs'].items():assert Path(f).name==f;same(h(p/f),hash)
  for f,hash in m['source_scripts'].items():same(h(root/f),hash)
  a=json.loads((p/'native-audit.json').read_text());same(a['revision'],rev);same(a['native_linked_dimensions'],'PASS')
  for phase in ['created','reopened','restored']:validate_dimensions(a[phase],rev,'value_mm',1000)
  same(a['created'],a['restored']);same(len(a['fault_controls']),4);assert all(c['actual']=='REJECT' and c['exit']==1 for c in a['fault_controls'])
  with zipfile.ZipFile(p/'assembly.FCStd') as z:assert z.testzip() is None;validate_xml(z.read('Document.xml'),a['restored'])
  lm=json.loads((p/'link-manifest.json').read_text());same(lm['revision'],rev);same(lm['basis'],'D');same(lm['cad_eligibility'],'reference_only');validate_dimensions(lm['dimensions'],rev)
  svg=E.fromstring((p/'drawing.svg').read_text());same(svg.attrib['data-revision'],rev);labels=[e for e in svg.iter() if 'data-dimension-id' in e.attrib];same(len(labels),19)
  for e in labels:val=expected(rev)[e.attrib['data-dimension-id']];assert abs(float(e.attrib['data-value-m'])-val)<1e-8;same(e.attrib['data-kind'],'true');text=''.join(e.itertext());assert f'{val*1000:.1f} mm' in text
  same(len(lm['parts']),14);same(len(set(x['id'] for x in lm['parts'])),14)
  for part in lm['parts']:
   for view,id in part['svg_ids'].items():matches=[e for e in svg.iter() if e.attrib.get('id')==id];same(len(matches),1);same(matches[0].attrib['data-part-id'],part['id'])
  ba=json.loads((p/'blender-audit.json').read_text());ca=json.loads((p/'cad-audit.json').read_text())
  for phase in ['created','blend_reopened','glb_reopened']:
   same(ba[phase]['objects'],14)
   for v,w in zip(ba[phase]['dimensions_m'],ca['created']['dimensions_m']):assert abs(v-w)<1e-5
  results.append({'revision':rev,'dimensions':19,'parts':14,'native_archive':'PASS','cad_execution':'recorded separate real FreeCAD audit','outputs':len(m['outputs'])})
 return {'status':'PASS','preserved_files':839,'revisions':results}
if __name__=='__main__':print(json.dumps(check(),indent=2))
