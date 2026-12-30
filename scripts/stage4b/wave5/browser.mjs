import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {screenshotCoverage} from '../png.mjs';

const out=resolve(process.env.STAGE4B_WAVE5_OUT),engine=process.env.STAGE4B_WAVE5_ENGINE;
const three=resolve(process.env.THREE_ROOT),root=resolve('dist'),prefix='/castle-3d-parts/';
const mod=await import(pathToFileURL(resolve(process.env.PW_MODULE)));
assert(['chromium','webkit'].includes(engine));
mkdirSync(out,{recursive:true});
const rows=[],meta={rows,engine,head:execFileSync('git',['rev-parse','HEAD']).toString().trim(),
 tree:execFileSync('git',['rev-parse','HEAD^{tree}']).toString().trim(),
 playwright:JSON.parse(readFileSync(resolve(process.env.PW_MODULE,'../package.json'))).version};
if(process.env.EXPECTED_HEAD)assert.equal(meta.head,process.env.EXPECTED_HEAD);
const mime={'.html':'text/html','.mjs':'text/javascript','.js':'text/javascript','.css':'text/css','.json':'application/json','.glb':'model/gltf-binary','.svg':'image/svg+xml'};
const server=createServer((req,res)=>{
 try{
  const url=decodeURIComponent(new URL(req.url,'http://local').pathname);
  if(!url.startsWith(prefix))throw Error('prefix');
  let n=url.slice(prefix.length);
  if(!n||n.endsWith('/'))n+='index.html';
  const f=resolve(root,n);
  if(!f.startsWith(root+sep))throw Error('path');
  const data=readFileSync(f);res.writeHead(200,{'Content-Type':mime[extname(f)]??'application/octet-stream'});res.end(data);
 }catch{res.writeHead(404);res.end('missing');}
});
const hash=b=>createHash('sha256').update(b).digest('hex');
const ready=page=>page.locator('#status[data-state="ready"]').waitFor({timeout:20000});
const catalog=JSON.parse(readFileSync(resolve(root,'assembly/stage4b-wave5/catalog.json')));
const prior=JSON.parse(readFileSync(resolve(root,'assembly/stage4b-wave4/catalog.json')));
const priorLayout=JSON.parse(readFileSync(resolve(root,'assembly/stage4b-wave4/layout.json')));
const priorClosed=readFileSync(resolve(root,'assembly/stage4b-wave4/example.json'),'utf8');
const priorPose=await import(pathToFileURL(resolve(root,'assembly/stage4b-wave4/poses.mjs')));
const priorOpen=await priorPose.poseDocument(prior,priorLayout,'open');
const nextPose=await import(pathToFileURL(resolve(root,'assembly/stage4b-wave5/poses.mjs')));
const nextLayout=JSON.parse(readFileSync(resolve(root,'assembly/stage4b-wave5/layout.json')));
const isolated=await nextPose.poseDocument(catalog,nextLayout,'exploded');
const manifest=JSON.parse(readFileSync(resolve(root,'deployment-manifest.json'))).stage4b_wave5_assets;
for(const [file,sha] of Object.entries(manifest))assert.equal(hash(readFileSync(resolve(root,file))),sha,file);
meta.delivery={catalog:manifest['assembly/stage4b-wave5/catalog.json'],assetCount:Object.keys(manifest).length};
const count=async(page,n,m,c)=>{
 await ready(page);
 await page.waitForFunction(([n,m,c])=>document.querySelector('#summary').textContent.includes(`配置数：${n} / メッシュ数：${m} / 接続数：${c}`),[n,m,c]);
};
const click=(page,id)=>page.locator('#'+id).click();
const button=(page,key)=>page.locator(`[data-lock-pose="${key}"]`);
const state=async(page,key)=>{
 await ready(page);
 assert.equal(await button(page,key).getAttribute('aria-pressed'),'true');
};
const pose=async(page,key)=>{await button(page,key).click();await state(page,key)};
const rejected=async(page,action,pattern,key)=>{
 await action();
 const node=page.locator('#status[data-state="error"]');
 await node.waitFor();assert.match(await node.textContent(),pattern);
 if(key)assert.equal(await button(page,key).getAttribute('aria-pressed'),'true');
};
const link=async(page,id,url)=>{
 await Promise.all([page.waitForURL(url),click(page,id)]);
};
const save=async page=>{await click(page,'save');await ready(page);return JSON.parse(await page.locator('#json').inputValue())};
const load=async(page,doc)=>{await page.locator('#json').fill(typeof doc==='string'?doc:JSON.stringify(doc));await click(page,'load')};
const gate=a=>a.instances.find(x=>x.id==='G01');
const placement=({instances,connections})=>({instances:instances.map(({id,translation_m,yaw_quarters})=>({id,translation_m,yaw_quarters})),connections});
assert.equal(catalog.definitions.find(x=>x.id==='GATE-LOCK-01-UNLOCKED').nodes.length,23);

