// Preserve Stage 3-C source geometry bytes. Flatten only rigid transforms at fixed poses.
import {createHash} from 'node:crypto';
import {inspectGlb} from '../../../assembly/stage4a/glb-scene.mjs';
import {mounted,presets,gateId} from '../../../assembly/stage4b-wave5/poses.mjs';
export const glbSource='cad/stage3c/generated/assembly.glb';
export const originalSha='0045617718260c8917da1af5f4dd8fea5b0d835ad7bca76fc6f7bb0d77a9706f';
export const sha=b=>createHash('sha256').update(b).digest('hex');
const resultDir='stage4b/wave5/models/';
const labels={unlocked:'閂機構・閉鎖解除',partial:'閂機構・挿入途中 70 mm',locked:'閂機構・固定 140 mm',open:'閂機構・解除開放 90°',bolt:'閂本体',guides:'左右の案内',receiver:'受け',stop:'戸当たり',exploded:'分解表示（説明用）'};
const selections={bolt:['GATE_Bolt'],guides:['GATE_BoltGuide_Left','GATE_BoltGuide_Right'],receiver:['GATE_BoltReceiver'],stop:['GATE_Doorstop']};
const offsets={GATE_Bolt:[0,.40,.48],GATE_BoltGuide_Left:[-.18,.27,.29],GATE_BoltGuide_Right:[.16,.27,.29],GATE_BoltReceiver:[.40,.10,.26],GATE_Doorstop:[.37,-.14,-.32]};
const expect=(b,m)=>{if(!b)throw Error(m)};
const bounds=(pts)=>[...Array.from({length:3},(_,k)=>Math.min(...pts.map(p=>p[k]))),...Array.from({length:3},(_,k)=>Math.max(...pts.map(p=>p[k])))];

function encode(j,bin){
 const body=Buffer.from(JSON.stringify(j));
 const padding=(4-body.length%4)%4;
 const head=Buffer.alloc(20);
 head.writeUInt32LE(0x46546c67);head.writeUInt32LE(2,4);
 head.writeUInt32LE(head.length+body.length+padding+bin.length,8);
 head.writeUInt32LE(body.length+padding,12);
 head.writeUInt32LE(0x4e4f534a,16);
 return Buffer.concat([head,body,Buffer.alloc(padding,32),bin]);
}

export function deriveModels(input,sourceSpec,wave4,base){
 expect(sha(input)===originalSha,'固定GLBのSHA-256不一致');
 const n=input.readUInt32LE(12), raw=JSON.parse(input.subarray(20,20+n).toString('utf8'));
 expect(input.readUInt32LE(0)===0x46546c67&&input.readUInt32LE(8)===input.length&&
   input.readUInt32LE(20+n+4)===0x004e4942,'GLB framing');
 const buffer=input.subarray(20+n);
 const byName=new Map(raw.nodes.map((x,i)=>[x.name,i]));
 expect(byName.size===raw.nodes.length,'GLB names');
 const pivot=raw.nodes[byName.get('GatePivot')],slide=raw.nodes[byName.get('BoltSlide')];
 const bolt=sourceSpec.bolt.id;
 expect(sourceSpec.part_id==='GATE-LOCK-01'&&sourceSpec.unit==='m'&&sourceSpec.up==='Z'&&
 sourceSpec.bolt.lock_m===.14&&JSON.stringify(sourceSpec.bolt.axis)==='[1,0,0]'&&
 sourceSpec.pivot_m.every((v,k)=>Math.abs(v-[pivot.translation[0],-pivot.translation[2],pivot.translation[1]][k])<=1e-6)&&
 slide.children?.length===1&&slide.children[0]===byName.get(bolt),'source articulation drift');
 const moving=new Set([...pivot.children.filter(i=>raw.nodes[i]!==slide),...slide.children]);
 const roots=raw.scenes[raw.scene].nodes;
 expect(roots.includes(byName.get('GatePivot'))&&moving.size===9,'source hierarchy drift');
 const portSource=wave4.definitions.find(d=>d.id==='GATE-SIMPLE-01');
 const models=[];
 for(const key of presets){
  const revision='stage3c-D-'+key, [angle,travel]=mounted[key]??mounted.unlocked;
  const chosen=raw.nodes.filter(x=>Object.hasOwn(x,'mesh')&&(!selections[key]||selections[key].includes(x.name)));
  expect(chosen.length===(selections[key]?.length??23),'source part count');
  const parts=[];
  const nodes=chosen.map(node=>{
   expect(!node.matrix&&!node.rotation&&!node.scale&&!node.translation&&!node.children,'unexpected leaf transform');
   const dynamic=moving.has(byName.get(node.name));
   expect(node.extras?.movement===(node.name===bolt?'bolt':dynamic?'door':'fixed'),'source movement mismatch');
   const add=key==='exploded'?(offsets[node.name]??[0,0,0]):[0,0,0];
   const origin=dynamic?pivot.translation:[0,0,0];
   const translation=origin.map((v,k)=>v+add[k]+(node.name===bolt&&k===0?travel:0));
   const open=dynamic&&angle===90;
   const mapped=[];
   for(const prim of raw.meshes[node.mesh].primitives){
    const {min,max}=raw.accessors[prim.attributes.POSITION];
    expect(min?.length===3&&max?.length===3,'POSITION bounds missing');
    for(const x of [min[0],max[0]])for(const y of [min[1],max[1]])for(const z of [min[2],max[2]]){
     const [gx,gy,gz]=open?[z,y,-x]:[x,y,z];
     mapped.push([gx+translation[0],-(gz+translation[2]),gy+translation[1]]);
    }
   }
   parts.push({glb_node:node.name,bounds_m:bounds(mapped)});
   return {name:node.name,mesh:node.mesh,translation,...(open?{rotation:[0,Math.SQRT1_2,0,Math.SQRT1_2]}:{}),
    extras:{assembly_revision:revision,basis:'D',cad_eligibility:'reference_only',movement:node.extras.movement}};
  });
  const j={...raw,scenes:[{nodes:nodes.map((_,i)=>i)}],scene:0,nodes};
  delete j.animations;
  const bytes=encode(j,buffer);
  inspectGlb(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));
  const digest=sha(bytes), file=key+'.glb';
  const manifest={schema_version:1,assembly_id:'GATE-LOCK-01',revision,basis:'D',cad_eligibility:'reference_only',
    source_glb_sha256:originalSha,observation_only:!Object.hasOwn(mounted,key),files:{glb:{path:file,sha256:digest}},parts};
  const definition={id:gateId(key),upstream_id:'GATE-LOCK-01',revision,pose:null,subset:null,basis:'D',
    eligibility:'reference_only',manifest:resultDir+key+'.json',glb:resultDir+file,glb_sha256:digest,
    nodes:parts.map(p=>p.glb_node),ports:Object.hasOwn(mounted,key)?structuredClone(portSource.ports):{},
    label:labels[key]};
  models.push({key,bytes,definition,manifest});
 }
 const catalog={schema_version:1,unit:'m',frame:'right-handed-Z-up',baseline_commit:base,
  definitions:[structuredClone(wave4.definitions.find(d=>d.id==='PAL-U01')),structuredClone(portSource),...models.map(m=>m.definition)],
  limits:{historical:'UNKNOWN',physical_strength:'NOT_TESTED',continuous_motion:'UNKNOWN',connection:'ANCHOR_ALIGNMENT_ONLY'}};
 return {models,catalog};
}
