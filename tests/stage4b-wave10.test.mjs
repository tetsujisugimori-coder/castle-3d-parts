import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {dirname,join} from 'node:path';
import {test} from 'node:test';
import {loadAssembly,saveAssembly} from '../assembly/stage4a/contract.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';
import {checkGlbNodes,inspectGlb,verifyGlbBytes} from '../assembly/stage4a/glb-scene.mjs';
const txt=p=>readFile(p,'utf8'),json=async p=>JSON.parse(await txt(p));
const sha=b=>createHash('sha256').update(b).digest('hex');
const root='assembly/stage4b-wave10/';
const catalog=await json(root+'catalog.json'), design=await json(root+'design.json');
const expected=[20,20,36,20,1,20,22,20];
const byId=new Map(await Promise.all(catalog.definitions.map(async d=>[d.id,await json(d.manifest)])));
test('fixed source hashes and GLB node count; damaged GLB rejected',async()=>{
  assert.equal(design.historical_joinery,'UNKNOWN');
  assert.equal(design.site_safety,'UNKNOWN');
  assert.equal(design.placement,'NOT_AUTHORIZED');
  assert.equal(catalog.definitions.length,expected.length);
  for(const [i,d] of catalog.definitions.entries()){
    const m=byId.get(d.id);
    assert.equal(sha(await readFile(m.source.path)),m.source.sha256);
    assert.deepEqual(Object.keys(m.files),['cad','step','blender','glb']);
    for(const f of Object.values(m.files))assert.equal(sha(await readFile(join(dirname(d.manifest),f.path))),f.sha256);
    const fixed=await readFile(d.glb), bytes=Uint8Array.from(fixed).buffer;
    await verifyGlbBytes(bytes,d.glb_sha256);
    assert.equal(checkGlbNodes(d,m,inspectGlb(bytes)).length,expected[i]);
    new Uint8Array(bytes)[bytes.byteLength-1]^=1;
    await assert.rejects(verifyGlbBytes(bytes,d.glb_sha256),/SHA-256 mismatch/);
  }
});
test('selected one-bay changes only girder bounds, and existing two/step disposition is preserved',async()=>{
  const old=await json('assembly/stage4b-wave9/catalog.json');
  assert.deepEqual(catalog.definitions[0],old.definitions[0]);
  for(const i of [0,1,2]){
    const base=await json(old.definitions[i].manifest);
    const next=byId.get(catalog.definitions[i+1].id);
    assert.equal(base.parts.length,next.parts.length);
    for(const p of base.parts){
      const expected=[...p.bounds_m];
      if(p.glb_node.startsWith('Girder_'))expected[5]=3.12;
      assert.deepEqual(next.parts.find(q=>q.glb_node===p.glb_node).bounds_m,expected);
    }
  }
  const m=byId.get('TIMBER-JOIST-SADDLE-GIRDER-D');
  assert.deepEqual(m.parts[0].bounds_m,[0,0,0,2.1,.22,.3]);
});
test('normal workshop loads exact old combined catalog and both Wave10 v2 examples',async()=>{
  const original=await json('assembly/stage4a/catalog.json');
  const old=await Promise.all([6,7,8,9].map(i=>json('assembly/stage4b-wave'+i+'/catalog.json')));
  const prior=await createNormalWorkshopCatalog(original,...old);
  const live=await createNormalWorkshopCatalog(original,...old,catalog);
  const ex=await txt(root+'example.json');
  const merged=await prior.rebind(await txt('assembly/stage4b-wave9/example.json'));
  for(const fixed of [ex,await txt(root+'example-two.json'),merged,...await Promise.all(
    ['stage4a','stage4b-wave6','stage4b-wave9'].map(k=>txt('assembly/'+k+'/example.json')))]){
    const converted=await live.rebind(fixed);
    const restored=await loadAssembly(live.catalog,converted);
    assert.deepEqual(restored.instances,JSON.parse(fixed).instances);
    assert.deepEqual(JSON.parse(await saveAssembly(live.catalog,restored)),JSON.parse(converted));
  }
  const broken=JSON.parse(ex);broken.instances[0].definition_id='TIMBER-FAKE';
  await assert.rejects(live.rebind(JSON.stringify(broken)),/unknown definition/);
});
