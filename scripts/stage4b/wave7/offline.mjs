// Build an isolated local-copy viewer from the Pages distribution; never modify dist.
import {cp,mkdir,readFile,writeFile,stat} from 'node:fs/promises';
import {dirname,relative,resolve,sep} from 'node:path';
const [depsArg,outArg,mode]=process.argv.slice(2);
if(!depsArg||!outArg||process.argv.length>5||(mode&&mode!=='--wave8')) throw Error('usage: node scripts/stage4b/wave7/offline.mjs <three@0.180.0 directory> <new output directory> [--wave8]');
const deps=resolve(depsArg),out=resolve(outArg),dist=resolve('dist');
if(out===dist||out.startsWith(dist+sep)||out===deps||out.startsWith(deps+sep))throw Error('output must be separate from dist and dependencies');
const version=JSON.parse(await readFile(resolve(deps,'package.json'),'utf8'));
if(version.name!=='three'||version.version!=='0.180.0')throw Error('require local three@0.180.0');
const entry=['stage4a/workshop','stage4b/wave2/exhibit','stage4b/wave7/exhibit'];
if(mode==='--wave8')entry.push('stage4b/wave8/exhibit');
const d1OnlineOnlyLinks=/ · <a (?:id="open-wave2-workshop" )?href="(?:\.\.\/workshop\/|\.\.\/\.\.\/exhibit\/|\.\.\/\.\.\/wave3\/exhibit\/)">[^<]*<\/a>/g;
for(const p of entry) await stat(resolve(dist,p,'index.html'));
await mkdir(out); // fail if it exists, including symlinks; no overwriting originals
for(const p of ['assembly','cad',...entry])await cp(resolve(dist,p),resolve(out,p),{recursive:true,errorOnExist:true,force:false,filter: x=>x!==resolve(dist,'cad/index.html')});
const vendor=resolve(out,'vendor/three');
await mkdir(vendor,{recursive:true});
for(const p of ['build','examples/jsm','LICENSE','package.json'])await cp(resolve(deps,p),resolve(vendor,p),{recursive:true,errorOnExist:true,force:false});
for(const page of entry){
  const path=resolve(out,page,'index.html'),prefix=relative(dirname(path),vendor).split(sep).join('/')+'/';
  const input=await readFile(path,'utf8');
  const cdn='https://cdn.jsdelivr.net/npm/three@0.180.0/';
  if(input.split(cdn).length!==3)throw Error('unexpected Three.js import map: '+page);
  let html=input.replaceAll(cdn,prefix);
  if(page==='stage4b/wave2/exhibit')html=html.replace(d1OnlineOnlyLinks,'');
  await writeFile(path,html);
}
await writeFile(resolve(out,'index.html'),`<!doctype html><html lang="ja"><meta charset="utf-8"><title>西木戸口・オフライン比較</title><main><h1>西木戸口・オフライン比較（試作D）</h1><p>史実寸法・現地配置の認定ではありません。</p><ul>${mode==='--wave8'?'<li><a id="west-gate-wave8" href="stage4b/wave8/exhibit/">柱脚・整地・通路の比較</a></li>':''}<li><a id="west-gate-wave7" href="stage4b/wave7/exhibit/">4,200／4,600 mm比較展示</a></li><li><a href="stage4a/workshop/">通常工房</a></li><li><a href="stage4b/wave2/exhibit/">既存D1展示</a></li></ul></main></html>\n`,{flag:'wx'});
console.log(out);
