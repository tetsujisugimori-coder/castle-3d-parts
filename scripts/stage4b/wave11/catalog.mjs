import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';

const dir='assembly/stage4b-wave11', cad='cad/stage4b/timber-edge-support';
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const previous=await read('assembly/stage4b-wave10/catalog.json');
const baseline_commit='cf6df620650a4d24d0727f5f9d215f384b76a3c4';
const {schema_version,unit,frame,basis}=previous;
const definitions=[previous.definitions.find(d=>d.id==='TIMBER-RESTRAINED-BAY-D')];
for(const [stem,key,label] of [
  ['edge-one','TIMBER-EDGE-BAY-D','第11便 D2｜外周支持・一間（参考）'],
  ['edge-two','TIMBER-EDGE-TWO-BAY-D','第11便 D2｜二間共有列（参考）'],
  ['edge-slope','TIMBER-EDGE-STEP-D','第11便 D2｜支持面高低差120 mm（参考）'],
  ['outer-seat-beam','TIMBER-OUTER-SEAT-BEAM-D','第11便｜片側支持座付き外周梁'],
  ['shared-seat-beam','TIMBER-SHARED-SEAT-BEAM-D','第11便｜両側支持座付き共有梁']
]){
  const manifest=join(cad,stem+'.manifest.json').replaceAll('\\','/');
  const m=await read(manifest);
  if(m.assembly_id!==key||m.basis!==basis||m.cad_eligibility!=='reference_only'||m.files.glb.path!==stem+'.glb')
    throw Error('Wave 11 manifest identity mismatch: '+manifest);
  definitions.push({id:key,upstream_id:key,revision:m.revision,basis,pose:null,subset:null,eligibility:'reference_only',
    label,nodes:m.parts.map(p=>p.glb_node),ports:{},manifest,
    glb:`${cad}/${m.files.glb.path}`,glb_sha256:m.files.glb.sha256});
}
const catalog={schema_version,unit,frame,basis,baseline_commit,definitions};
await writeFile(join(dir,'catalog.json'),JSON.stringify(catalog,null,2)+'\n',{flag:'wx'});
for(const [name,d] of [['example',definitions[1]],['example-two',definitions[2]],['example-slope',definitions[3]]]){
  const instance={id:'Underfloor01',definition_id:d.id,revision:d.revision,pose:null,translation_m:[0,0,0],yaw_quarters:0};
  await writeFile(join(dir,name+'.json'),await saveAssembly(catalog,{
    schema_version:2,unit,frame,basis,catalog_commit:baseline_commit,instances:[instance],connections:[]
  }),{flag:'wx'});
}
