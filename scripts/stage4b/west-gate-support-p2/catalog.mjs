import {readFile,writeFile} from 'node:fs/promises';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';
import {checkGlbNodes,inspectGlb,verifyGlbBytes} from '../../../assembly/stage4a/glb-scene.mjs';
const dir='assembly/stage4b-west-gate-support-p2/';
const c=JSON.parse(await readFile(dir+'catalog.json','utf8'));
for(const d of c.definitions){
 const b=Uint8Array.from(await readFile(d.glb)).buffer;
 await verifyGlbBytes(b,d.glb_sha256);
 checkGlbNodes(d,JSON.parse(await readFile(d.manifest)),inspectGlb(b));
}
const shelf=JSON.parse(await readFile(dir+'workshop-catalog.json','utf8'));
for (const [width,source,file] of [['4200',c,'example'],['4200',shelf,'example-4200'],['4600',shelf,'example-4600']]){
 const d=c.definitions.find(x=>x.id==='WG-P2-'+width+'-ASSEMBLY');
 if(!d) throw Error('Missing reference gate: '+width);
 const text=await saveAssembly(source,{schema_version:2,unit:'m',basis:'D',frame:'right-handed-Z-up',
   catalog_commit:source.baseline_commit,instances:[{id:'Gate01',definition_id:d.id,pose:null,revision:d.revision,
   translation_m:[0,0,0],yaw_quarters:0}],connections:[]});
 await writeFile(dir+file+'.json',text);
}
