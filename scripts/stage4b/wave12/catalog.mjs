import {readFile,writeFile} from 'node:fs/promises';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';
const dir='assembly/stage4b-wave12',cad='cad/stage4b/timber-upper-frame';
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const prior=await read('assembly/stage4b-wave11/catalog.json');
const {schema_version,unit,frame,basis}=prior;
const baseline_commit='56cc298aa228458c2fdb74bc6763eba816d84d2a';
const definitions=[];
for(const [stem,id,label] of [
 ['upper-one','TIMBER-UPPER-BAY-D','第12便｜上部架構・一間（参考）'],
 ['upper-two','TIMBER-UPPER-TWO-BAY-D','第12便｜上部架構・二間共有列（参考）'],
 ['upper-slope','TIMBER-UPPER-STEP-D','第12便｜上部架構・支持面高低差120 mm（参考）'],
 ['upper-post','TIMBER-UPPER-POST-D','第12便｜上部柱 180×180×2160 mm'],
 ['upper-cross-beam','TIMBER-UPPER-CROSS-BEAM-D','第12便｜上部梁 2280×180×200 mm'],
 ['upper-eave-girder','TIMBER-UPPER-EAVE-GIRDER-D','第12便｜桁 180×2280×180 mm'],
 ['upper-eave-girder-two','TIMBER-UPPER-EAVE-GIRDER-TWO-D','第12便｜二間桁 180×4380×180 mm'],
 ['upper-notched-floor','TIMBER-UPPER-NOTCHED-FLOOR-D','第12便｜柱開口付き床板（参考）'],
]){
 const manifest=cad+'/'+stem+'.manifest.json',m=await read(manifest);
 if(m.assembly_id!==id||m.basis!==basis||m.cad_eligibility!=='reference_only'||m.files.glb.path!==stem+'.glb') throw Error('Wave 12 manifest mismatch: '+manifest);
 definitions.push({id,upstream_id:id,revision:m.revision,basis,pose:null,subset:null,
   eligibility:'reference_only',label,nodes:m.parts.map(p=>p.glb_node),ports:{},manifest,
   glb:cad+'/'+m.files.glb.path,glb_sha256:m.files.glb.sha256});
}
definitions.push(prior.definitions.find(d=>d.id==='TIMBER-EDGE-BAY-D'));
const catalog={schema_version,unit,frame,basis,baseline_commit,definitions};
await writeFile(dir+'/catalog.json',JSON.stringify(catalog,null,2)+'\n');
for(const [i,name] of ['example','example-two','example-slope'].entries()){
 const d=definitions[i];
 await writeFile(dir+'/'+name+'.json',await saveAssembly(catalog,{
  schema_version:2,unit,frame,basis,catalog_commit:baseline_commit,connections:[],
  instances:[{id:'UpperFrame01',definition_id:d.id,revision:d.revision,pose:null,translation_m:[0,0,0],yaw_quarters:0}],
 }));
}
