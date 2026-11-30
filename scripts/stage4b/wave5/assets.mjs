// Run as the final Stage 4-B Pages build step.
import {mkdir,readFile,writeFile,cp} from 'node:fs/promises';
import {resolve} from 'node:path';
import {deriveModels,glbSource,sha} from './derive.mjs';
import {poseDocument} from '../../../assembly/stage4b-wave5/poses.mjs';

export async function writeWave5Assets(out='dist'){
 const json=async p=>JSON.parse(await readFile(p,'utf8'));
 const root='assembly/stage4b-wave5';
 const layout=await json(root+'/layout.json');
 const wave4=await json('assembly/stage4b-wave4/catalog.json');
 const {catalog,models}=deriveModels(await readFile(glbSource),await json('cad/stage3c/spec.json'),wave4,layout.catalog_commit);
 const paths=[];
 async function put(path,content){
  const dest=resolve(out,path);
  await mkdir(dest.slice(0,dest.lastIndexOf('/')),{recursive:true});
  await writeFile(dest,content);paths.push(path)
 }
 const j=(x)=>JSON.stringify(x,null,2)+'\n';
 await put(root+'/catalog.json',j(catalog));
 await put(root+'/layout.json',j(layout));
 await put(root+'/example.json',await poseDocument(catalog,layout,'unlocked'));
 await put(root+'/poses.mjs',await readFile(root+'/poses.mjs'));
 for(const m of models){
  await put(m.definition.glb,m.bytes);
  await put(m.definition.manifest,j(m.manifest));
 }
 for(const p of ['native-bolt.svg','native-doorstop.svg','native-positions.svg','native-positions-locked.svg']){
  await put('stage4b/wave5/drawings/'+p,await readFile('cad/stage3c/generated/'+p));
 }
 return Object.fromEntries(await Promise.all(paths.map(async p=>[p,sha(await readFile(resolve(out,p)))])));
}
