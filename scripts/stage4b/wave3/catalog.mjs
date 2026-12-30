import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {poseDocument} from '../../../assembly/stage4b-wave3/poses.mjs';
const a='assembly/stage4b-wave3/',c='cad/stage4b/west-gate-wave3/',b='blender/stage4b/wave3/';
const read=p=>readFile(p);
const json=async p=>JSON.parse(await read(p));
const pretty=x=>JSON.stringify(x,null,2)+'\n';
const hash=async p=>createHash('sha256').update(await read(p)).digest('hex');
const write=process.argv[2]==='--generate';
if(!write&&process.argv[2]!=='--check')throw Error('use --generate or --check');
async function out(p,s){
 if(write)await writeFile(p,s);
 else if(await readFile(p,'utf8')!==s)throw Error('nonreproducible D2 manifest '+p);
}
const d=await json(a+'design.json'), prev=await json('assembly/stage4b-wave2/catalog.json');
const d1=await json('assembly/stage4b-wave2/design.json'),left=await json('assembly/stage4b/example.json');
const port=(point_m,z,type)=>({point_m,outward:[0,0,z],type:'west-gate-d2-'+type});
const ports={
 'YAM-WEST-FOOT':{bottom:port([0,0,-.15],-1,'base'),top:port([0,0,0],1,'foot')},
 'YAM-WEST-BASE':{top:port([0,0,0],1,'base')},
 'YAM-WEST-LINTEL':{'L-seat':port([-2.3,0,0],-1,'lintel'),'R-seat':port([2.3,0,0],-1,'lintel')},
};
const definitions=prev.definitions.map(p=>p.id==='YAM-WEST-POST'?{...p,ports:{
 ...p.ports,'d2-bottom':port([0,0,0],-1,'foot'),'d2-top':port([0,0,3],1,'lintel'),
}}:p);
const paths=[a+'catalog.json',a+'design.json',a+'poses.mjs',a+'example.json'];
for(const [id,p] of Object.entries(d.parts)){
 const glb=c+p.stem+'.glb',manifest=c+p.stem+'.manifest.json',glb_sha256=await hash(glb);
 const files={};
 for(const [k,f] of Object.entries({glb,cad:c+p.stem+'.FCStd',step:c+p.stem+'.step',blender:b+p.stem+'.blend'})){
  files[k]={path:f.split('/').at(-1),repository_path:f,sha256:await hash(f)};
  paths.push(f);
 }
 const def={id,upstream_id:id,revision:'D2',pose:null,subset:null,basis:'D',eligibility:'reference_only',label:p.label,nodes:[p.node],ports:ports[id],manifest,glb,glb_sha256};
 definitions.push(def);
 await out(manifest,pretty({schema_version:1,assembly_id:id,revision:'D2',basis:'D',cad_eligibility:'reference_only',
  unit:'m',frame:d.frame,material:p.material,ports:def.ports,files,parts:[{glb_node:p.node,bounds_m:p.bounds_mm.map(v=>v/1000)}]}));
 paths.push(manifest);
}
const catalog={schema_version:1,unit:'m',frame:d.frame,basis:'D',baseline_commit:d.baseline,definitions,
 limits:{model:'D2_REFERENCE_ONLY',historical:'UNKNOWN',continuous_mechanical_certification:'UNKNOWN',load:'NOT_TESTED'}};
await out(a+'catalog.json',pretty(catalog));
await out(a+'example.json',await poseDocument(catalog,d,{d1,left},'closed'));
await out('docs/stage4b/wave3-SHA256SUMS',(await Promise.all(paths.sort().map(async p=>(await hash(p))+'  '+p))).join('\n')+'\n');
console.log('D2 catalog and reference model assets checked');
