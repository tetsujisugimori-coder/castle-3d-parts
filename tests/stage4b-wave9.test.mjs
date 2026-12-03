import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {dirname} from 'node:path';
import {test} from 'node:test';
import {loadAssembly,saveAssembly} from '../assembly/stage4a/contract.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';
import {checkGlbNodes,inspectGlb,verifyGlbBytes} from '../assembly/stage4a/glb-scene.mjs';
const txt=p=>readFile(p,'utf8'), json=async p=>JSON.parse(await txt(p));
const sha=b=>createHash('sha256').update(b).digest('hex');
const root='assembly/stage4b-wave9/';
const catalog=await json(root+'catalog.json');
const design=await json(root+'design.json');
const w6=await json('assembly/stage4b-wave6/design.json');
const expected=new Map([[design.id,20],['TIMBER-UNDERFLOOR-TWO-BAY-D',36],
  ['TIMBER-UNDERFLOOR-STEP-D',20],['TIMBER-UNDERFLOOR-GIRDER-D',1],['TIMBER-UNDERFLOOR-POST-D',1]]);
const parts=new Map();
for(const d of catalog.definitions) parts.set(d.id,await json(d.manifest));
test('Wave 9 source and five CAD/STEP/Blender/GLB assets are fixed with proper GLB node identities',async()=>{
  assert.equal(sha(await readFile(design.source_cad)), design.source_sha256);
  assert.equal(design.historical_floor_system,'UNKNOWN');assert.equal(design.placement,'NOT_AUTHORIZED');
  assert.equal(design.site_safety,'UNKNOWN');assert.equal(catalog.definitions.length,expected.size);
  for(const d of catalog.definitions){
    const m=parts.get(d.id);
    assert.deepEqual(Object.keys(m.files),['cad','step','blender','glb']);
    for(const f of Object.values(m.files))assert.equal(sha(await readFile(dirname(d.manifest)+'/'+f.path)),f.sha256);
    const fixed=await readFile(d.glb);
    const bytes=fixed.buffer.slice(fixed.byteOffset,fixed.byteOffset+fixed.byteLength);
    await verifyGlbBytes(bytes,d.glb_sha256);
    assert.equal(checkGlbNodes(d,m,inspectGlb(bytes)).length,expected.get(d.id));
    new Uint8Array(bytes)[bytes.byteLength-1]^=1;
    await assert.rejects(verifyGlbBytes(bytes,d.glb_sha256),/SHA-256 mismatch/);
  }
});
test('17 reused bounds, fixed member lengths, independent two-bay seam and offset controls',()=>{
  const base=parts.get(design.id).parts;
  for(const member of w6.instances){
    const type=w6.types[member.type];
    const lower=member.at.map((x,k)=>x+(type.anchor?.[k]??0));
    const found=base.find(p=>p.glb_node===member.id);
    assert.deepEqual(found.bounds_m,[...lower,...lower.map((x,k)=>x+type.size[k])].map(x=>x/1000));
  }
  const pair=parts.get('TIMBER-UNDERFLOOR-TWO-BAY-D').parts;
  const shifted=base.map(p=>p.bounds_m.map((x,k)=>Math.round(x*1000)+([1,4].includes(k)?2100:0)));
  const original=base.map(p=>p.bounds_m.map(x=>Math.round(x*1000)));
  assert.equal(original.filter(p=>shifted.some(q=>p.join()===q.join())).length,4);
  assert.deepEqual(new Set(pair.map(p=>p.bounds_m.map(x=>Math.round(x*1000)).join())),
    new Set([...original,...shifted].map(p=>p.join())));
  const deck=pair.filter(p=>p.glb_node.startsWith('Floor')).sort((a,b)=>a.bounds_m[1]-b.bounds_m[1]);
  assert.equal(deck.length,15);
  assert.equal(deck[0].bounds_m[1],-1.2);assert.equal(deck.at(-1).bounds_m[4],3.3);
  assert.ok(deck.every((p,i)=>p.bounds_m[5]===3.3&&(!i||deck[i-1].bounds_m[4]===p.bounds_m[1])));
  const step=parts.get('TIMBER-UNDERFLOOR-STEP-D').parts;
  assert.equal(step.filter(p=>p.bounds_m[2]===-.12).length,2);
  for(const p of step)assert.equal(p.bounds_m[5],base.find(x=>x.glb_node===p.glb_node).bounds_m[5]);
});
test('normal workshop accepts exact legacy, Wave 6, and Wave 8 catalog saves as well as Wave 9',async()=>{
  const original=await json('assembly/stage4a/catalog.json');
  const catalogs=await Promise.all([6,7,8].map(i=>json('assembly/stage4b-wave'+i+'/catalog.json')));
  const prior=await createNormalWorkshopCatalog(original,...catalogs);
  const live=await createNormalWorkshopCatalog(original,...catalogs,catalog);
  const fixed=await txt(root+'example.json');
  const old=await prior.rebind(await txt('assembly/stage4b-wave6/example.json'));
  for(const ex of [fixed,old,await txt('assembly/stage4a/example.json')]){
    const converted=await live.rebind(ex);
    const restored=await loadAssembly(live.catalog,converted);
    assert.deepEqual(restored.instances,JSON.parse(ex).instances);
    assert.deepEqual(JSON.parse(await saveAssembly(live.catalog,restored)),JSON.parse(converted));
  }
  const corrupted=JSON.parse(fixed);corrupted.instances[0].definition_id='TIMBER-FAKE';
  await assert.rejects(live.rebind(JSON.stringify(corrupted)),/unknown definition/);
});
