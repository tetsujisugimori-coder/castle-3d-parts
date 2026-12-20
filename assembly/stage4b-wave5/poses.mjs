import {loadAssembly,saveAssembly} from '../stage4a/contract.mjs';

export const mounted=Object.freeze({unlocked:Object.freeze([0,0]),partial:Object.freeze([0,.07]),locked:Object.freeze([0,.14]),open:Object.freeze([90,0])});
const viewOnly=['bolt','guides','receiver','stop','exploded'];
export const presets=Object.freeze([...Object.keys(mounted),...viewOnly]);
const prefix='GATE-LOCK-01-';
export const gateId=key=>prefix+key.toUpperCase();
export function gatePreset(id){return presets.find(k=>gateId(k)===id)??null}

function gate(a,id){const i=a.instances.find(i=>i.id===id);if(!i)throw Error('木戸を選択してください');return i}
function resolve(c,key){
 const d=c.definitions.find(x=>x.id===key);
 if(!d)throw Error('不明な部品です');
 return d
}
function replace(c,a,i,id){
 const d=resolve(c,id);Object.assign(i,{definition_id:d.id,revision:d.revision,pose:d.pose});
 return saveAssembly(c,a)
}
async function snapshot(c,a){
 return typeof a==='string'?loadAssembly(c,a):loadAssembly(c,await saveAssembly(c,a))
}

export async function poseDocument(catalog,layout,key){
 if(!presets.includes(key))throw Error('不明な展示姿勢です');
 const a=structuredClone(layout),i=gate(a,'G01');
 if(viewOnly.includes(key)){a.instances=[i];a.connections=[]}
 return replace(catalog,a,i,gateId(key));
}

export async function transitionDocument(catalog,current,key,instanceId='G01'){
 if(!Object.hasOwn(mounted,key))throw Error('工房で使えない姿勢です');
 const a=await snapshot(catalog,current),i=gate(a,instanceId),from=gatePreset(i.definition_id);
 if(!Object.hasOwn(mounted,from))throw Error('取付済みの木戸固定機構を選択してください');
 if(from==='open'&&['partial','locked'].includes(key))throw Error('木戸を閉鎖してから閂を挿入してください');
 if(key==='open'&&['partial','locked'].includes(from))throw Error('閂を完全に解除してから開いてください');
 return replace(catalog,a,i,gateId(key));
}
export async function installLock(catalog,current,instanceId='G01'){
 const a=await snapshot(catalog,current),i=gate(a,instanceId);
 if(i.definition_id!=='GATE-SIMPLE-01'||i.pose!=='B0')throw Error('閉鎖した第4便の簡易木戸を選択してください');
 return replace(catalog,a,i,gateId('unlocked'));
}
export async function removeLock(catalog,current,instanceId='G01'){
 const a=await snapshot(catalog,current),i=gate(a,instanceId);
 if(gatePreset(i.definition_id)!=='unlocked')throw Error('閉鎖・解除状態で簡易木戸に戻せます');
 return replace(catalog,a,i,'GATE-SIMPLE-01');
}

// Verify the old v2 document against its own catalog before conversion.
// Closed Wave4 fence/gate only; still opens in Wave4 with its original digest.
export async function importWave4(catalog,priorCatalog,savedText){
 const a=await loadAssembly(priorCatalog,savedText);
 if(a.instances.some(i=>!['PAL-U01','GATE-SIMPLE-01'].includes(i.definition_id)))
  throw Error('第4便の閉鎖0°と木柵だけを取り込めます');
 delete a.catalog_sha256;
 a.catalog_commit=catalog.baseline_commit;
 return saveAssembly(catalog,a);
}

export async function assertWorkshopDocument(catalog,text){
 const a=await loadAssembly(catalog,text);
 if(a.instances.some(i=>!['PAL-U01','GATE-SIMPLE-01'].includes(i.definition_id)
           &&!Object.hasOwn(mounted,gatePreset(i.definition_id))))
  throw Error('単体観察や分解表示は工房に取り込めません');
 return a;
}
