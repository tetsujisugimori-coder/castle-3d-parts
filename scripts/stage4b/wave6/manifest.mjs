import {readFile, writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';

const assemblyDir = 'assembly/stage4b-wave6';
const publishedDir = 'cad/stage4b/timber-bay';
const design = JSON.parse(await readFile(join(assemblyDir, 'design.json'), 'utf8'));
const fileNames = {cad:'FCStd', step:'step', blender:'blend', glb:'glb'};
const manifestName = 'timber-floor-bay.manifest.json';
const json = value => JSON.stringify(value, null, 2)+'\n';

const [modelDir, documentDir] = process.argv.slice(2);
if (!modelDir || !documentDir) {
  throw new Error('Usage: node scripts/stage4b/wave6/manifest.mjs <model-dir> <document-dir>');
}
const files = {};
for (const [kind, extension] of Object.entries(fileNames)) {
  const path = 'timber-floor-bay.'+extension;
  const bytes = await readFile(join(modelDir, path));
  files[kind] = {path, sha256:createHash('sha256').update(bytes).digest('hex')};
}
const parts = design.instances.map(({id,type,at}) => {
  const {size,anchor=[0,0,0]} = design.types[type];
  const min = at.map((value,i)=>value+anchor[i]);
  const max = min.map((value,i)=>value+size[i]);
  return {glb_node:id, bounds_m:[...min,...max].map(value=>value/1000)};
});
const identity = {revision:design.revision, basis:'D'};
const manifest = {
  schema_version:1, assembly_id:design.id, ...identity, cad_eligibility:'reference_only', files, parts,
};
const catalog = {
  schema_version:1, unit:'m', frame:design.frame, basis:'D',
  baseline_commit:'25468a570f24f2bc0f11119332524d31e22f068c',
  definitions:[{
    id:design.id, upstream_id:design.id, ...identity, pose:null, subset:null,
    eligibility:'reference_only', label:'柱・梁・床の一間架構（試作D）',
    nodes:parts.map(p=>p.glb_node), ports:{}, manifest:publishedDir+'/'+manifestName,
    glb:publishedDir+'/'+files.glb.path, glb_sha256:files.glb.sha256,
  }],
};
const example = {
  schema_version:2,unit:'m',frame:design.frame,basis:'D',catalog_commit:catalog.baseline_commit,
  instances:[{id:'Bay01',definition_id:design.id,revision:design.revision,pose:null,
    translation_m:[0,0,0],yaw_quarters:0}],connections:[],
};
await writeFile(join(modelDir,manifestName),json(manifest));
await writeFile(join(documentDir,'catalog.json'),json(catalog));
await writeFile(join(documentDir,'example.json'),await saveAssembly(catalog,example));
