import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {deriveModels, glbSource, sha} from '../scripts/stage4b/wave5/derive.mjs';
import {poseDocument, transitionDocument, installLock,removeLock, importWave4,assertWorkshopDocument,mounted,gatePreset} from '../assembly/stage4b-wave5/poses.mjs';
import {loadAssembly,saveAssembly,worldPort} from '../assembly/stage4a/contract.mjs';
import {checkGlbNodes,inspectGlb} from '../assembly/stage4a/glb-scene.mjs';
const json=async p=>JSON.parse(await readFile(p,'utf8'));
const prior=await json('assembly/stage4b-wave4/catalog.json');
const priorLayout=await json('assembly/stage4b-wave4/layout.json');
const layout=await json('assembly/stage4b-wave5/layout.json');
const original=await readFile(glbSource);
const spec=await json('cad/stage3c/spec.json');
const {catalog,models}=deriveModels(original,spec,prior,layout.catalog_commit);
const get=k=>models.find(m=>m.key===k);
const model=(k)=>{const b=get(k).bytes;return inspectGlb(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength))};
const gate=a=>a.instances.find(i=>i.id==='G01');
const show=async k=>loadAssembly(catalog,await poseDocument(catalog,layout,k));
const step=async(a,k)=>loadAssembly(catalog,await transitionDocument(catalog,a,k));
const node=(s,id)=>model(s).nodes.find(n=>n.name===id);
const bins=b=>b.subarray(b.readUInt32LE(12)+20);
const approx=(a,b,t=1e-9)=>assert(Math.abs(a-b)<=t,`${a} differs from ${b}`);

for(const k of Object.keys(mounted))test('finite '+k,async()=>{
 const a=await show(k);assert.equal(gatePreset(gate(a).definition_id),k);
 assert.deepEqual(a.instances.filter(i=>i.id!=='G01'),priorLayout.instances.filter(i=>i.id!=='G01'));
 assert.deepEqual(a.connections,priorLayout.connections);
 assert.deepEqual(worldPort(catalog,gate(a),'left'),worldPort(prior,gate(priorLayout),'left'));
 assert.deepEqual(worldPort(catalog,gate(a),'right'),worldPort(prior,gate(priorLayout),'right'));
 assert.equal(model(k).nodes.length,23);
});
test('sole derived change is rigid pose and scene metadata',()=>{
 for(const {bytes,definition,manifest,key} of models){
  const j=model(key);assert.deepEqual(bins(bytes),bins(original));
  assert.equal(sha(bytes),definition.glb_sha256);
  checkGlbNodes(definition,manifest,j);
  assert.equal(j.animations,undefined);
 }
});
test('absolute slide values and correct signed rotation',()=>{
 const b=k=>node(k,'GATE_Bolt').translation[0];
 approx(b('partial')-b('unlocked'),.07);approx(b('locked')-b('unlocked'),.14);
 assert.deepEqual(node('open','GATE_Door').rotation,[0,Math.SQRT1_2,0,Math.SQRT1_2]);
 assert.equal(node('locked','GATE_BoltReceiver').rotation,undefined);
 assert.deepEqual(node('locked','GATE_BoltReceiver').translation,[0,0,0]);
 assert.deepEqual(node('locked','GATE_BoltGuide_Left').translation,node('unlocked','GATE_BoltGuide_Left').translation);
});
test('exhibit isolation and exploded are not installable poses',async()=>{
 for(const [k,n] of [['bolt',1],['guides',2],['receiver',1],['stop',1],['exploded',23]]){
  const a=await show(k);assert.equal(a.instances.length,1);assert.equal(a.connections.length,0);
  assert.equal(model(k).nodes.length,n);assert.deepEqual(get(k).definition.ports,{});
  await assert.rejects(step(a,'unlocked'),/取付済み/);
  await assert.rejects(assertWorkshopDocument(catalog,await saveAssembly(catalog,a)),/分解/);
  await assert.rejects(transitionDocument(catalog,await show('unlocked'),k),/工房で使えない/);
 }
});
test('legal order and reject partial or fixed opening',async()=>{
 const a=await show('unlocked');const p=await step(a,'partial');const f=await step(p,'locked');
 await assert.rejects(step(p,'open'),/完全に解除/);await assert.rejects(step(f,'open'),/完全に解除/);
 const o=await step(await step(f,'unlocked'),'open');
 await assert.rejects(step(o,'partial'),/閉鎖/);await assert.rejects(step(o,'locked'),/閉鎖/);
 const u=await step(o,'unlocked');assert.equal(gatePreset(gate(u).definition_id),'unlocked');
});
test('scope replacement preserves all other v2 values, supports previous closed save',async()=>{
 const old=await saveAssembly(prior,priorLayout);
 const reb=await loadAssembly(catalog,await importWave4(catalog,prior,old));
 assert.equal(gate(reb).definition_id,'GATE-SIMPLE-01');
 const a=await loadAssembly(catalog,await installLock(catalog,reb));
 assert.deepEqual(a,await show('unlocked'));
 assert.deepEqual(await loadAssembly(catalog,await removeLock(catalog,a)),reb);
 await assert.rejects(removeLock(catalog,await show('locked')),/解除/);
 await assert.rejects(installLock(catalog,a),/簡易木戸/);
});
test('old digest, pose and misaligned port tampering fail closed',async()=>{
 const old=await saveAssembly(prior,priorLayout);
 await assert.rejects(importWave4(catalog,prior,old.replace('"catalog_sha256": "','"catalog_sha256": "0')),/SHA-256|catalog_sha256/);
 const b=structuredClone(priorLayout);Object.assign(gate(b),{definition_id:'GATE-SIMPLE-01-B1',pose:'B1'});
 await assert.rejects(importWave4(catalog,prior,await saveAssembly(prior,b)),/閉鎖/);
 const a=await show('locked');gate(a).translation_m[0]+=.001;
 await assert.rejects(saveAssembly(catalog,a),/misaligned/);
 const f=await show('unlocked');gate(f).pose='B1';
 await assert.rejects(saveAssembly(catalog,f),/definition/);
});
test('frozen original bytes and fingerprint cannot silently drift',()=>{
 const b=Buffer.from(original);b[b.length-50]^=1;
 assert.throws(()=>deriveModels(b,spec,prior,layout.catalog_commit),/SHA-256|catalog_sha256/);
 const s=structuredClone(spec);s.bolt.lock_m=.13;
 assert.throws(()=>deriveModels(original,s,prior,layout.catalog_commit),/articulation drift/);
});
