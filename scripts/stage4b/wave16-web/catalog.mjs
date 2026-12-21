import assert from 'node:assert/strict';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';
import {inspectGlb,checkGlbNodes,displayBounds,placedBounds,checkReferenceMaterials} from '../../../assembly/stage4a/glb-scene.mjs';

const dir='assembly/stage4b-wave16',cad='cad/stage4b/timber-wall';
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const prior=await read('assembly/stage4b-wave15/workshop-catalog.json');
const {schema_version,unit,frame,basis}=prior;
const baseline_commit='dc80e28e1753c19680dfc91c24193ebf18e514f5';
const variants=['one','two','slope'];
const groups=['substrate','finish','gable','opening','walls'];
const layouts=(await read(cad+'/placements.json')).variants;
assert.deepEqual(Object.keys(layouts).sort(),[...variants].sort());
const standalone=[...new Set(variants.flatMap(v=>layouts[v].map(p=>p.stem)))].sort();
assert.ok(standalone.every(stem=>/^wall-[a-z0-9-]+$/.test(stem)),'invalid standalone stem');
const studies=['study-truewall','study-hybrid','study-opening-minimal','study-opening-shift',
 'study-through-post','study-brace','study-nuki','study-wall-exploded'];
const full=variants.map(v=>'wall-'+v);
const labels={
 'wall-one':'第16便｜西櫓・板壁の基準案・一間','wall-two':'第16便｜西櫓・板壁の基準案・二間',
 'wall-slope':'第16便｜西櫓・板壁の基準案・支持差120 mm',
 'study-truewall':'壁方式｜土壁・真壁の外観','study-hybrid':'壁方式｜土壁と板張り',
 'study-opening-minimal':'開口比較｜開口を少なくした案','study-opening-shift':'開口比較｜開口部の位置を調整した案',
 'study-through-post':'補助架構比較｜四隅の通し柱','study-brace':'補助架構比較｜筋交い',
 'study-nuki':'補助架構比較｜貫・横架材','study-wall-exploded':'分解図｜壁下地と板壁',
 'wall-panel-lower':'第16便｜下段・板壁','wall-panel-upper':'第16便｜上段・板壁','wall-panel-entry':'第16便｜出入口の板壁',
 'wall-panel-window':'第16便｜窓の板壁','wall-gable-infill':'第16便｜妻壁',
 'wall-eave-closure':'第16便｜軒下の閉じ板','wall-rail':'第16便｜壁下地・横桟',
};
function standaloneLabel(stem){
 const m=/^wall-panel-(entry|window|solid)-(\d+)-(\d+)$/.exec(stem);
 if(m)return '第16便｜'+({entry:'出入口の板壁',window:'窓の板壁',solid:'開口なしの板壁'})[m[1]]+' '+m[3]+'×'+m[2]+' mm';
 const n=/^wall-substrate-(\d+)-(\d+)(-entry)?$/.exec(stem);
 if(n)return '第16便｜壁下地 '+n[1]+'×'+n[2]+' mm'+(n[3]?'・出入口':'');
 return ({
  'wall-frame-door':'第16便｜出入口枠','wall-frame-win':'第16便｜窓枠',
  'wall-gable-rail':'第16便｜妻壁下地','wall-gable-skin':'第16便｜妻壁面材',
  'wall-eave-short':'第16便｜軒下の閉じ板・一間','wall-eave-long':'第16便｜軒下の閉じ板・二間',
  'wall-band-floor-single':'第16便｜床まわりの閉じ板・基本',
  'wall-band-floor-mid-left':'第16便｜床まわりの閉じ板・中間支持左',
  'wall-band-floor-mid-right':'第16便｜床まわりの閉じ板・中間支持右',
  'wall-band-gable':'第16便｜妻の梁まわりの閉じ板',
 })[stem]??('第16便｜'+stem);
}
const definitions=[], byStem=new Map(), layers={}, manifests={};
function role(p){
 if(p.unit_id?.startsWith('wall-'))return p.unit_id.slice(5);
 if(/^(Deck|Cover|Roof|Rafter|RidgePost|EaveSeat|Verge|RakeTrim)/.test(p.glb_node))return 'roof';
 return 'frame';
}
for(const stem of [...full,...standalone,...studies]){
 const manifest=cad+'/'+stem+'.manifest.json', m=await read(manifest);
 const glb=cad+'/'+stem+'.glb';
 const raw=await readFile(glb),sha=createHash('sha256').update(raw).digest('hex');
 const layersByNode=Object.fromEntries(m.parts.map(p=>[p.glb_node,role(p)]));
 const protectedNodes=m.parts.filter(p=>p.unit_id?.startsWith('wall-')||standalone.includes(stem)).map(p=>p.glb_node);
 const d={id:m.assembly_id,upstream_id:m.assembly_id,revision:m.revision,basis,pose:null,subset:null,
    eligibility:'reference_only',label:labels[stem]??standaloneLabel(stem),nodes:m.parts.map(p=>p.glb_node),ports:{},manifest,glb,glb_sha256:sha,reference_material_nodes:protectedNodes};
 const j=inspectGlb(Uint8Array.from(raw).buffer);
 checkGlbNodes(d,m,j);
 checkReferenceMaterials(d,j);
 assert.match(d.id,/^[A-Z0-9_-]+$/);
 assert.ok(!definitions.some(a=>a.id===d.id),d.id);
 definitions.push(d);byStem.set(stem,d);manifests[stem]=m;
 layers[d.id]={isAssembly:full.includes(stem)||studies.includes(stem),
  sameCamera:stem==='wall-one'||(studies.includes(stem)&&stem!=='study-wall-exploded'),nodes:layersByNode};
}
const catalog={schema_version,unit,frame,basis,baseline_commit,definitions};
const workshopCatalog={...catalog,definitions:[...full,...standalone].map(stem=>byStem.get(stem))};
await mkdir(dir,{recursive:true});
const doc=async(name,v)=>writeFile(`${dir}/${name}.json`,JSON.stringify(v,null,2)+'\n');
await doc('catalog',catalog);await doc('workshop-catalog',workshopCatalog);await doc('layers',layers);
function placed(p,i){
 const d=byStem.get(p.stem);
 return {id:'Wall'+String(i+1).padStart(3,'0'),definition_id:d.id,revision:d.revision,
  pose:null,translation_m:p.xyz_mm.map(v=>v/1000),yaw_quarters:p.yaw_quarters};
}
const whole=v=>[{stem:'wall-'+v,xyz_mm:[0,0,0],yaw_quarters:0}];
async function save(name,items,source=workshopCatalog){
 await writeFile(`${dir}/${name}.json`,await saveAssembly(source,
  {schema_version:2,unit,frame,basis,catalog_commit:baseline_commit,connections:[],instances:items.map(placed)}));
}
const subsets={};
await save('exhibit',whole('one'),catalog);
for(const [idx,v] of variants.entries()){
 const f=manifests['wall-'+v], sourceParts=f.parts.filter(p=>!p.unit_id?.startsWith('wall-'));
 const existing=await read(prior.definitions[idx].manifest);
 assert.deepEqual(Object.fromEntries(sourceParts.map(p=>[p.glb_node,p.bounds_m])),Object.fromEntries(existing.parts.map(p=>[p.glb_node,p.bounds_m])),v+' Wave 15 reuse');
 const wallParts=f.parts.filter(p=>p.unit_id?.startsWith('wall-'));
 const targets=new Map(wallParts.map(p=>[p.glb_node,p]));
 const used=new Set();
 for(const [i,p] of layouts[v].entries()){
  assert.ok(groups.includes(p.role.slice(5))&&p.role!=='wall-walls',p.role);
  const source=manifests[p.stem].parts;
  const placement=placed(p,i);
  assert.deepEqual(Object.keys(p.nodes).sort(),source.map(n=>n.glb_node).sort(),p.stem+' mapping is incomplete');
  for(const q of source){
   const name=p.nodes[q.glb_node],target=targets.get(name);
   assert.ok(target&&target.unit_id===p.role&&!used.has(name),v+' '+name);
   used.add(name);
   const a=placedBounds(q.bounds_m,placement),b=displayBounds(target.bounds_m);
   assert.ok(a.every((x,j)=>Math.abs(x-b[j])<1e-7),v+' '+name+' origin/extent drift');
  }
 }
 assert.equal(used.size,wallParts.length,v+' contains an unregistered wall part');
 subsets[v]={example:1};
 await save('example-'+v,whole(v));
 for (const layer of groups){
  const selected=layouts[v].filter(p=>layer==='walls'||p.role==='wall-'+layer);
  assert.ok(selected.length>0,v+' '+layer+' is empty');
  subsets[v][layer]=selected.length;
  await save(layer+'-'+v,selected);
 }
}
await doc('subset-counts',subsets);
