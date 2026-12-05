import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';

const dir='assembly/stage4b-wave14',cad='cad/stage4b/timber-rafter-eave';
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const prior=await read('assembly/stage4b-wave13/catalog.json');
const {schema_version,unit,frame,basis}=prior;
const baseline_commit='878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04';
const definitions=[];
for(const [stem,id,label,n] of [
 ['rafter-one','TIMBER-RAFTER-BAY-D','第14便｜西櫓・垂木と軒・一間（標準450 mm）',55],
 ['rafter-two','TIMBER-RAFTER-TWO-BAY-D','第14便｜西櫓・垂木と軒・二間共有列',90],
 ['rafter-slope','TIMBER-RAFTER-SLOPE120-D','第14便｜西櫓・垂木と軒・支持面高低差120 mm',55],
 ['rafter','TIMBER-RAFTER-D','第14便｜標準垂木',1],
 ['eave-seat','TIMBER-EAVE-SEAT-D','第14便｜桁上の垂木受け・一間',1],
 ['eave-seat-two','TIMBER-EAVE-SEAT-TWO-D','第14便｜桁上の垂木受け・二間',1],
 ['eave-short','TIMBER-RAFTER-SHORT-EAVE-D','比較のみ｜一間・短い軒300 mm',55],
 ['eave-long','TIMBER-RAFTER-LONG-EAVE-D','比較のみ｜一間・長い軒650 mm',55],
]){
 const manifest=cad+'/'+stem+'.manifest.json',m=await read(manifest);
 const glb=cad+'/'+stem+'.glb';
 const sha=createHash('sha256').update(await readFile(glb)).digest('hex');
 const nodes=m.parts.map(p=>p.glb_node);
 if(m.assembly_id!==id||m.basis!==basis||m.cad_eligibility!=='reference_only'||m.files.glb.path!==stem+'.glb'||m.files.glb.sha256!==sha||nodes.length!==n||new Set(nodes).size!==n||nodes.some(x=>typeof x!=='string'))throw Error('Wave 14 manifest mismatch: '+manifest);
 definitions.push({id,upstream_id:id,revision:m.revision,basis,pose:null,subset:null,
   eligibility:'reference_only',label,nodes,ports:{},manifest,glb,glb_sha256:sha});
}
for(const parent of definitions.slice(0,3)){
 const m=await read(parent.manifest);
 const nodes=m.parts.filter(p=>p.unit_id==='rafter').map(p=>p.glb_node);
 const count=parent.id==='TIMBER-RAFTER-TWO-BAY-D'?28:16;
 if(nodes.length!==count)throw Error('Wave 14 rafter subset mismatch: '+parent.manifest);
 const id=parent.id.replace('TIMBER-RAFTER-','TIMBER-RAFTER-ONLY-');
 definitions.push({...parent,id,subset:'rafter',nodes,label:parent.label.replace('西櫓・垂木と軒','垂木と軒受けのみ')});
}
definitions.push(prior.definitions.find(d=>d.id==='TIMBER-ROOF-BAY-D'));
const catalog={schema_version,unit,frame,basis,baseline_commit,definitions};
await mkdir(dir,{recursive:true});
await writeFile(dir+'/catalog.json',JSON.stringify(catalog,null,2)+'\n');
for(const [name,i] of [['example',0],['example-two',1],['example-slope',2],['example-rafter',8],['example-rafter-two',9],['example-rafter-slope',10]]){
 const d=definitions[i];
 await writeFile(dir+'/'+name+'.json',await saveAssembly(catalog,{
  schema_version:2,unit,frame,basis,catalog_commit:baseline_commit,connections:[],
  instances:[{id:'RafterFrame01',definition_id:d.id,revision:d.revision,pose:null,translation_m:[0,0,0],yaw_quarters:0}],
 }));
}
