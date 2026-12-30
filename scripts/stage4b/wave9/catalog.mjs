import {readFile,writeFile,copyFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';
const input=process.argv[2];
if(!input)throw Error('Require new Wave 9 native-output directory');
const assembly='assembly/stage4b-wave9',cad='cad/stage4b/timber-underfloor';
const read=async path=>JSON.parse(await readFile(path,'utf8'));
const json=x=>JSON.stringify(x,null,2)+'\n';
const design=await read(join(assembly,'design.json'));
const definitions=[];
await mkdir(cad,{recursive:true});
for(const [name,id,label] of [
  ['one',design.id,'西櫓・床下架構 一間（試作D）'],
  ['two','TIMBER-UNDERFLOOR-TWO-BAY-D','床下架構 二間・共用列（試作D）'],
  ['slope','TIMBER-UNDERFLOOR-STEP-D','床下架構 支持面高低差120 mm（試作D）'],
  ['girder','TIMBER-UNDERFLOOR-GIRDER-D','床下架構 中央受け梁'],
  ['bearing-post','TIMBER-UNDERFLOOR-POST-D','床下架構 中央支持柱'],
]){
  const stem='underfloor-'+name, files={};
  for(const [kind,ext] of [['cad','FCStd'],['step','step'],['blender','blend'],['glb','glb']]){
    const file=stem+'.'+ext;
    const bytes=await readFile(join(input,file));
    await copyFile(join(input,file),join(cad,file),1);
    files[kind]={path:file,sha256:createHash('sha256').update(bytes).digest('hex')};
  }
  const mesh=await read(join(input,stem+'.mesh-transfer.json'));
  const parts=Object.entries(mesh).map(([glb_node,{bounds_m}])=>({glb_node,bounds_m}));
  const revision=design.revision,basis=design.basis;
  const manifest=stem+'.manifest.json';
  await writeFile(join(cad,manifest),json({schema_version:1,assembly_id:id,revision,basis,
    cad_eligibility:'reference_only',source:{path:design.source_cad,sha256:design.source_sha256},
    files,parts}),{flag:'wx'});
  definitions.push({id,upstream_id:id,revision,basis,pose:null,subset:null,eligibility:'reference_only',
    label,nodes:parts.map(p=>p.glb_node),ports:{},
    manifest:join(cad,manifest),glb:join(cad,files.glb.path),glb_sha256:files.glb.sha256});
}
const catalog={schema_version:1,unit:'m',frame:design.frame,basis:design.basis,
  baseline_commit:'b3fd5c5c18d9061596b0c804315ec041e661dbaf',definitions};
await writeFile(join(assembly,'catalog.json'),json(catalog),{flag:'wx'});
const example=await saveAssembly(catalog,{schema_version:2,unit:'m',frame:design.frame,basis:design.basis,
  catalog_commit:catalog.baseline_commit,instances:[{
    id:'Underfloor01',definition_id:design.id,revision:design.revision,pose:null,translation_m:[0,0,0],yaw_quarters:0,
  }],connections:[]});
await writeFile(join(assembly,'example.json'),example,{flag:'wx'});
