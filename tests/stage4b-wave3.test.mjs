import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {loadAssembly,saveAssembly} from '../assembly/stage4a/contract.mjs';
import {modelPose,poseDocument,poses,inspect} from '../assembly/stage4b-wave3/poses.mjs';
import {modelPose as D1} from '../assembly/stage4b-wave2/poses.mjs';

const j=p=>JSON.parse(readFileSync('assembly/'+p,'utf8'));
const c=j('stage4b-wave3/catalog.json'),d=j('stage4b-wave3/design.json'),
 pc=j('stage4b-wave2/catalog.json'),d1=j('stage4b-wave2/design.json'),left=j('stage4b/example.json'),prev={d1,left};
test('committed asset manifest, catalog and closed example reproducible',()=>{
 execFileSync(process.execPath,['scripts/stage4b/wave3/catalog.mjs','--check'],{stdio:'pipe'});
});
test('immutable D1 assets reused and only explicit post port overlay',()=>{
 for(const p of pc.definitions) {
  const got=structuredClone(c.definitions.find(i=>i.id===p.id));
  if(p.id==='YAM-WEST-POST') for(const key of ['d2-top','d2-bottom']) {
   assert(got.ports[key]);delete got.ports[key];
  }
  assert.deepEqual(got,p);
 }
 assert.equal(d.post_centres_mm[1][0]-d.post_centres_mm[0][0],4600);
 assert.equal(c.definitions.length,pc.definitions.length+3);
});
for(const key of Object.keys(poses))test('D2 preserved D1 model and six aligned interfaces: '+key,async()=>{
 const original=D1(pc,d1,left,key), next=modelPose(c,d,prev,key);
 assert.deepEqual(next.instances.slice(0,26),original.instances);
 assert.deepEqual(next.connections.slice(0,8),original.connections);
 assert.equal(next.instances.length,31);assert.equal(next.connections.length,14);
 assert.equal(next.instances.filter(i=>i.definition_id==='YAM-WEST-FOOT').length,2);
 assert.equal(next.instances.filter(i=>i.definition_id==='YAM-WEST-BASE').length,2);
 assert.equal(next.instances.filter(i=>i.definition_id==='YAM-WEST-LINTEL').length,1);
 const txt=await poseDocument(c,d,prev,key), loaded=await loadAssembly(c,txt);
 assert.deepEqual(JSON.parse(await saveAssembly(c,loaded)),JSON.parse(txt));
});
test('reject 1 mm foot misalignment',async()=>{
 const x=modelPose(c,d,prev,'closed');
 x.instances.find(i=>i.id==='L-foot').translation_m[0]+=.001;
 await assert.rejects(saveAssembly(c,x),/misaligned/);
});
test('three component-only observations and unknown preset rejected',async()=>{
 for(const [name,id] of Object.entries(inspect)){
  const a=JSON.parse(await poseDocument(c,d,prev,name));
  assert.equal(a.instances.length,1);assert.equal(a.instances[0].definition_id,id);assert.equal(a.connections.length,0);
 }
 await assert.rejects(poseDocument(c,d,prev,'missing'));
});
