import {readFile,writeFile,copyFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';
const input=process.argv[2];
if(!input) throw Error('Expected new native output directory');
const assembly='assembly/stage4b-wave10',cad='cad/stage4b/timber-joist-restraint';
const read=async p=>JSON.parse(await readFile(p,'utf8')),json=v=>JSON.stringify(v,null,2)+'\n';
const {id,basis,revision,frame,baseline_commit}=await read(join(assembly,'design.json'));
const baseline='assembly/stage4b-wave9/catalog.json';
const base=(await read(baseline)).definitions[0];
const definitions=[base];
await mkdir(cad,{recursive:true});
for(const [stem,key,label] of [
  ['c2',id,'第10便 C2｜中央受け梁の肩付き座・一間（参考）'],
  ['two','TIMBER-RESTRAINED-TWO-BAY-D','第10便 C2｜二間共有列（参考）'],
  ['slope','TIMBER-RESTRAINED-STEP-D','第10便 C2｜支持面高低差120 mm（参考）'],
  ['saddle','TIMBER-JOIST-SADDLE-GIRDER-D','第10便｜肩付き中央受け梁'],
  ['c1','TIMBER-JOIST-STUDY-END-D','第10便 C1｜根太端と外周梁の差込み（比較）'],
  ['c3','TIMBER-JOIST-STUDY-BLOCK-D','第10便 C3｜無固定横つなぎ（比較）'],
  ['c4','TIMBER-JOIST-STUDY-COMBINED-D','第10便 C4｜肩付き座と差込みの併用（比較）']
]){
  const files={};
  for (const [kind,ext] of [['cad','FCStd'],['step','step'],['blender','blend'],['glb','glb']]){
    const file='joist-'+stem+'.'+ext, bytes=await readFile(join(input,file));
    await copyFile(join(input,file),join(cad,file),1);
    files[kind]={path:file,sha256:createHash('sha256').update(bytes).digest('hex')};
  }
  const mesh=await read(join(input,'joist-'+stem+'.mesh-transfer.json'));
  const parts=Object.entries(mesh).map(([glb_node,{bounds_m}])=>({glb_node,bounds_m}));
  const manifest=join(cad,'joist-'+stem+'.manifest.json');
  const ref=(await read('assembly/stage4b-wave9/catalog.json')).definitions.find(d=>d.id===(stem==='two'
    ?'TIMBER-UNDERFLOOR-TWO-BAY-D':stem==='slope'?'TIMBER-UNDERFLOOR-STEP-D':base.id));
  const upstream=await read(ref.manifest);
  const source={path:join(cad,'..','timber-underfloor',upstream.files.cad.path),sha256:upstream.files.cad.sha256};
  await writeFile(manifest,json({schema_version:1,assembly_id:key,revision,basis,cad_eligibility:'reference_only',
    source,files,parts}),{flag:'wx'});
  definitions.push({id:key,upstream_id:key,revision,basis,pose:null,subset:null,eligibility:'reference_only',
    label,nodes:parts.map(p=>p.glb_node),ports:{},manifest,glb:join(cad,files.glb.path),glb_sha256:files.glb.sha256});
}
const catalog={schema_version:1,unit:'m',frame,basis,baseline_commit,definitions};
await writeFile(join(assembly,'catalog.json'),json(catalog),{flag:'wx'});
for(const [name,definition_id] of [['example',id],['example-two','TIMBER-RESTRAINED-TWO-BAY-D']]){
  await writeFile(join(assembly,name+'.json'),await saveAssembly(catalog,{schema_version:2,unit:'m',frame,basis,
    catalog_commit:baseline_commit,instances:[{id:'Underfloor01',definition_id,revision,pose:null,
      translation_m:[0,0,0],yaw_quarters:0}],connections:[]}),{flag:'wx'});
}
