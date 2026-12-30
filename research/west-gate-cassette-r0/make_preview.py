"""Convert the verified FreeCAD triangulation to GLB and a standalone Canvas preview."""
from pathlib import Path
import hashlib, json, sys
out=Path('out'); exporter=Path(sys.argv[1])
# Frozen Rev5 generator's geometry/export routines, without its candidate file writer.
scope={'__name__':'reference_glb'}
prefix=exporter.read_text().split('def generate(mpath,target):')[0]
exec(compile(prefix,str(exporter),'exec'),scope)
scope['glb'].__globals__['REV']='WG-SVC-CASSETTE-R0'
data=json.loads((out/'geometry.json').read_text())
colors={'base':'#2b5c83','cassette':'#ed8951','core':'#ad643f','cap':'#64b2a1'}
defs=[]
for stem,p in data.items():
 model={k:{'p':v['vertices'],'f':v['faces']} for k,v in p.items()}
 for k in p:
  if 'support-' in k or stem=='support-exploded':
   color=colors[k.rsplit('-',1)[1]].lstrip('#');scope['BASE'][scope['role'](k)]=tuple(int(color[i:i+2],16)/255 for i in (0,2,4))+(1,)
 raw=scope['glb'](model);name=stem+'.glb';sha=hashlib.sha256(raw).hexdigest();(out/name).write_bytes(raw)
 id='WG-SVC-CASSETTE-'+stem.upper()
 parts=[{'glb_node':k,'unit_id':scope['role'](k),'bounds_m':[round(c*.001,7) for c in v['bounds_mm']]} for k,v in p.items()]
 manifest={'schema_version':1,'assembly_id':id,'revision':'WG-SVC-CASSETTE-R0','basis':'D','cad_eligibility':'reference_only','unit':'m','frame':'right-handed-Z-up','files':{'glb':{'path':name,'sha256':sha,'size_bytes':len(raw)}},'parts':parts}
 (out/(stem+'.manifest.json')).write_text(json.dumps(manifest,indent=2)+'\n')
 defs.append({'id':id,'upstream_id':id,'revision':'WG-SVC-CASSETTE-R0','basis':'D','pose':None,'subset':None,'eligibility':'reference_only','label':'西木戸口｜仮支持比較 '+stem,'nodes':list(p),'ports':{},'manifest':stem+'.manifest.json','glb':name,'glb_sha256':sha})
(out/'preview-catalog.json').write_text(json.dumps({'schema_version':1,'unit':'m','frame':'right-handed-Z-up','basis':'D','baseline_commit':'f20f86cb6cc91d64b694fd70673f59e4bd54e7b1','definitions':defs},ensure_ascii=False,indent=2)+'\n')
html=Path('preview.in.html').read_text().replace('%%CAD%%',json.dumps(data,separators=(',',':')))
(out/'門扉仮支持-参考模型.html').write_text(html)
