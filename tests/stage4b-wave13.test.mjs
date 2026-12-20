import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {dirname,join} from 'node:path';
import {test} from 'node:test';
import {loadAssembly,saveAssembly} from '../assembly/stage4a/contract.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';
import {checkGlbNodes,inspectGlb,verifyGlbBytes} from '../assembly/stage4a/glb-scene.mjs';

const text=p=>readFile(p,'utf8');
const json=async p=>JSON.parse(await text(p));
const sha=b=>createHash('sha256').update(b).digest('hex');
const dir='assembly/stage4b-wave13/';
const catalog=await json(dir+'catalog.json');
const old=await Promise.all([6,7,8,9,10,11,12].map(i=>json('assembly/stage4b-wave'+i+'/catalog.json')));
const expected=new Map([
  ['TIMBER-ROOF-BAY-D',39],['TIMBER-ROOF-TWO-BAY-D',62],['TIMBER-ROOF-SLOPE120-D',39],
  ['TIMBER-ROOF-POST-D',1],['TIMBER-ROOF-RIDGE-POST-D',1],['TIMBER-ROOF-PURLIN-D',1],
  ['TIMBER-ROOF-PURLIN-TWO-D',1],['TIMBER-ROOF-RIDGE-D',1],['TIMBER-ROOF-RIDGE-TWO-D',1],
  ['TIMBER-ROOF-ONLY-BAY-D',11],['TIMBER-ROOF-ONLY-TWO-BAY-D',15],['TIMBER-ROOF-ONLY-SLOPE120-D',11],
  ['TIMBER-UPPER-BAY-D',28],['TIMBER-UPPER-CROSS-BEAM-D',1],
]);
test('Wave 13 reference and fixed asset formats, GLB identity and corruption refusal',async()=>{
  for(const d of catalog.definitions.slice(-2))assert.deepEqual(d,old.at(-1).definitions.find(x=>x.id===d.id));
  assert.deepEqual(catalog.definitions.map(d=>d.id),[...expected.keys()]);
  for(const d of catalog.definitions){
    const m=await json(d.manifest);
    assert.deepEqual(Object.keys(m.files).sort(),['blender','cad','glb','step']);
    for(const {path,sha256} of Object.values(m.files))
      assert.equal(sha(await readFile(join(dirname(d.manifest),path))),sha256);
    const bytes=Uint8Array.from(await readFile(d.glb)).buffer;
    await verifyGlbBytes(bytes,d.glb_sha256);
    assert.equal(checkGlbNodes(d,m,inspectGlb(bytes)).length,expected.get(d.id));
    assert.deepEqual(d.ports,{}); // geometric roof supports are not approved workshop ports
    new Uint8Array(bytes)[bytes.byteLength-1]^=1;
    await assert.rejects(verifyGlbBytes(bytes,d.glb_sha256),/SHA-256 mismatch/);
  }
});
test('all Wave 13 samples and prior combined catalog import without shape or ID changes',async()=>{
  const original=await json('assembly/stage4a/catalog.json');
  const prior=await createNormalWorkshopCatalog(original,...old);
  const live=await createNormalWorkshopCatalog(original,...old,catalog);
  const predecessors=await Promise.all(
    ['stage4a','stage4b-wave6','stage4b-wave9','stage4b-wave10','stage4b-wave11','stage4b-wave12'].map(k=>text('assembly/'+k+'/example.json')));
  const combined=await prior.rebind(predecessors.at(-1));
  const examples=await Promise.all(['example','example-two','example-slope','example-roof','example-roof-two','example-roof-slope'].map(k=>text(dir+k+'.json')));
  for(const fixed of [...examples,...predecessors,combined]){
    const converted=await live.rebind(fixed);
    const restored=await loadAssembly(live.catalog,converted);
    assert.deepEqual(restored.instances,JSON.parse(fixed).instances);
    assert.deepEqual(JSON.parse(await saveAssembly(live.catalog,restored)),JSON.parse(converted));
  }
  const broken=JSON.parse(examples[0]);broken.instances[0].definition_id='TIMBER-FAKE';
  await assert.rejects(live.rebind(JSON.stringify(broken)),/unknown definition/);
});

test('reference points cannot be promoted implicitly to connections and stored layout is explicit',async()=>{
 const saved=JSON.parse(await text(dir+'example.json'));
 assert.equal(saved.instances.length,1);
 saved.instances.push({...saved.instances[0],id:'RoofFrame02',translation_m:[3,0,0]});
 saved.connections.push({a:{instance_id:'RoofFrame01',port:'RoofSeat'},b:{instance_id:'RoofFrame02',port:'RoofSeat'}});
 await assert.rejects(loadAssembly(catalog,JSON.stringify(saved)));
});
