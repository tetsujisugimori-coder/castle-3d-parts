import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {loadAssembly, saveAssembly} from '../assembly/stage4a/contract.mjs';
import {checkGlbNodes, inspectGlb, verifyGlbBytes} from '../assembly/stage4a/glb-scene.mjs';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';

const folder = 'assembly/stage4b-wave6/';
const decode = async path => JSON.parse(await readFile(path, 'utf8'));
const [design, catalog, example] = await Promise.all([
  decode(folder+'design.json'),
  decode(folder+'catalog.json'),
  readFile(folder+'example.json', 'utf8'),
]);
const [definition] = catalog.definitions;
const sha = buffer => createHash('sha256').update(buffer).digest('hex');

test('the reference bay is classified D and has fixed asset, member and CAD-origin records', async () => {
  assert.equal(design.demand, 'YAM-009');
  assert.equal(design.placement, 'NOT_AUTHORIZED');
  assert.equal(design.historical_form, 'UNKNOWN');
  assert.equal(design.historical_dimensions, 'UNKNOWN');
  assert.equal(sha(await readFile(design.post_source.path)), design.post_source.sha256);
  assert.equal(definition.id, design.id);
  assert.equal(definition.eligibility, 'reference_only');
  const manifest = await decode(definition.manifest);
  const base = definition.manifest.slice(0, definition.manifest.lastIndexOf('/')+1);
  assert.deepEqual(Object.keys(manifest.files), ['cad', 'step', 'blender', 'glb']);
  for (const {path,sha256} of Object.values(manifest.files)) {
    assert.equal(sha(await readFile(base+path)), sha256, path);
  }
  const stored = await readFile(definition.glb);
  const buffer = stored.buffer.slice(stored.byteOffset, stored.byteOffset+stored.byteLength);
  await verifyGlbBytes(buffer, definition.glb_sha256);
  const scene = inspectGlb(buffer);
  const members = checkGlbNodes(definition, manifest, scene);
  assert.equal(members.length, 17);
  for (const [index, instance] of design.instances.entries()) {
    const {size,anchor=[0,0,0]} = design.types[instance.type];
    const lower = instance.at.map((coordinate,i)=>coordinate+anchor[i]);
    const upper = lower.map((coordinate,i)=>coordinate+size[i]);
    assert.deepEqual(members[index], {
      glb_node:instance.id, bounds_m:[...lower,...upper].map(v=>v/1000),
    });
  }
  const wrongRevision = structuredClone(scene);
  wrongRevision.nodes[0].extras.assembly_revision = 'wrong';
  assert.throws(()=>checkGlbNodes(definition,manifest,wrongRevision), /GLB node identity mismatch/);
  new Uint8Array(buffer)[buffer.byteLength-1] ^= 1;
  await assert.rejects(verifyGlbBytes(buffer, definition.glb_sha256), /SHA-256 mismatch/);
});

test('the whole bay round-trips as one rigid Stage 4-A v2 instance', async () => {
  const assembly = await loadAssembly(catalog, example);
  assert.equal(assembly.instances.length, 1);
  assert.equal(assembly.instances[0].definition_id, design.id);
  assert.deepEqual(assembly.connections, []);
  assert.deepEqual(JSON.parse(await saveAssembly(catalog, assembly)), JSON.parse(example));
  assembly.instances[0].revision = 'wrong';
  await assert.rejects(saveAssembly(catalog, assembly), /unknown definition\/revision\/pose/);
});

test('regular workshop preserves saved assemblies and rebinds only validated source documents', async () => {
  const originalCatalog = await decode('assembly/stage4a/catalog.json');
  const original = await readFile('assembly/stage4a/example.json', 'utf8');
  const {catalog: normal, rebind} = await createNormalWorkshopCatalog(originalCatalog, catalog);
  assert.deepEqual(normal.definitions, [...originalCatalog.definitions, definition]);
  await assert.rejects(createNormalWorkshopCatalog(originalCatalog, originalCatalog), /部品IDが重複/);
  for (const text of [original, example]) {
    const saved = JSON.parse(text);
    const updated = await rebind(text);
    const loaded = await loadAssembly(normal, updated);
    assert.equal(loaded.catalog_commit, normal.baseline_commit);
    assert.notEqual(loaded.catalog_sha256, saved.catalog_sha256);
    assert.deepEqual(loaded.instances, saved.instances);
    assert.deepEqual(loaded.connections, saved.connections);
    assert.equal(await rebind(updated), updated);
  }

  const old = JSON.parse(original);
  const timber = JSON.parse(example);
  await assert.rejects(rebind(JSON.stringify({...old, instances: [...old.instances, ...timber.instances]})), /unknown definition/);
  await assert.rejects(rebind(JSON.stringify({...old, schema_version: 3})), /unsupported assembly schema/);
  old.instances[0].translation_m[0] += 1;
  await assert.rejects(rebind(JSON.stringify(old)), /misaligned ports/);
  const foreign = JSON.stringify({...timber, catalog_commit: normal.baseline_commit});
  await assert.rejects(loadAssembly(normal, await rebind(foreign)), /catalog SHA-256 mismatch/);
});
