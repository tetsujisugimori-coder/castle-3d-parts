import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {loadAssembly,saveAssembly} from '../assembly/stage4a/contract.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';
import {checkGlbNodes,inspectGlb,verifyGlbBytes,checkReferenceMaterials} from '../assembly/stage4a/glb-scene.mjs';

const text=p=>readFile(p,'utf8'),json=async p=>JSON.parse(await text(p));
const bytes=async p=>Uint8Array.from(await readFile(p)).buffer;
const sha=b=>createHash('sha256').update(b).digest('hex');
const dir='assembly/stage4b-wave17/';
const gallery=await json(dir+'catalog.json'),catalog=await json(dir+'workshop-catalog.json');
const layers=await json(dir+'layers.json'),counts=await json(dir+'subset-counts.json');
const interfacePath='cad/stage4b/timber-ladder/ladder-interface.json';
const base=await json('assembly/stage4a/catalog.json');
const old=await Promise.all([6,7,8,9,10,11,12,13,14,15,16].map(i=>json('assembly/stage4b-wave'+i+'/'+(i>=15?'workshop-':'')+'catalog.json')));
const comparison=d=>d.glb.includes('/study-');

test('Wave 17 fixed distribution bytes, declared archive references and exact named scene nodes',async()=>{
 assert.deepEqual(catalog.definitions,gallery.definitions.filter(d=>!comparison(d)));
 assert.ok(gallery.definitions.some(comparison));
 for(const [i,d] of gallery.definitions.entries()){
  const raw=await bytes(d.glb),m=await json(d.manifest);
  const stem=d.glb.split('/').at(-1).replace(/\.glb$/,'');
  for(const [key,ext] of Object.entries({cad:'FCStd',step:'step',blender:'blend',glb:'glb'})){
    assert.equal(m.files[key].path,stem+'.'+ext);
    assert.match(m.files[key].sha256,/^[a-f0-9]{64}$/);
    const where=m.files[key].distribution;
    assert.ok(["git_and_owner_cad_archive","owner_cad_archive"].includes(where),stem+" artifact scope");
    if(where==="git_and_owner_cad_archive")assert.equal(sha(await readFile(d.manifest.slice(0,d.manifest.lastIndexOf("/")+1)+m.files[key].path)),m.files[key].sha256);
  }
  assert.equal(m.files.glb.sha256,sha(Buffer.from(raw)));
  assert.equal(await verifyGlbBytes(raw,d.glb_sha256),d.glb_sha256);
  const j=inspectGlb(raw);
  assert.equal(checkGlbNodes(d,m,j).length,d.nodes.length);
  if(d.reference_material_nodes)checkReferenceMaterials(d,j);
  assert.equal(Object.keys(layers[d.id].nodes).length,d.nodes.length);
  if(i<3) assert.ok(Object.values(layers[d.id].nodes).includes('ladder'),d.id);
  const missing=structuredClone(j);missing.nodes.pop();
  assert.throws(()=>checkGlbNodes(d,m,missing),/expected fixed flat GLB scene|node set mismatch/);
  new Uint8Array(raw)[raw.byteLength-1]^=1;
  await assert.rejects(verifyGlbBytes(raw,d.glb_sha256),/SHA-256 mismatch/);
 }
});
test('Wave 17 path geometry derives from fixed CAD interface, not view sketches',async()=>{
 const expected=(await json(interfacePath)).variants, actual=await json(dir+'path.json');
 const reports=(await json('cad/stage4b/timber-ladder/cad-report.json')).variants;
 for(const v of ['one','two','slope']){
  assert.deepEqual(actual[v].opening_bbox_mm,expected[v].opening_bbox_mm);
  assert.deepEqual(actual[v].trajectory_mm,expected[v].trajectory_mm);
  assert.ok(actual[v].trajectory_mm.length>=2);
  for(const k of ['small','reference','clothed-large'])assert.deepEqual(actual[v].proxy_results[k],reports[v].motion[k].pass_by_phase);
 }
});
test('Wave 17 pack allows v2 save/import and never places a comparison-only definition',async()=>{
 const former=await createNormalWorkshopCatalog(base,...old);
 const merged=await createNormalWorkshopCatalog(base,...old,catalog);
 for(const path of ['assembly/stage4a/example.json','assembly/stage4b-wave15/example-two.json','assembly/stage4b-wave16/example-slope.json']){
  const raw=await text(path);
  for(const saved of [raw,await former.rebind(raw)]){
   const converted=await loadAssembly(merged.catalog,await merged.rebind(saved));
   assert.deepEqual(converted.instances,JSON.parse(raw).instances);
  }
 }
 for(const [v,parts] of Object.entries(counts)){
  for(const [key,n] of Object.entries(parts)){
   const original=await text(dir+key+'-'+v+'.json');
   const saved=await merged.rebind(original),model=await loadAssembly(merged.catalog,saved);
   assert.equal(model.instances.length,n);assert.deepEqual(JSON.parse(saved),JSON.parse(await saveAssembly(merged.catalog,model)));
  }
 }
 const broken=JSON.parse(await text(dir+'example-one.json'));
 broken.instances[0].definition_id=gallery.definitions.find(comparison).id;
 await assert.rejects(merged.rebind(JSON.stringify(broken)));
});
