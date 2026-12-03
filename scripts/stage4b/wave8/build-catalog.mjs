import {readFile,writeFile} from 'node:fs/promises';
import {sitingDocument} from '../../../assembly/stage4b-wave8/siting.mjs';

const read=async path=>JSON.parse(await readFile(path,'utf8'));
const gate=await read('assembly/stage4b-wave7/catalog.json');
const prior=await read('assembly/stage4b-wave3/catalog.json');
const design=await read('assembly/stage4b-wave3/design.json');
const root='cad/stage4b/west-gate-wave8';
const spec=await read(root+'/spec.json');
const definitions=[...gate.definitions,prior.definitions.find(row=>row.id==='YAM-WEST-LINTEL')];
for(const [id,part] of Object.entries(spec.parts)){
  const manifest=root+'/'+part.stem+'.manifest.json';
  const meta=await read(manifest);
  definitions.push({
    id,upstream_id:id,revision:spec.revision,pose:null,subset:null,basis:'D',eligibility:'reference_only',
    label:part.label,nodes:[part.node],ports:part.ports,manifest,
    glb:meta.files.glb.repository_path,glb_sha256:meta.files.glb.sha256,
  });
}
const catalog={...gate,baseline_commit:'0779dbe3e3658d9c6899c43957f01ef4f8a538f8',definitions};
const target=process.argv[2];
if(!target)throw Error('Specify a new empty output directory.');
await writeFile(target+'/catalog.json',JSON.stringify(catalog,null,2)+'\n',{flag:'wx'});
await writeFile(target+'/example.json',await sitingDocument(catalog,design),{flag:'wx'});
