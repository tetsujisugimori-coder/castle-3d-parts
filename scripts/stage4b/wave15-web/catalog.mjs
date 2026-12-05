import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {saveAssembly} from '../../../assembly/stage4a/contract.mjs';
import {inspectGlb,checkGlbNodes} from '../../../assembly/stage4a/glb-scene.mjs';

const dir='assembly/stage4b-wave15',cad='cad/stage4b/timber-roof-skin';
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const prior=await read('assembly/stage4b-wave14/catalog.json');
const {schema_version,unit,frame,basis}=prior;
const baseline_commit='e82be41822e1de68649460d29c07ac511ff0c978';
const definitions=[], layers={};
for(const [stem,label,n] of [
 ['cover-one','第15便｜西櫓・板葺案・一間',62],
 ['cover-two','第15便｜西櫓・板葺案・二間',97],
 ['cover-slope','第15便｜西櫓・板葺案・支持差120 mm',62],
 ['deck-slide','第15便｜屋根下地面・一間',1],
 ['deck-slide-two','第15便｜屋根下地面・二間',1],
 ['boards-slide','第15便｜板葺表現ユニット・一間',1],
 ['boards-slide-two','第15便｜板葺表現ユニット・二間',1],
 ['ridge-cap','第15便｜棟覆い・一間',1],
 ['ridge-cap-two','第15便｜棟覆い・二間',1],
 ['rake-trim','第15便｜けらばの化粧板',1],
 // The comparison variants are separately flagged and not in the normal parts shelf.
 ['study-verge-flush','比較のみ｜端垂木と一致するけらば',null],
 ['study-verge-wide','比較のみ｜旧仮屋根相当のけらば',null],
 ['study-thatch','比較のみ｜植物系葺材の厚さ',null],
 ['study-tile','比較のみ｜瓦葺を想定した外観',null],
]){
 const manifest=cad+'/'+stem+'.manifest.json', m=await read(manifest);
 const glb=cad+'/'+stem+'.glb';
 const raw=await readFile(glb), sha=createHash('sha256').update(raw).digest('hex');
 const def={id:m.assembly_id,upstream_id:m.assembly_id,revision:m.revision,basis,pose:null,subset:null,
   eligibility:'reference_only',label,nodes:m.parts.map(p=>p.glb_node),ports:{},manifest,glb,glb_sha256:sha};
 if(n!==null && def.nodes.length!==n)throw Error('Wave 15 placement count mismatch: '+stem);
 checkGlbNodes(def,m,inspectGlb(Uint8Array.from(raw).buffer));
 definitions.push(def);
 const isAssembly=stem.startsWith('cover-')||stem.startsWith('study-');
 function layer(part){
  const type=part.glb_node.split('_')[0];
  if(part.unit_id==='roof-deck'||/^Deck/.test(type))return 'deck';
  if(part.unit_id==='roof-cover'||/^(Cover|Thatch|Tile)/.test(type))return 'cover';
  if(part.unit_id==='roof-trim'||/^(RoofCap|Verge|RakeTrim)/.test(type))return 'trim';
  if(/^(Rafter|EaveSeat)/.test(type))return 'rafters';
  if(/^(Roof|RidgePost)/.test(type))return 'roof-frame';
  return 'frame';
 }
 layers[def.id]={isAssembly,sameCamera:stem==='cover-one'||stem.startsWith('study-'),
  nodes:Object.fromEntries(m.parts.map(p=>[p.glb_node,layer(p)]))};
 if(stem.startsWith('cover-')){
  const roles=Object.values(layers[def.id].nodes);
  for(const [role,count] of [['deck',2],['cover',2],['trim',3]])if(roles.filter(r=>r===role).length!==count)
   throw Error('Wave 15 '+role+' split changed: '+stem);
 }
}
const singles=Object.fromEntries(definitions.map(d=>[d.glb.split('/').at(-1).replace('.glb',''),d]));
const registered=definitions.slice(0,10);
const catalog={schema_version,unit,frame,basis,baseline_commit,definitions};
const workshopCatalog={...catalog,definitions:registered};
await mkdir(dir,{recursive:true});
for (const [name,value] of [['catalog',catalog],['workshop-catalog',workshopCatalog],['layers',layers]]) {
 await writeFile(`${dir}/${name}.json`,JSON.stringify(value,null,2)+'\n');
}

async function example(name, uses, src=workshopCatalog){
 const instances=uses.map(([stem,xyz=[0,0,0],yaw=0],idx)=>({
   id:'Roof'+String(idx+1).padStart(2,'0'),definition_id:singles[stem].id,revision:singles[stem].revision,
   pose:null,translation_m:xyz,yaw_quarters:yaw,
 }));
 await writeFile(`${dir}/${name}.json`,await saveAssembly(src,{
   schema_version:2,unit,frame,basis,catalog_commit:baseline_commit,connections:[],instances,
 }));
}
await example('exhibit',[['cover-one']],catalog);
for (const variant of ['one','two','slope']) {
 const suff=variant==='two'?'-two':'', center=suff?1.05:0;
 const roofZ=6.72, pos=[0,center,roofZ];
 const deck=[['deck-slide'+suff,pos],['deck-slide'+suff,pos,2]];
 const outer=[
  ['boards-slide'+suff,pos],['boards-slide'+suff,pos,2],['ridge-cap'+suff,pos],
  ['rake-trim',[0,-1.2235,roofZ]],['rake-trim',[0,suff?3.3235:1.2235,roofZ]],
 ];
 await example('example-'+variant,[['cover-'+variant]]);
 await example('deck-'+variant,deck);
 await example('finish-'+variant,outer);
 await example('roof-'+variant,[...deck,...outer]);
}
