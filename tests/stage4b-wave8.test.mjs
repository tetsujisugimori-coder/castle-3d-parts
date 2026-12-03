import assert from 'node:assert/strict';
import test from 'node:test';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {loadAssembly,saveAssembly,worldPort} from '../assembly/stage4a/contract.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';
import {componentDocument,replaceSupport,sitingDocument,sitingModel,situations,supportIds} from '../assembly/stage4b-wave8/siting.mjs';
import {checkGlbNodes,inspectGlb} from '../assembly/stage4a/glb-scene.mjs';

const read=path=>JSON.parse(readFileSync(path,'utf8'));
const candidate='assembly/stage4b-wave8/';
const catalog=read(candidate+'catalog.json');
const design=read('assembly/stage4b-wave3/design.json');
const iteration=[4200,4600].flatMap(span=>Object.keys(situations).map(situation=>({span,situation})));

test('Wave 8 v2 default is the tracked reference and reuses exact inherited definitions',async()=>{
  const text=await sitingDocument(catalog,design);
  assert.equal(text,readFileSync(candidate+'example.json','utf8'));
  const {instances,connections}=await loadAssembly(catalog,text);
  assert.equal(instances.length,33);
  assert.equal(connections.length,15);
  const prior=read('assembly/stage4b-wave7/catalog.json');
  for(const part of prior.definitions){
    assert.deepEqual(catalog.definitions.find(item=>item.id===part.id),part);
  }
});

test('both spans, all five settings, four stored poses and three elevations preserve supported ports',async()=>{
  for(const options of iteration){
    for(const pose of ['closed','left','right','both']){
      for(const lift of [0,100,200]){
        const text=await sitingDocument(catalog,design,{...options,pose,lift});
        const doc=await loadAssembly(catalog,text);
        const get=id=>doc.instances.find(p=>p.id===id);
        const left=get('L-post'),right=get('R-post'),lintel=get('lintel');
        assert.equal(Math.round((right.translation_m[0]-left.translation_m[0])*1000),options.span);
        assert.equal(left.translation_m[2],lift/1000);
        assert.equal(right.translation_m[2],lift/1000);
        assert.deepEqual(worldPort(catalog,left,'d2-top').point_m,worldPort(catalog,lintel,'L-seat').point_m);
        assert.equal(Boolean(get('stairs')),['D','E'].includes(options.situation));
        if(get('stairs'))assert.deepEqual(worldPort(catalog,get('landing'),'near').point_m,worldPort(catalog,get('stairs'),'top').point_m);
      }
    }
  }
});

test('support swaps keep the other side and the gate intact, reject malformed positions and units',async()=>{
  const original=sitingModel(catalog,design,{span:4600,situation:'E',pose:'right'});
  for(const side of ['L','R']){
    for(const height of [100,150,200]){
      const next=replaceSupport(catalog,original,side,height);
      await saveAssembly(catalog,next);
      assert.deepEqual(next.connections,original.connections);
      assert.deepEqual(next.instances.filter(i=>![side+'-foot',side+'-base'].includes(i.id)),
        original.instances.filter(i=>![side+'-foot',side+'-base'].includes(i.id)));
      assert.equal(next.instances.find(i=>i.id===side+'-foot').definition_id,supportIds[height]);
      const bad=structuredClone(next);
      bad.instances.find(i=>i.id===side+'-base').translation_m[2]+=.001;
      await assert.rejects(saveAssembly(catalog,bad),/misaligned/);
    }
  }
  assert.throws(()=>replaceSupport(catalog,original,'L',101),/支持/);
  assert.throws(()=>replaceSupport(catalog,{...original,connections:[]},'L',100),/接続/);
  const wrong=await sitingDocument(catalog,design);
  await assert.rejects(loadAssembly(catalog,wrong.replace('"unit": "m"','"unit": "mm"')),/header/);
  assert.throws(()=>sitingModel(catalog,design,{span:4.2}),/門幅/);
});

test('normal workshop imports Wave 7 merged v2 and Wave 8 references without weakening verification',async()=>{
  const initial=read('assembly/stage4a/catalog.json');
  const timber=read('assembly/stage4b-wave6/catalog.json');
  const gate=read('assembly/stage4b-wave7/catalog.json');
  const older=await createNormalWorkshopCatalog(initial,timber,gate);
  const current=await createNormalWorkshopCatalog(initial,timber,gate,catalog);
  const old=await older.rebind(readFileSync('assembly/stage4b-wave7/example.json','utf8'));
  const migrated=await loadAssembly(current.catalog,await current.rebind(old));
  assert.deepEqual(migrated.instances,JSON.parse(old).instances);
  await assert.rejects(current.rebind(old.replace('"unit": "m"','"unit": "mm"')),/header/);
  const sample=readFileSync(candidate+'example.json','utf8');
  assert.deepEqual((await loadAssembly(current.catalog,await current.rebind(sample))).instances,JSON.parse(sample).instances);
});

test('four new parts have CAD, STEP, Blender, and GLB bytes matching their manifests',async()=>{
  const parts=catalog.definitions.filter(d=>d.revision==='D8');
  assert.equal(parts.length,4);
  for(const part of parts){
    const manifest=read(part.manifest);
    assert.deepEqual(manifest.ports,part.ports);
    for(const entry of Object.values(manifest.files)){
      const bytes=readFileSync(entry.repository_path);
      assert.equal(createHash('sha256').update(bytes).digest('hex'),entry.sha256);
    }
    const bytes=readFileSync(part.glb);
    checkGlbNodes(part,manifest,inspectGlb(Uint8Array.from(bytes).buffer));
    assert.equal((await loadAssembly(catalog,await componentDocument(catalog,part.id))).instances.length,1);
  }
});

test('PAL-U01 can be placed either side with a 100 mm allowance outside the landing, without inventing a port',async()=>{
  const legacy=read('assembly/stage4a/catalog.json');
  const timber=read('assembly/stage4b-wave6/catalog.json');
  const gate=read('assembly/stage4b-wave7/catalog.json');
  const {catalog:normal}=await createNormalWorkshopCatalog(legacy,timber,gate,catalog);
  const fence=legacy.definitions.find(row=>row.id==='PAL-U01');
  const solid=read(fence.manifest).parts.filter(part=>part.unit_id===fence.subset);
  const ends=[Math.min(...solid.map(part=>part.bounds_m[0])),Math.max(...solid.map(part=>part.bounds_m[3]))];
  assert.deepEqual(ends,[-2.475,2.475]);
  const reference=sitingModel(normal,design,{span:4600,situation:'E',pose:'both'});
  for(const [id,x] of [['west-fence',-5.375],['east-fence',5.375]]){
    reference.instances.push({id,definition_id:fence.id,revision:fence.revision,pose:fence.pose,
      translation_m:[x,0,0],yaw_quarters:0});
    const innerEdge=x>0?x+ends[0]:Math.abs(x+ends[1]);
    assert.ok(Math.abs(innerEdge-2.8-.1)<1e-9);
  }
  assert.equal((await loadAssembly(normal,await saveAssembly(normal,reference))).connections.length,15);
  assert.ok(normal.definitions.filter(row=>row.id==='YAM-WEST-POST').every(row=>
    Object.values(row.ports).every(port=>port.type!==fence.ports.right.type)));
});
