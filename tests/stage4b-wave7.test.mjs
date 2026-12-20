import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {checkGlbNodes,inspectGlb,verifyGlbBytes} from '../assembly/stage4a/glb-scene.mjs';
import {loadAssembly,saveAssembly,worldPort} from '../assembly/stage4a/contract.mjs';
import {modelPose,poseDocument,poses,ids} from '../assembly/stage4b-wave7/poses.mjs';
import {modelPose as d1} from '../assembly/stage4b-wave2/poses.mjs';
const read=p=>readFile(p,'utf8');
const json=async p=>JSON.parse(await read(p));
const root='assembly/stage4b-wave7/';
const c=await json(root+'catalog.json');
const parts = {board:[0,0,0,0.07,0.13,2.85],rail:[0,0,0,1.65,0.17,0.15],lintel:[-2.55,-0.195,0,2.55,0.195,0.39]};
const pos=(p,k)=>p.instances.find(i=>i.id===k);
const h=b=>createHash('sha256').update(b).digest('hex');

test('D1 comparison is byte-equivalent in instances and connections; D1/D2 original definitions unchanged',async()=>{
 const original=await json('assembly/stage4b-wave3/catalog.json');
 assert.deepEqual(c.definitions.filter(x=>x.revision!=='D4200'),original.definitions.filter(x=>x.id!=='YAM-WEST-LINTEL'));
 const design=await json('assembly/stage4b-wave2/design.json'), left=await json('assembly/stage4b/example.json');
 for(const key of ['closed','left','right','both'])assert.deepEqual(modelPose(c,'d1-'+key),d1(c,design,left,key));
});

test('4,200 mm draft retains bearing and support geometry, 31 placements/14 connections and physical axis',async()=>{
 const p=await loadAssembly(c,await read(root+'example.json'));
 assert.deepEqual(p,JSON.parse(await poseDocument(c,'closed')));
 assert.equal(p.instances.length,31);
 assert.equal(p.connections.length,14);
 assert.equal(p.instances.filter(i=>i.revision==='D4200').length,7);
 const expectPositions={
  'L-post':[-2.1,0.2,0], 'R-post':[2.1,0.2,0],
  'L-bearing-0':[-1.8,0.2,0.4],'R-bearing-0':[1.8,0.2,0.4],
  'L-bearing-1':[-1.8,0.2,2.1],'R-bearing-1':[1.8,0.2,2.1],
  'L-B06':[-0.155,0,0.02],'R-B06':[0.085,0,0.02],
  'L-R01':[-1.67,0.13,0.42],'R-R01':[0.02,0.13,0.42],
  'L-base':[-2.1,0.2,-0.15],'R-base':[2.1,0.2,-0.15],lintel:[0,0.2,3],
 };
 for(const [k,v] of Object.entries(expectPositions))assert.deepEqual(pos(p,k).translation_m,v,k);
 for(const s of ['L','R']){
  const p0=worldPort(c,pos(p,s+'-bearing-0'),'axis');
  const p1=worldPort(c,pos(p,s+'-bearing-1'),'axis');
  assert.deepEqual(p0.outward,[0,0,1]);assert.deepEqual(p0.point_m.slice(0,2),p1.point_m.slice(0,2));
 }
 for(const name of Object.keys(poses)){
  const text=await poseDocument(c,name);
  assert.deepEqual(JSON.parse(await saveAssembly(c,await loadAssembly(c,text))),JSON.parse(text),name);
 }
 const opened=modelPose(c,'both');
 assert.deepEqual(pos(opened,'L-B06').translation_m,[-1.6,1.845,0.02]);
 assert.deepEqual(pos(opened,'R-B06').translation_m,[1.6,1.915,0.02]);
});

test('presets reject wrong units, ID, ray alignment, displaced ports and corrupt save',async()=>{
 const valid=await poseDocument(c,'closed');
 for(const [mutate,msg] of [
  [p=>p.unit='mm',/invalid assembly header/],
  [p=>pos(p,'L-B06').definition_id='YAM-WEST-UNKNOWN',/unknown definition/],
  [p=>pos(p,'L-post').translation_m[0]+=.001,/misaligned ports/],
  [p=>pos(p,'L-bearing-0').yaw_quarters=1,/misaligned ports/],
  [p=>pos(p,'L-pin-0').translation_m[1]+=.001,/misaligned ports/],
 ]){
  const p=JSON.parse(valid);mutate(p);
  await assert.rejects(loadAssembly(c,JSON.stringify(p)),msg);
 }
 await assert.rejects(loadAssembly(c,valid.slice(0,valid.lastIndexOf('}'))),/./);
 assert.throws(()=>modelPose(c,'both-30'),/unknown fixed/);
});

test('new assets match catalog bytes, bounds and identities; tampered GLB is rejected',async()=>{
 for(const [key,id] of Object.entries(ids)){
  const d=c.definitions.find(x=>x.id===id), m=await json(d.manifest);
  assert.equal(m.revision,'D4200');
  assert.deepEqual(m.parts[0].bounds_m,parts[key]);
  for(const x of Object.values(m.files))assert.equal(h(await readFile(x.repository_path)),x.sha256);
  const buf=Uint8Array.from(await readFile(d.glb));
  await verifyGlbBytes(buf.buffer,d.glb_sha256);
  assert.deepEqual(checkGlbNodes(d,m,inspectGlb(buf.buffer)),m.parts);
  buf[buf.length-1]^=1;
  await assert.rejects(verifyGlbBytes(buf.buffer,d.glb_sha256),/SHA-256 mismatch/);
 }
});
