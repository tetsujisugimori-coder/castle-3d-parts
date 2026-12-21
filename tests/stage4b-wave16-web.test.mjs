import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {dirname,join} from 'node:path';
import {test} from 'node:test';
import {loadAssembly,saveAssembly} from '../assembly/stage4a/contract.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';
import {checkGlbNodes,inspectGlb,verifyGlbBytes,checkReferenceMaterials,placedBounds,displayBounds} from '../assembly/stage4a/glb-scene.mjs';

const text=p=>readFile(p,'utf8');
const json=async p=>JSON.parse(await text(p));
const bytes=async p=>Uint8Array.from(await readFile(p)).buffer;
const sha=b=>createHash('sha256').update(b).digest('hex');
const dir='assembly/stage4b-wave16/';
const gallery=await json(dir+'catalog.json'), catalog=await json(dir+'workshop-catalog.json');
const layers=await json(dir+'layers.json'), counts=await json(dir+'subset-counts.json');
const prior=await json('assembly/stage4b-wave15/workshop-catalog.json');
const base=await json('assembly/stage4a/catalog.json');
const old=await Promise.all([6,7,8,9,10,11,12,13,14].map(i=>json('assembly/stage4b-wave'+i+'/catalog.json')));
const comparison=d=>d.glb.split('/').at(-1).startsWith('study-');
test('Wave 16 CAD/export hashes, named GLB parts and display material contract',async()=>{
 assert.deepEqual(catalog.definitions,gallery.definitions.filter(d=>!comparison(d)));
 assert.ok(gallery.definitions.some(comparison));
 for(const [i,d] of gallery.definitions.entries()){
  assert.deepEqual(d.ports,{}); // No certified structural joints.
  const raw=await bytes(d.glb),m=await json(d.manifest);
  for(const {path,sha256} of Object.values(m.files))assert.equal(sha(await readFile(join(dirname(d.manifest),path))),sha256,path);
  assert.equal(await verifyGlbBytes(raw,d.glb_sha256),d.glb_sha256);
  const j=inspectGlb(raw);assert.equal(checkGlbNodes(d,m,j).length,d.nodes.length);
  checkReferenceMaterials(d,j);
  assert.equal(Object.keys(layers[d.id].nodes).length,d.nodes.length);
  if(i<3){
   const roles=Object.values(layers[d.id].nodes);
   for(const role of ['roof','frame','substrate','finish','opening','gable'])assert.ok(roles.includes(role),role);
   assert.ok(m.parts.some(p=>p.unit_id?.startsWith('wall-')));
  }
  const missing=structuredClone(j);missing.nodes.pop();
  assert.throws(()=>checkGlbNodes(d,m,missing),/expected fixed flat GLB scene|node set mismatch/);
  new Uint8Array(raw)[raw.byteLength-1]^=1;
  await assert.rejects(verifyGlbBytes(raw,d.glb_sha256),/SHA-256 mismatch/);
 }
});
test('missing, default or explicit white materials are refused, not just checksum mismatches',async()=>{
 const d=catalog.definitions[0],original=inspectGlb(await bytes(d.glb)),node=d.reference_material_nodes[0];
 assert.ok(node);
 const split=structuredClone(original);
 const primitives=split.meshes[split.nodes.find(n=>n.name===node).mesh].primitives;
 primitives.push(structuredClone(primitives[0]));
 assert.throws(()=>checkReferenceMaterials(d,split),/requires one flat primitive/);
 for(const mutation of [
  (p)=>delete p.material,
  (p,j)=>{delete j.materials[p.material].pbrMetallicRoughness.baseColorFactor},
  (p,j)=>{j.materials[p.material].pbrMetallicRoughness.baseColorFactor=[1,1,1,1]},
 ]){
  const j=structuredClone(original);
  mutation(j.meshes[j.nodes.find(n=>n.name===node).mesh].primitives[0],j);
  assert.throws(()=>checkReferenceMaterials(d,j),/reference material missing or white/);
 }
});
test('workshop v2 places all subsets, rejects comparison-only units and restores former catalog saves',async()=>{
 const former=await createNormalWorkshopCatalog(base,...old,prior);
 const current=await createNormalWorkshopCatalog(base,...old,prior,catalog);
 const paths=['assembly/stage4a/example.json','assembly/stage4b-wave11/example-two.json',
  'assembly/stage4b-wave15/example-two.json','assembly/stage4b-wave15/roof-slope.json'];
 for(const path of paths){
  const raw=await text(path),converted=await current.rebind(raw);
  assert.deepEqual((await loadAssembly(current.catalog,converted)).instances,JSON.parse(raw).instances);
  const oldMerged=await former.rebind(raw);
  assert.deepEqual((await loadAssembly(current.catalog,await current.rebind(oldMerged))).instances,JSON.parse(raw).instances);
 }
 for(const [variant,group] of Object.entries(counts)){
  for(const [role,count] of Object.entries(group)){
   const raw=await text(dir+role+'-'+variant+'.json'), rebound=await current.rebind(raw), loaded=await loadAssembly(current.catalog,rebound);
   assert.equal(loaded.instances.length,count);assert.deepEqual(loaded.instances,JSON.parse(raw).instances);
   assert.deepEqual(JSON.parse(await saveAssembly(current.catalog,loaded)),JSON.parse(rebound));
  }
 }
 const bad=JSON.parse(await text(dir+'walls-one.json'));
 bad.instances[0].definition_id=gallery.definitions.find(comparison).id;
 await assert.rejects(current.rebind(JSON.stringify(bad)));
});
test('same-transform pack reproduces all installed wall bounds; a swapped coordinate does not',async()=>{
 const layout=await json('cad/stage4b/timber-wall/placements.json');
 const defs=Object.fromEntries(catalog.definitions.map(d=>[d.glb.split('/').at(-1).replace('.glb',''),d]));
 for(const v of ['one','two','slope']){
  const full=await json(defs['wall-'+v].manifest), targets=new Map(full.parts.filter(p=>p.unit_id?.startsWith('wall-')).map(p=>[p.glb_node,p]));
  const placed=await loadAssembly(catalog,await text(dir+'walls-'+v+'.json'));
  assert.equal(placed.instances.length,layout.variants[v].length);
  for(const [i,p] of placed.instances.entries()){
   const raw=layout.variants[v][i], d=defs[raw.stem];assert.equal(p.definition_id,d.id);
   const m=await json(d.manifest);
   for(const part of m.parts){
    const name=raw.nodes[part.glb_node];assert.ok(targets.has(name),name);
    const box=displayBounds(targets.get(name).bounds_m);targets.delete(name);
    const same=b=>b.every((x,j)=>Math.abs(x-box[j])<1e-7);
    assert.ok(same(placedBounds(part.bounds_m,p)));
    const broken={...p,translation_m:p.translation_m.map((x,j)=>j===0?x+.001:x)};
    assert.equal(same(placedBounds(part.bounds_m,broken)),false);
   }
  }
  assert.equal(targets.size,0);
 }
});
