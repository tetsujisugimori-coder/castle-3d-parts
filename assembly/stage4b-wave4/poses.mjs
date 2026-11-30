// Fixed Stage 3-A pose assets; Stage 2-C wooden palisade stays at revision B0.
import {loadAssembly,placeAtPort,saveAssembly} from '../stage4a/contract.mjs';
export const presets=Object.freeze(['closed','half','open','extension','fence','gate']);
const gates=Object.freeze({closed:'GATE-SIMPLE-01',half:'GATE-SIMPLE-01-B1',open:'GATE-SIMPLE-01-B2'});
export async function poseDocument(catalog,layout,key){
  if(!presets.includes(key))throw Error('不明な組立姿勢');
  const a=structuredClone(layout);
  if(key==='fence'||key==='gate'){
    a.instances=[a.instances.find(i=>i.id===(key==='fence'?'F01':'G01'))];
    a.instances[0].translation_m=[0,0,0];a.connections=[];
  }else if(key==='extension'){
    const fence=a.instances.find(i=>i.id==='F02');
    const next=placeAtPort(catalog,fence,'right',{...fence,id:'F03'},'left');
    a.instances.push(next);
    a.connections.push({a:{instance_id:'F02',port:'right'},b:{instance_id:'F03',port:'left'}});
  }else{
    const gate=a.instances.find(i=>i.id==='G01');
    const definition=catalog.definitions.find(d=>d.id===gates[key]);
    Object.assign(gate,{definition_id:definition.id,revision:definition.revision,pose:definition.pose});
  }
  // Validate the complete result; the storage format is unmodified Stage 4-A v2.
  const result=await saveAssembly(catalog,a);await loadAssembly(catalog,result);return result;
}
