import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {loadAssembly,saveAssembly} from '../assembly/stage4a/contract.mjs';
import {checkAssetManifest,checkGlbNodes,verifyGlbBytes,inspectGlb} from '../assembly/stage4a/glb-scene.mjs';
import {poseDocument,presets} from '../assembly/stage4b-wave4/poses.mjs';
const p='assembly/stage4b-wave4/';
const j=async path=>JSON.parse(await readFile(path,'utf8'));
const [c,layout,old]=await Promise.all([j(p+'catalog.json'),j(p+'layout.json'),j('assembly/stage4a/catalog.json')]);
const bytes=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
const doc=async (k,cat=c)=>JSON.parse(await poseDocument(cat,layout,k));

test('wave4 closed uses the existing Stage 4-A topology and reuses B0 part masters',async()=>{
 const expected=await j('assembly/stage4a/example.json');
 const saved=await poseDocument(c,layout,'closed');
 assert.equal(saved,await readFile(p+'example.json','utf8'));
 const a=await loadAssembly(c,saved);
 assert.deepEqual(a.instances,expected.instances);assert.deepEqual(a.connections,expected.connections);
 for(const n of [0,1]){
  const {label,...d}=c.definitions[n];
  assert.deepEqual(d,old.definitions[n]);
 }
 assert.equal(new Set(c.definitions.map(d=>d.id)).size,4);
 assert.equal(c.definitions[0].nodes.length,7);
 assert(c.definitions[0].nodes.every(n=>n.startsWith('U01_')));
});

test('every preset preserves v2 shape, fixed gate angles or deliberate inspection-only subset, and can roundtrip',async()=>{
 for(const [key,expected,angle] of [
  ['closed',3,'B0'],['half',3,'B1'],['open',3,'B2'],['extension',4,'B0'],['gate',1,'B0'],['fence',1,null]
 ]){
  const s=await poseDocument(c,layout,key),d=await loadAssembly(c,s);
  assert.equal(d.schema_version,2);
  assert.equal(d.instances.length,expected);
  assert.equal(d.instances.filter(i=>i.definition_id.startsWith('GATE-SIMPLE-01'))[0]?.pose??null,angle);
  assert.deepEqual(JSON.parse(await saveAssembly(c,d)),JSON.parse(s));
 }
 assert.equal(presets.length,6);
 await assert.rejects(poseDocument(c,layout,'__proto__'),/不明/);
});

test('straight rightward extension aligns a separately saved immutable U01 at +8.475 m',async()=>{
 const a=await doc('extension'),f=a.instances.find(i=>i.id==='F03');
 assert.deepEqual(f.translation_m,[8.475,0,0]);assert.equal(f.definition_id,'PAL-U01');
 assert.deepEqual(a.connections.at(-1),{a:{instance_id:'F02',port:'right'},b:{instance_id:'F03',port:'left'}});
 for(const shift of [-.001,.001]){
  const changed=structuredClone(a);
  changed.instances.find(i=>i.id==='F03').translation_m[0]+=shift;
  await assert.rejects(saveAssembly(c,changed),/misaligned/);
 }
 const warped=structuredClone(a);
 warped.instances.find(i=>i.id==='F03').yaw_quarters=2;
 await assert.rejects(saveAssembly(c,warped),/misaligned/);
});

test('fixed sources, identities, selected nodes, pose-specific byte hashes and drawings',async()=>{
 const sums=(await readFile('docs/stage4b/wave4-SHA256SUMS','utf8')).trimEnd().split('\n');
 assert.equal(sums.length,33);assert.equal(new Set(sums.map(l=>l.split('  ')[1])).size,33);
 for(const line of sums){
  const [expected,path]=line.split('  ');
  assert.equal(createHash('sha256').update(await readFile(path)).digest('hex'),expected,path);
 }
 for(const d of c.definitions){
  const m=await j(d.manifest),b=bytes(await readFile(d.glb));
  await verifyGlbBytes(b,d.glb_sha256);
  assert.equal(checkGlbNodes(d,m,inspectGlb(b)).length,7);
  const shape=structuredClone(m);
  const expected=m.files.svg.sha256;
  assert.equal(createHash('sha256').update(await readFile(d.manifest.replace('link-manifest.json','drawing.svg'))).digest('hex'),expected);
  if(d.pose){
   shape.pose_angle_degrees=(d.pose_angle_degrees??0)+1;
   assert.throws(()=>checkAssetManifest(d,shape),/unexpected gate pose/);
  }
  new Uint8Array(b)[b.byteLength-1]^=1;
  await assert.rejects(verifyGlbBytes(b,d.glb_sha256),/SHA-256 mismatch/);
 }
});

test('open gate cannot be silently imported as B0 or bypass old default zero angle',async()=>{
 const m=await j(c.definitions[2].manifest),{pose_angle_degrees,...d}=c.definitions[2];
 assert.throws(()=>checkAssetManifest(d,m),/unexpected gate pose/);
 const a=await doc('open');
 a.instances.find(i=>i.id==='G01').pose='B0';
 await assert.rejects(saveAssembly(c,a),/unknown definition\/revision\/pose/);
});
