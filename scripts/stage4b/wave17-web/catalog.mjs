import assert from 'node:assert/strict';
import {mkdir,readdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';
import {inspectGlb,checkGlbNodes,placedBounds,displayBounds,checkReferenceMaterials} from '../../../assembly/stage4a/glb-scene.mjs';

const read=async p=>JSON.parse(await readFile(p,'utf8'));
const dir='assembly/stage4b-wave17',cad='cad/stage4b/timber-ladder';
const {schema_version,unit,frame,basis}=await read('assembly/stage4b-wave16/workshop-catalog.json');
const baseline_commit='707f668db6b286b1c655e2454577aa47fb93338f';
const variants=['one','two','slope'], full=variants.map(v=>'ladder-'+v);
const names=(await readdir(cad)).filter(x=>x.endsWith('.manifest.json')).map(x=>x.slice(0,-14)).sort();
assert.ok(full.every(s=>names.includes(s)),names);
const studies=names.filter(s=>s.startsWith('study-'));
assert.ok(studies.length>=2,'comparison models missing');
const individual=names.filter(s=>!full.includes(s)&&!studies.includes(s));
assert.ok(individual.length>0,'individual CAD parts missing');
const labels={
 'ladder-one':'第17便｜西櫓・一間','ladder-two':'第17便｜西櫓・二間',
 'ladder-slope':'第17便｜西櫓・支持差120 mm','ladder-kit-one':'第17便｜梯子と開口床板（組済）',
 'ladder-stile':'梯子側材','ladder-rung':'梯子踏桟','ladder-top-bracket':'上部取付材','ladder-foot':'下部支持材',
 'study-minimal':'比較｜最小開口','study-steep':'比較｜垂直に近い梯子','study-stair':'比較｜急勾配の占有模型',
 'study-open-no-ties':'比較｜開口補助材なし','study-exploded':'詳細｜梯子と床板の分解','study-section':'詳細｜実CAD断面・人体模型',
};
const definitions=[],byStem=new Map(),layers={},manifests={};
const role=p=>{
 const id=p.unit_id??'';
 if(/^opening-floor|floor-opening|floor-cut|ladder-floor/i.test(id)||/^OpeningFloor|CutFloor/i.test(p.glb_node))return 'opening';
 if(/^ladder/i.test(id)||/^Ladder/i.test(p.glb_node))return 'ladder';
 if(/^study/i.test(id))return 'study';
 if(id.startsWith('wall-')||/^Wall/i.test(p.glb_node))return 'wall';
 if(/^(Deck|Cover|Roof|Rafter|RidgePost|EaveSeat|Verge|RakeTrim)/.test(p.glb_node))return 'roof';
 return 'frame';
};
for(const s of [...full,...individual,...studies]){
 const manifest=cad+'/'+s+'.manifest.json',m=await read(manifest),glb=cad+'/'+s+'.glb';
 const raw=await readFile(glb),sha=createHash('sha256').update(raw).digest('hex');
 assert.equal(m.files.glb.sha256,sha,glb);
 const roleByNode=Object.fromEntries(m.parts.map(p=>[p.glb_node,role(p)]));
 const d={id:m.assembly_id,upstream_id:m.assembly_id,revision:m.revision,basis,pose:null,subset:null,eligibility:'reference_only',
  label:labels[s]??('第17便｜'+s),nodes:m.parts.map(p=>p.glb_node),ports:{},manifest,glb,glb_sha256:sha};
 assert.match(d.id,/^[A-Z0-9_-]+$/);
 assert.ok(!definitions.some(x=>x.id===d.id),'duplicate ID '+d.id);
 const j=inspectGlb(Uint8Array.from(raw).buffer);
 checkGlbNodes(d,m,j);
 const fresh=m.parts.filter(p=>['ladder','opening'].includes(roleByNode[p.glb_node]));
 if(fresh.length){
  d.reference_material_nodes=fresh.map(x=>x.glb_node);
  checkReferenceMaterials(d,j);
 }
 definitions.push(d);byStem.set(s,d);manifests[s]=m;
 layers[d.id]={variant:full.includes(s)?variants[full.indexOf(s)]:null,study:studies.includes(s),sameCamera:studies.includes(s)&&!['study-section','study-exploded'].includes(s),nodes:roleByNode};
}
const catalog={schema_version,unit,frame,basis,baseline_commit,definitions};
const workshopCatalog={...catalog,definitions:definitions.filter(d=>!layers[d.id].study)};
const geometry=await read(cad+'/ladder-interface.json'),report=await read(cad+'/cad-report.json'),paths={};
for(const v of variants){
 const {trajectory_mm,opening_bbox_mm}=geometry.variants[v];
 assert.ok(trajectory_mm.length>=2&&trajectory_mm.every(p=>p.length===3&&p.every(Number.isFinite)),v+' trajectory');
 assert.ok(opening_bbox_mm.length===6&&opening_bbox_mm.every(Number.isFinite),v+' opening');
 for(let i=0;i<3;i++)assert.ok(opening_bbox_mm[i]<opening_bbox_mm[i+3]);
 const summary={};
 for(const name of ['small','reference','clothed-large']){
  const result=report.variants[v].motion[name];
  assert.ok(result.pass_by_phase.length===3&&result.pass_by_phase.every(x=>typeof x==='boolean'));
  summary[name]=result.pass_by_phase;
 }
 paths[v]={trajectory_mm,opening_bbox_mm,proxy_results:summary};
}
await mkdir(dir,{recursive:true});
const doc=async(n,v)=>writeFile(dir+'/'+n+'.json',JSON.stringify(v,null,2)+'\n');
await Promise.all([doc('catalog',catalog),doc('workshop-catalog',workshopCatalog),doc('layers',layers),doc('path',paths)]);
function placed(p,i){
 const d=byStem.get(p.stem);
 assert.ok(d,'unknown Wave 17 stem '+p.stem);
 return {id:'Ladder'+String(i+1).padStart(3,'0'),definition_id:d.id,revision:d.revision,pose:null,
   translation_m:p.xyz_mm.map(n=>n/1000),yaw_quarters:p.yaw_quarters};
}
async function save(name,placements,source=workshopCatalog){
 await writeFile(dir+'/'+name+'.json',await saveAssembly(source,{schema_version:2,unit,frame,basis,
  catalog_commit:baseline_commit,connections:[],instances:placements.map(placed)}));
}
const whole=v=>[{stem:'ladder-'+v,xyz_mm:[0,0,0],yaw_quarters:0}];
await save('exhibit',whole('one'),catalog);
let layouts;
try{layouts=(await read(cad+'/placements.json')).variants}
catch(e){if(e.code!=='ENOENT')throw e}
// Part assets share a CAD-local min-corner origin. Keep typed components
// separately editable when their bounds exactly reproduce the packaged CAD.
const localTypeFor=new Map();
for(const s of individual){
 const one=manifests[s];
 if(one.parts.length===1&&one.placement_reference?.source_node===one.parts[0].glb_node)
  localTypeFor.set(one.parts[0].glb_node,s);
}
function derivedParts(v){
 const whole=manifests['ladder-'+v];
 const targets=whole.parts.filter(p=>['ladder','opening'].includes(role(p)));
 if(!targets.length)return null;
 const placements=[];
 for(const p of targets){
  // These are the two repeated types in the BRep generator: same-section rails
  // and same-size flat rungs. No freeform, arbitrary matching by bounds alone.
  const equivalent=/^LadderRung_\d+$/.test(p.glb_node)?'LadderRung_01':p.glb_node==='LadderStileB'?'LadderStileA':
   p.glb_node.replace(/^(OpeningFloor_\d+)_A_(\d+)$/,'$1_$2');
  const stem=localTypeFor.get(equivalent);
  if(!stem)return null;
  const src=manifests[stem].parts[0];
  const origin=p.bounds_m.slice(0,3).map((x,i)=>(x-src.bounds_m[i])*1000);
  const instance={stem,xyz_mm:origin,yaw_quarters:0,nodes:{[src.glb_node]:p.glb_node}};
  if(!placedBounds(src.bounds_m,placed(instance,placements.length)).every((x,i)=>Math.abs(x-displayBounds(p.bounds_m)[i])<.0000001))
   return null;
  placements.push(instance);
 }
 return placements;
}
const counts={};
for(const v of variants){
 await save('example-'+v,whole(v));counts[v]={example:1};
 const layout=layouts?.[v]??derivedParts(v);
 if(!layout?.length){
  const pack=manifests['ladder-kit-one'];
  if(pack){
   const asMap=new Map(manifests['ladder-'+v].parts.map(p=>[p.glb_node,p]));
   const inPlace=pack.parts.every(p=>p.bounds_m.every((n,k)=>Math.abs(n-(asMap.get(p.glb_node)?.bounds_m[k]??Infinity))<.0000001));
   if(inPlace){await save('kit-'+v,[{stem:'ladder-kit-one',xyz_mm:[0,0,0],yaw_quarters:0}]);counts[v].kit=1}
  }
  continue;
 }
 const target=new Map(manifests['ladder-'+v].parts.map(p=>[p.glb_node,p]));
 const used=new Set();
 for(const [i,p] of layout.entries()){
  for(const part of manifests[p.stem].parts){
   const name=p.nodes[part.glb_node],t=target.get(name);
   assert.ok(t&&!used.has(name),v+' '+name+' duplicate or absent');
   used.add(name);
   assert.ok(placedBounds(part.bounds_m,placed(p,i)).every((n,k)=>Math.abs(n-displayBounds(t.bounds_m)[k])<.0000001),v+' '+name+' bounds');
  }
 }
 await save('kit-'+v,layout);counts[v].kit=layout.length;
}
await doc('subset-counts',counts);
