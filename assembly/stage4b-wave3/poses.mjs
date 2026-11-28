import {saveAssembly} from '../stage4a/contract.mjs';
import {modelPose as d1Pose,poses as d1Presets} from '../stage4b-wave2/poses.mjs';

export const poses = Object.freeze({...d1Presets});
export const inspect = Object.freeze({foot:'YAM-WEST-FOOT',base:'YAM-WEST-BASE',lintel:'YAM-WEST-LINTEL'});
const conn=(a,p,b,q)=>({a:{instance_id:a,port:p},b:{instance_id:b,port:q}});
const instance=(id,definition_id,mm)=>({id,definition_id,revision:'D2',pose:null,translation_m:mm.map(x=>x/1000),yaw_quarters:0});
export function modelPose(catalog, design, predecessors, key) {
 const {d1,left}=predecessors;
 if(Object.hasOwn(inspect,key)){
  const a=d1Pose(catalog,d1,left,'closed');
  return {...a,instances:[instance('P01',inspect[key],[0,0,0])],connections:[]};
 }
 const a=d1Pose(catalog,d1,left,key);
 if(design.revision!=='D2')throw Error('unexpected reference design');
 a.instances.push(instance('lintel','YAM-WEST-LINTEL',design.beam_origin_mm));
 for(const [i,s] of ['L','R'].entries()){
  const [x,y,z]=design.post_centres_mm[i];
  const post=a.instances.find(p=>p.id===s+'-post');
  if(post.translation_m.some((v,k)=>v*1000!==[x,y,z][k]))throw Error('D1 post placement mismatch');
  a.instances.push(instance(s+'-foot','YAM-WEST-FOOT',[x,y,z]),
    instance(s+'-base','YAM-WEST-BASE',[x,y,z-150]));
  a.connections.push(conn(s+'-base','top',s+'-foot','bottom'),
   conn(s+'-foot','top',s+'-post','d2-bottom'),
   conn(s+'-post','d2-top','lintel',s+'-seat'));
 }
 return a;
}
export async function poseDocument(catalog,design,predecessors,key){
 return saveAssembly(catalog,modelPose(catalog,design,predecessors,key));
}