let browser;
try{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const home='http://127.0.0.1:'+server.address().port+prefix;
 const exhibit=home+'stage4b/wave5/exhibit/',workshop=home+'stage4b/wave5/workshop/';
 const localBinary=process.env.LOCAL_BROWSER_EXECUTABLE;
 if(localBinary&&process.env.EXPECTED_HEAD)throw Error('local browser override forbidden for official runs');
 meta.binary=localBinary??mod[engine].executablePath();
 browser=await mod[engine].launch({...localBinary&&{executablePath:localBinary},...(engine==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']}:{} )});
 meta.browser=browser.version();
 for(const width of [390,1280])for(const reducedMotion of ['reduce','no-preference']){
  const context=await browser.newContext({viewport:{width,height:870},reducedMotion});
  const row={width,reducedMotion,checks:[],errors:[],images:{}};rows.push(row);
  let page;
  try{
   await context.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',route=>{
    const f=resolve(three,new URL(route.request().url()).pathname.split('/three@0.180.0/')[1]??'');
    return f.startsWith(three+sep)?route.fulfill({path:f,contentType:'text/javascript'}):route.abort();
   });
   page=await context.newPage();page.setDefaultTimeout(25000);
   const check=s=>row.checks.push(s);
   page.on('pageerror',e=>row.errors.push(e.message));
   page.on('response',r=>{if(!r.ok()&&/\/(cad|assembly|models|drawings)\//.test(r.url()))row.errors.push('HTTP '+r.status()+' '+r.url());});
   await page.goto(home,{waitUntil:'domcontentloaded'});
   await link(page,'wooden-defence-wave5',exhibit);await count(page,3,37,2);await state(page,'unlocked');
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
   assert.equal(await page.locator('#save').isVisible(),false);check('home and gallery real navigation; no horizontal overflow');
   const fullScreen=async kind=>{
    if(reducedMotion!=='no-preference')return;
    const file=`${engine}-${width}-${kind}-page.png`;
    const png=await page.screenshot({path:resolve(out,file),fullPage:true});
    row.images[kind+'Page']={file,sha:hash(png)};
   };
   const imgs=[];
   const observe=async(key,n,m,c)=>{
    await count(page,n,m,c);
    const name=width===1280&&reducedMotion==='no-preference'?engine+'-'+key+'.png':null;
    const png=await page.locator('#viewport canvas').screenshot(name?{path:resolve(out,name)}:{});
    const pix=screenshotCoverage(png),sha=hash(png);
    assert(pix.woodPixels>250&&pix.ratio>(n===1?.0004:.008)&&pix.ratio<.9,JSON.stringify(pix));
    assert(!imgs.includes(sha),'identical pose images: '+key);imgs.push(sha);
    row.images[key]={file:name,sha,...pix};check('visible '+key);
   };
   await observe('unlocked',3,37,2);
   await pose(page,'partial');await observe('partial',3,37,2);
   await rejected(page,()=>button(page,'open').click(),/完全に解除/,'partial');check('partially inserted → open rejected');
   await pose(page,'locked');await observe('locked',3,37,2);await fullScreen('gallery');
   await rejected(page,()=>button(page,'open').click(),/完全に解除/,'locked');check('locked → open rejected');
   await pose(page,'unlocked');await pose(page,'open');await observe('open',3,37,2);
   for(const key of ['partial','locked'])await rejected(page,()=>button(page,key).click(),/閉鎖してから/,'open');
   check('open → both insertion positions rejected');
   await pose(page,'unlocked');await pose(page,'locked');
   for(const [key,n] of [['bolt',1],['guides',2],['receiver',1],['stop',1],['exploded',23]]){
    await pose(page,key);await observe(key,1,n,0);
    assert.equal(await page.locator('#wave5-lock-state').textContent(),await button(page,'locked').textContent());
   }
   await rejected(page,()=>button(page,'open').click(),/完全に解除/,'exploded');check('isolation never unlocks actual configuration');
   const draw=await page.locator('#wave5-assembly-drawing').getAttribute('href');
   const response=await context.request.get(new URL(draw,page.url()).href);assert.equal(response.status(),200);
   assert.match(response.headers()['content-type'],/image\/svg/);
   assert.equal(hash(await response.body()),manifest['stage4b/wave5/drawings/native-assembly.svg']);check('original assembly drawing identity');
   await link(page,'open-wave5-workshop',workshop+'?pose=locked');await count(page,3,37,2);await state(page,'locked');
   const locked=await save(page);
   assert.equal(gate(locked).definition_id,'GATE-LOCK-01-LOCKED');
   await pose(page,'unlocked');await load(page,locked);await count(page,3,37,2);await state(page,'locked');
   await rejected(page,()=>button(page,'open').click(),/完全に解除/,'locked');
   await rejected(page,()=>click(page,'wave5-remove'),/閉鎖・解除/,'locked');
   await rejected(page,()=>load(page,isolated),/分解表示/,'locked');
   assert.deepEqual(await save(page),locked);check('v2 saved state, stable connection and guard after reload; gallery-only forged save rejected');
   await load(page,priorClosed);await count(page,3,21,2);const simple=await save(page);
   assert.equal(gate(simple).definition_id,'GATE-SIMPLE-01');
   await rejected(page,()=>load(page,priorOpen),/第4便の閉鎖/);
   assert.deepEqual(await save(page),simple);check('actual prior closed v2 import and valid prior open rejection');
   await click(page,'wave5-install');await count(page,3,37,2);await state(page,'unlocked');
   const installed=await save(page);assert.equal(gate(installed).definition_id,'GATE-LOCK-01-UNLOCKED');
   assert.deepEqual(placement(installed),placement(simple));await fullScreen('workshop');
   await click(page,'wave5-remove');await count(page,3,21,2);assert.deepEqual(await save(page),simple);
   check('workshop installs and removes lock in original attachment positions');
   await link(page,'open-wave5-exhibit',exhibit);await count(page,3,37,2);check('workshop to gallery');
   for(const [url,n,m,c] of [['stage4b/wave4/exhibit/',3,21,2],['stage4b/wave4/workshop/',3,21,2]]){
    const old=await page.goto(home+url);assert.equal(old.status(),200);await count(page,n,m,c);
    assert.equal(await page.locator('[data-lock-pose]').count(),0);check('prior entry unchanged: '+url);
   }
   assert.deepEqual(row.errors,[]);row.result='PASS';
   console.log(engine,width,reducedMotion,row.checks.length,'PASS');
  }catch(e){
   row.result='FAIL';row.errors.push(e.message);
   if(page)await page.screenshot({path:resolve(out,`failure-${engine}-${width}-${reducedMotion}.png`),timeout:3000}).catch(()=>{});
   console.error(engine,width,reducedMotion,e);
  }finally{await context.close();}
 }
 assert.equal(rows.length,4);
 assert(rows.every(x=>x.result==='PASS'),'one or more required browser conditions failed');
}finally{
 writeFileSync(resolve(out,'browser-results.json'),JSON.stringify(meta,null,2)+'\n');
 if(browser)await browser.close();server.close();
}
