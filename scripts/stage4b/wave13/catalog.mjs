import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';

const dir='assembly/stage4b-wave13',cad='cad/stage4b/timber-roof-frame';
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const prior=await read('assembly/stage4b-wave12/catalog.json');
const {schema_version,unit,frame,basis}=prior;
const baseline_commit='55bafd31420ccf3c20b266a43a3e92e8706705a0';
const definitions=[];
for(const [stem,id,label,n] of [
 ['roof-one','TIMBER-ROOF-BAY-D','第13便｜小屋組と西櫓骨格・一間（参考）',39],
 ['roof-two','TIMBER-ROOF-TWO-BAY-D','第13便｜小屋組と西櫓骨格・二間共有列（参考）',62],
 ['roof-slope','TIMBER-ROOF-SLOPE120-D','第13便｜小屋組と西櫓骨格・支持面高低差120 mm（参考）',39],
 ['roof-post','TIMBER-ROOF-POST-D','第13便｜小屋束',1],
 ['roof-ridge-post','TIMBER-ROOF-RIDGE-POST-D','第13便｜棟束',1],
 ['roof-purlin','TIMBER-ROOF-PURLIN-D','第13便｜母屋・一間',1],
 ['roof-purlin-two','TIMBER-ROOF-PURLIN-TWO-D','第13便｜母屋・二間',1],
 ['roof-ridge','TIMBER-ROOF-RIDGE-D','第13便｜棟木・一間',1],
 ['roof-ridge-two','TIMBER-ROOF-RIDGE-TWO-D','第13便｜棟木・二間',1],
]){
 const manifest=cad+'/'+stem+'.manifest.json',m=await read(manifest);
 const glb=cad+'/'+stem+'.glb';
 const sha=createHash('sha256').update(await readFile(glb)).digest('hex');
 const nodes=m.parts.map(p=>p.glb_node);
 if(m.assembly_id!==id||m.basis!==basis||m.cad_eligibility!=='reference_only'||m.files.glb.path!==stem+'.glb'||m.files.glb.sha256!==sha||nodes.length!==n||new Set(nodes).size!==n||nodes.some(x=>typeof x!=='string'))throw Error('Wave 13 manifest mismatch: '+manifest);
 definitions.push({id,upstream_id:id,revision:m.revision,basis,pose:null,subset:null,
   eligibility:'reference_only',label,nodes,ports:{},manifest,glb,glb_sha256:sha});
}
// Reuse the same pinned CAD/GLB for a rigid roof-only placement.
for(const parent of definitions.slice(0,3)){
 const m=await read(parent.manifest);
 const nodes=m.parts.filter(p=>p.unit_id==='roof').map(p=>p.glb_node);
 const count=parent.id==='TIMBER-ROOF-TWO-BAY-D'?15:11;
 if(nodes.length!==count||nodes.some(n=>!n.startsWith('Roof')&&!n.startsWith('RidgePost')))throw Error('Wave 13 roof subset mismatch: '+parent.manifest);
 const id=parent.id.replace('TIMBER-ROOF-','TIMBER-ROOF-ONLY-');
 definitions.push({...parent,id,subset:'roof',nodes,label:parent.label.replace('小屋組と西櫓骨格','小屋組のみ')});
}
for(const id of ['TIMBER-UPPER-BAY-D','TIMBER-UPPER-CROSS-BEAM-D']){
 const d=prior.definitions.find(x=>x.id===id);
 if(!d)throw Error('Missing Wave 12 predecessor: '+id);
 definitions.push(d);
}
const catalog={schema_version,unit,frame,basis,baseline_commit,definitions};
await mkdir(dir,{recursive:true});
await writeFile(dir+'/catalog.json',JSON.stringify(catalog,null,2)+'\n');
for(const [name,i] of [['example',0],['example-two',1],['example-slope',2],['example-roof',9],['example-roof-two',10],['example-roof-slope',11]]){
 const d=definitions[i];
 await writeFile(dir+'/'+name+'.json',await saveAssembly(catalog,{
  schema_version:2,unit,frame,basis,catalog_commit:baseline_commit,connections:[],
  instances:[{id:'RoofFrame01',definition_id:d.id,revision:d.revision,pose:null,translation_m:[0,0,0],yaw_quarters:0}],
 }));
}
