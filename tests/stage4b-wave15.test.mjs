import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {dirname,join} from 'node:path';
import {test} from 'node:test';
import {loadAssembly,saveAssembly} from '../assembly/stage4a/contract.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';
import {checkGlbNodes,displayBounds,inspectGlb,placedBounds,toDisplay,verifyGlbBytes} from '../assembly/stage4a/glb-scene.mjs';

const text=p=>readFile(p,'utf8');
const json=async p=>JSON.parse(await text(p));
const sha=b=>createHash('sha256').update(b).digest('hex');
const dir='assembly/stage4b-wave15/';
const all=await json(dir+'catalog.json'), catalog=await json(dir+'workshop-catalog.json');
const layers=await json(dir+'layers.json');
const old=await Promise.all([6,7,8,9,10,11,12,13,14].map(i=>json('assembly/stage4b-wave'+i+'/catalog.json')));
const base=await json('assembly/stage4a/catalog.json');
const loadGlb=async d=>Uint8Array.from(await readFile(d.glb)).buffer;
test('fixed manifest, republish hashes, named GLB nodes and fault refusal across the models',async()=>{
  const expected=[62,97,62,1,1,1,1,1,1,1];
  assert.equal(all.definitions.length,14);
  assert.deepEqual(catalog.definitions,all.definitions.slice(0,10));
  for(const [index,d] of all.definitions.entries()){
    const m=await json(d.manifest);
    const raw=await loadGlb(d);
    assert.equal(sha(new Uint8Array(raw)),d.glb_sha256);
    for(const {path,sha256} of Object.values(m.files))assert.equal(sha(await readFile(join(dirname(d.manifest),path))),sha256,path);
    const inspected=inspectGlb(raw);
    const parts=checkGlbNodes(d,m,inspected);
    assert.equal(parts.length,expected[index]??d.nodes.length);
    assert.deepEqual(d.ports,{}); // geometric contact is not a certified joint
    assert.equal(Object.keys(layers[d.id].nodes).length,d.nodes.length);
    if(index<3){
      const kinds=Object.values(layers[d.id].nodes);
      assert.equal(kinds.filter(k=>k==='deck').length,2);
      assert.equal(kinds.filter(k=>k==='cover').length,2);
      assert.equal(kinds.filter(k=>k==='trim').length,3);
    }
    inspected.nodes.pop();
    assert.throws(()=>checkGlbNodes(d,m,inspected),/expected fixed flat GLB scene|node set mismatch/);
    new Uint8Array(raw)[raw.byteLength-1]^=1;
    await assert.rejects(verifyGlbBytes(raw,d.glb_sha256),/SHA-256 mismatch/);
  }
});
test('workshop v2 preserves coordinates, named shapes, separate layer placements and old imports',async()=>{
  const orig=await createNormalWorkshopCatalog(base,...old), current=await createNormalWorkshopCatalog(base,...old,catalog);
  const earlier=await text('assembly/stage4b-wave14/example-two.json'), merged=await orig.rebind(earlier);
  for(const v of ['one','two','slope']){
    for(const [stem,n] of [['example',1],['deck',2],['finish',5],['roof',7]]){
      const source=await text(dir+stem+'-'+v+'.json'),input=JSON.parse(source);
      const rebound=await current.rebind(source), restored=await loadAssembly(current.catalog,rebound);
      assert.equal(restored.instances.length,n);assert.deepEqual(restored.instances,input.instances);
      assert.deepEqual(JSON.parse(await saveAssembly(current.catalog,restored)),JSON.parse(rebound));
      if(stem==='deck'){
        const [a,b]=restored.instances;
        assert.deepEqual(a.translation_m,[0,v==='two'?1.05:0,6.72]);
        assert.deepEqual(b.translation_m,a.translation_m);
        assert.equal(a.yaw_quarters,0);assert.equal(b.yaw_quarters,2);
      }
    }
  }
  for(const oldText of [earlier,merged,await text('assembly/stage4b-wave13/example.json'),await text('assembly/stage4a/example.json')]){
    const rebound=await current.rebind(oldText);
    assert.deepEqual((await loadAssembly(current.catalog,rebound)).instances,JSON.parse(oldText).instances);
  }
  const good=JSON.parse(await text(dir+'roof-one.json'));
  for(const fail of [
    o=>{o.unit='mm'},o=>{delete o.instances[0].definition_id},
    o=>{o.instances[0].definition_id=all.definitions[10].id},
  ]){
    const bad=structuredClone(good);fail(bad);
    await assert.rejects(current.rebind(JSON.stringify(bad)));
  }
});
test('placed GLB x,z,-y mapping retains real shape dimensions after a right turn',async()=>{
  const d=catalog.definitions[3], m=await json(d.manifest), b=m.parts[0].bounds_m;
  assert.deepEqual(toDisplay([1.59,-1.2375,5.925]),[1.59,5.925,1.2375]);
  const placed=placedBounds(b,{translation_m:[3.25,-.5,.2],yaw_quarters:1});
  const dims=b=>[0,1,2].map(k=>Math.round((b[k+3]-b[k])*1e6));
  assert.deepEqual(dims(placed),[dims(b)[1],dims(b)[2],dims(b)[0]]);
});

test('v2 layered placement reconstructs the fixed adopted whole models without origin drift',async()=>{
 for(const [idx,v] of ['one','two','slope'].entries()){
  const full=await json(catalog.definitions[idx].manifest);
  const layered=await loadAssembly(catalog,await text(dir+'roof-'+v+'.json'));
  const ordered=['Deck_E','Deck_W','CoverBoards_E','CoverBoards_W','RoofCap','Verge_Lo','Verge_Hi'];
  assert.equal(layered.instances.length,ordered.length);
  for(const [i,instance] of layered.instances.entries()){
   const placement=catalog.definitions.find(d=>d.id===instance.definition_id);
   const part=(await json(placement.manifest)).parts[0];
   const fromWhole=full.parts.find(p=>p.glb_node===ordered[i]);
   assert.ok(fromWhole,ordered[i]);
   const browserBounds=placedBounds(part.bounds_m,instance);
   const wholeBounds=displayBounds(fromWhole.bounds_m);
   assert.ok(browserBounds.every((value,j)=>Math.abs(value-wholeBounds[j])<=1e-7),v+' '+ordered[i]);
  }
 }
});

test('GLB colors stay recognizable when Blender procedural color is not exportable',async()=>{
 const palette={deck:[.52,.27,.11],boardskin:[.215,.109,.053],thatch:[.31,.22,.072],tile:[.10,.12,.13]};
 for(const [stem,names] of [
  ['cover-one',['deck','boardskin']],['study-thatch',['thatch']],['study-tile',['tile']],
  ['deck-slide',['deck']],['boards-slide',['boardskin']],
 ]){
  const d=all.definitions.find(d=>d.glb.endsWith('/'+stem+'.glb'));
  const j=inspectGlb(await loadGlb(d));
  for(const name of names){
   const pbr=j.materials.find(m=>m.name===name)?.pbrMetallicRoughness;
   const rgb=pbr?.baseColorFactor;
   assert.ok(Array.isArray(rgb)&&rgb.length===4&&palette[name].every((v,i)=>Math.abs(rgb[i]-v)<1e-6)&&rgb[3]===1,
    stem+'/' +name+' lost the intended GLB material');
  }
 }
});
