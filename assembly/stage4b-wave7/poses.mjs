import {rotate,saveAssembly} from '../stage4a/contract.mjs';
import {modelPose as modelD1} from '../stage4b-wave2/poses.mjs';
import {westGateD1, leftLeaf} from './layout.mjs';

export const poses = Object.freeze({
  closed:'4,200 mm 閉鎖',left:'4,200 mm 左90°',right:'4,200 mm 右90°',both:'4,200 mm 両90°',
  'd1-closed':'D1 4,600 mm 閉鎖','d1-left':'D1 左90°','d1-right':'D1 右90°','d1-both':'D1 両90°',
  board:'調整板',rail:'横桟',lintel:'上部横架材',
});
export const ids = Object.freeze({board:'YAM-WEST-BOARD-4200',rail:'YAM-WEST-RAIL-4200',lintel:'YAM-WEST-LINTEL-4200'});
const conn=(a,p,b,q)=>({a:{instance_id:a,port:p},b:{instance_id:b,port:q}});
const instance=(id,definition_id,revision,xyz,q=0)=>({id,definition_id,revision,pose:null,translation_m:xyz.map(n=>n/1000),yaw_quarters:q});
const mm=i=>i.translation_m.map(v=>Math.round(v*1000));

export function modelPose(catalog,key) {
  if(!Object.hasOwn(poses,key))throw Error('unknown fixed comparison pose');
  if(Object.hasOwn(ids,key))return {...modelD1(catalog,westGateD1,leftLeaf,'closed'),instances:[instance('P01',ids[key],'D4200',[0,0,0])],connections:[]};
  if(key.startsWith('d1-'))return modelD1(catalog,westGateD1,leftLeaf,key.slice(3));
  const baseline=modelD1(catalog,westGateD1,leftLeaf,'closed');
  const instances=[];
  for(const s of ['L','R']){
    const left=s==='L',sign=left?-1:1,pivot=[sign*1800,200,0];
    const q=key===(left?'left':'right')||key==='both'?(left?1:3):0;
    for(const p of baseline.instances.filter(p=>p.id.startsWith(s+'-'))){
      const isBoard=p.id===s+'-B06', isRail=/^[LR]-R0[12]$/.test(p.id);
      const isLeaf=isBoard||isRail||/^[LR]-B0[1-5]$/.test(p.id);
      const pivotPin=p.id.startsWith(s+'-pin-');
      const xyz=mm(p);xyz[0]-=sign*200;
      // The right-hand parts remain rigid (no mirror/scale); shorten at the seam-facing end.
      if(!left&&(isBoard||isRail))xyz[0]+=200;
      const at=isLeaf?rotate(xyz.map((x,k)=>x-pivot[k]),q).map((x,k)=>x+pivot[k]):xyz;
      instances.push(instance(p.id,isBoard?ids.board:isRail?ids.rail:p.definition_id,
        isBoard||isRail?'D4200':p.revision,at,(p.yaw_quarters+(isLeaf||pivotPin?q:0))%4));
    }
    instances.push(instance(s+'-foot','YAM-WEST-FOOT','D2',[sign*2100,200,0]),
      instance(s+'-base','YAM-WEST-BASE','D2',[sign*2100,200,-150]));
    baseline.connections.push(conn(s+'-base','top',s+'-foot','bottom'),
      conn(s+'-foot','top',s+'-post','d2-bottom'),
      conn(s+'-post','d2-top','lintel',s+'-seat'));
  }
  instances.push(instance('lintel',ids.lintel,'D4200',[0,200,3000]));
  return {...baseline,instances};
}
export function poseDocument(catalog,key){return saveAssembly(catalog,modelPose(catalog,key));}
