import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {loadAssembly, saveAssembly, catalogSha256} from '../assembly/stage4a/contract.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';
import {checkGlbNodes, inspectGlb, verifyGlbBytes} from '../assembly/stage4a/glb-scene.mjs';
const read=f=>readFile(f,'utf8');const j=async f=>JSON.parse(await read(f));
const dir='assembly/stage4b-west-gate-support-p2/';
const c=await j(dir+'catalog.json'),shelf=await j(dir+'workshop-catalog.json');
const old=await Promise.all([j('assembly/stage4a/catalog.json'),
    ...[6,7,8,9,10,11,12,13,14,15].map(i=>j('assembly/stage4b-wave'+i+'/'+(i===15?'workshop-':'')+'catalog.json'))]);
test('new parts are additive, no old IDs or revisions replaced',async()=>{
 const prior=await createNormalWorkshopCatalog(...old),next=await createNormalWorkshopCatalog(...old,shelf);
 assert.equal(next.catalog.definitions.length,prior.catalog.definitions.length+shelf.definitions.length);
 for(const d of prior.catalog.definitions)assert.deepEqual(next.catalog.definitions.find(n=>d.id===n.id),d);
 assert.equal(shelf.definitions.find(d=>d.id==='WG-P2-4200-ASSEMBLY').nodes.length,49);
 assert.equal(shelf.definitions.find(d=>d.id==='WG-P2-4600-ASSEMBLY').nodes.length,49);
 for(const side of ['L','R'])for(const stem of ['PLINTH','SEAT','LOWER-KEEPER','KEEPER-PEG','UPPER-FRONT','UPPER-BACK','UPPER-PIVOT','UPPER-STOP','UPPER-LOCK-PIN','GUIDE-PEG-1','GUIDE-PEG-2'])
     assert.equal(shelf.definitions.find(d=>d.id==='WG-P2-'+side+'-'+stem)?.nodes.length,1,stem);
 assert(c.definitions.some(d=>d.id==='WG-P2-LOWER-POCKET'));
 assert(!shelf.definitions.some(d=>/-SERVICE$|^WG-P2-(?:LOWER|UPPER)-/.test(d.id)));
});
test('fixture, exact v2 placement/revision, previous merged v2 and initial catalog v2',async()=>{
 const prior=await createNormalWorkshopCatalog(...old), next=await createNormalWorkshopCatalog(...old,shelf);
 assert.equal((await loadAssembly(c,await read(dir+'example.json'))).instances[0].definition_id,'WG-P2-4200-ASSEMBLY');
 for(const f of ['example-4200','example-4600']){
   const text=await read(dir+f+'.json'),a=await loadAssembly(next.catalog,await next.rebind(text));
   assert.equal(a.instances[0].revision,'WG-SUPPORT-P2-R1');
   assert.equal(a.instances[0].definition_id,'WG-P2-'+(f==='example-4200'?'4200':'4600')+'-ASSEMBLY');
   a.instances[0].translation_m=[7.25,1.125,.35];a.instances[0].yaw_quarters=3;
   assert.deepEqual((await loadAssembly(next.catalog,await saveAssembly(next.catalog,a))).instances,a.instances);
 }
 const priorText=await read('assembly/stage4a/example.json');
 for(const input of [priorText,await prior.rebind(priorText),await read('assembly/stage4b-wave15/example-one.json')]){
   const rebound=await next.rebind(input), restored=await loadAssembly(next.catalog,rebound);
   assert.deepEqual(restored.instances,JSON.parse(input).instances);
   assert.deepEqual(restored.connections,JSON.parse(input).connections);
   assert.equal(JSON.parse(rebound).catalog_sha256,await catalogSha256(next.catalog));
 }
});
test('each CAD-derived GLB is flat, named, versioned, hash verified and fails on corruption',async()=>{
 for(const d of c.definitions){
   const m=await j(d.manifest),b=Uint8Array.from(await readFile(d.glb)).buffer;
   assert.equal(b.byteLength,m.files.glb.size_bytes);
   const glb=inspectGlb(b);
   assert.equal(checkGlbNodes(d,m,glb).length,d.nodes.length);
   await verifyGlbBytes(b,d.glb_sha256);
   const mesh=glb.nodes[0].name;
   glb.nodes[0].name='__invalid';
   assert.throws(()=>checkGlbNodes(d,m,glb),/node set mismatch/);
   glb.nodes[0].name=mesh;
   new Uint8Array(b)[b.byteLength-2]^=1;
   await assert.rejects(()=>verifyGlbBytes(b,d.glb_sha256),/SHA-256 mismatch/);
 }
});
