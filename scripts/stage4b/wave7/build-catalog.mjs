import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const read=async path=>JSON.parse(await readFile(path,'utf8'));
const dump=value=>JSON.stringify(value,null,2)+'\n';
const out='assembly/stage4b-wave7/';
const prefix='cad/stage4b/west-gate-wave7/';
const base=await read('assembly/stage4b-wave3/catalog.json');
const design=await read('assembly/stage4b-wave2/design.json');
const left=await read('assembly/stage4b/example.json');
const d1={pivot_x:design.pivot_x,pivot_y:design.pivot_y,bearing_z:design.bearing_z,leaf_ground:design.leaf_ground};
await writeFile(out+'layout.mjs','// Derived from immutable Stage 4-B D0/D1 inputs; regenerate with scripts/stage4b/wave7/build-catalog.mjs.\n'
  +'export const westGateD1 = '+JSON.stringify(d1)+';\n'
  +'export const leftLeaf = '+JSON.stringify({instances:left.instances})+';\n');
const {ids,poseDocument}=await import('../../../assembly/stage4b-wave7/poses.mjs');
const defs=base.definitions.filter(d=>d.id!=='YAM-WEST-LINTEL');
for(const [key,id] of Object.entries(ids)){
  const stem='west-gate-'+key+'-4200', node='WestGate'+key[0].toUpperCase()+key.slice(1)+'4200';
  const glb=prefix+stem+'.glb', manifest=prefix+stem+'.manifest.json';
  const label={board:'内端調整板（比較用・左右共通）',rail:'横桟（比較用・上下左右共通）',lintel:'上部横架材（比較用）'}[key];
  const ports=key==='lintel'?Object.fromEntries(['L','R'].map((s,k)=>[s+'-seat',{point_m:[k?2.1:-2.1,0,0],outward:[0,0,-1],type:'west-gate-d2-lintel'}])):{};
  defs.push({id,upstream_id:id,revision:'D4200',pose:null,subset:null,basis:'D',eligibility:'reference_only',
    label,nodes:[node],ports,manifest,glb,glb_sha256:createHash('sha256').update(await readFile(glb)).digest('hex')});
}
const catalog={...base,baseline_commit:'c2f2ed8f5170d372208d739276eb0bca4d5c110a',definitions:defs};
await writeFile(out+'catalog.json',dump(catalog));
await writeFile(out+'example.json',await poseDocument(catalog,'closed'));
