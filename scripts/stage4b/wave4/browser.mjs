import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {screenshotCoverage} from '../png.mjs';

const out=resolve(process.env.STAGE4B_WAVE4_OUT),engine=process.env.STAGE4B_WAVE4_ENGINE;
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
const endpoint=(instance_id,port)=>JSON.stringify({instance_id,port});
const ready=page=>page.locator('#status[data-state="ready"]').waitFor({timeout:20000});
const counts=async(page,n,m,c)=>{
 await ready(page);
 await page.waitForFunction(([n,m,c])=>document.querySelector('#summary').textContent.includes(`配置数：${n} / メッシュ数：${m} / 接続数：${c}`),[n,m,c]);
};
async function go(page,id,url){
 await Promise.all([page.waitForURL(url),page.locator('#'+id).press('Enter')]);
}
async function preset(page,key){
 const b=page.locator(`button[data-preset="${key}"]`);
 await b.press('Enter');await ready(page);
 assert.equal(await b.getAttribute('aria-pressed'),'true');
}
async function saved(page){
 await page.locator('#save').press('Enter');await ready(page);
 return JSON.parse(await page.locator('#json').inputValue());
}
let browser;
try{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const home='http://127.0.0.1:'+server.address().port+prefix;
 const exhibit=home+'stage4b/wave4/exhibit/',workshop=home+'stage4b/wave4/workshop/';
 const localBinary=process.env.LOCAL_BROWSER_EXECUTABLE;
 if(localBinary&&process.env.EXPECTED_HEAD)throw Error('local browser override is forbidden for official runs');
 meta.binary=localBinary??mod[engine].executablePath();
 browser=await mod[engine].launch({...localBinary&&{executablePath:localBinary},...(engine==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']}:{} )});
 meta.browser=browser.version();
 for(const width of [390,1280])for(const reducedMotion of ['reduce','no-preference']){
  const context=await browser.newContext({viewport:{width,height:870},reducedMotion});
  try{
   await context.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',route=>{
    const f=resolve(three,new URL(route.request().url()).pathname.split('/three@0.180.0/')[1]??'');
    return f.startsWith(three+sep)?route.fulfill({path:f,contentType:'text/javascript'}):route.abort();
   });
   const page=await context.newPage();page.setDefaultTimeout(25000);
   const row={width,reducedMotion,checks:[],errors:[],images:{}};rows.push(row);
   const check=s=>row.checks.push(s);
   page.on('pageerror',e=>row.errors.push(e.message));
   page.on('response',r=>{if(!r.ok()&&/\/(cad|assembly)\//.test(r.url()))row.errors.push('HTTP '+r.status()+' '+r.url());});
   await page.goto(home,{waitUntil:'domcontentloaded'});
   await go(page,'wooden-defence-wave4',exhibit);await counts(page,3,21,2);check('gallery route and 21 meshes');
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
   assert.equal(await page.locator('#save').isVisible(),false);check('read-only view and no horizontal overflow');
   const representative=width===1280&&reducedMotion==='no-preference';
   const imgs=[];
   for(const key of ['closed','half','open']){
    await preset(page,key);await counts(page,3,21,2);
    const file=representative?`exhibit-${key}.png`:null;
    const png=await page.locator('#viewport canvas').screenshot(file?{path:resolve(out,file)}:{});
    const pix=screenshotCoverage(png),sha=hash(png);
    assert(pix.ratio>.01&&pix.ratio<.9,JSON.stringify(pix));assert(!imgs.includes(sha),'identical pose images');imgs.push(sha);row.images[key]={file,sha,...pix};
    check('visible '+key+' pose');
   }
   if(representative)await page.screenshot({path:resolve(out,'exhibit-desktop.png'),fullPage:true});
   for(const key of ['fence','gate']){
    await preset(page,key);await counts(page,1,7,0);
    const href=await page.locator('#'+key+'-drawing').getAttribute('href');
    const u=new URL(href,page.url());
    const r=await context.request.get(u.href);assert.equal(r.status(),200);assert.match(r.headers()['content-type'],/image\/svg/);
    const pinned=key==='fence'?'cad/stage2c/generated/B0/drawing.svg':'cad/stage3a/generated/B0/drawing.svg';
    assert.equal(hash(await r.body()),hash(readFileSync(pinned)));check('single '+key+' and fixed drawing');
   }
   await preset(page,'open');
   await go(page,'open-wave2-workshop',workshop+'?pose=open');await counts(page,3,21,2);
   assert.equal((await saved(page)).instances.find(i=>i.id==='G01').pose,'B2');check('pose handoff and save');
   await preset(page,'closed');await counts(page,3,21,2);
   await page.locator('#definition').selectOption('PAL-U01');
   await page.locator('#add').press('Enter');await counts(page,4,28,2);
   const moving=await page.locator('#instance').inputValue();
   assert.notEqual(moving,'F02');
   await page.locator('#port-a').selectOption(endpoint('F02','right'));
   await page.locator('#port-b').selectOption(endpoint(moving,'left'));
   await page.locator('#align').press('Enter');await counts(page,4,28,3);
   const a=await saved(page);
   assert.deepEqual(a.instances.find(i=>i.id===moving).translation_m,[8.475,0,0]);
   check('manual add and connect independently placed fence');
   if(representative)await page.screenshot({path:resolve(out,'workshop-desktop.png'),fullPage:true});
   const bad=structuredClone(a);bad.instances.find(i=>i.id===moving).translation_m[0]-=.001;
   await page.locator('#json').fill(JSON.stringify(bad));await page.locator('#load').press('Enter');
   await page.locator('#status[data-state="error"]').waitFor();
   assert.deepEqual(await saved(page),a);check('1 mm negative import refuses and preserves last model');
   await page.locator('#example').press('Enter');await counts(page,3,21,2);
   await page.locator('#json').fill(JSON.stringify(a));await page.locator('#load').press('Enter');await counts(page,4,28,3);
   assert.deepEqual(await saved(page),a);check('save/reload roundtrip');
   await go(page,'open-wave4-exhibit',exhibit);await counts(page,3,21,2);check('gallery return');
   assert.deepEqual(row.errors,[]);
   console.log(engine,width,reducedMotion,row.checks.length,'PASS');
  }finally{await context.close();}
 }
}finally{
 writeFileSync(resolve(out,'browser-results.json'),JSON.stringify(meta,null,2)+'\n');
 if(browser)await browser.close();server.close();
}
