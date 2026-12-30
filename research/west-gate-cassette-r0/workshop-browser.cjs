const {chromium,webkit}=require('../yama-work/repo/node_modules/playwright'), {resolve,sep}=require('node:path'), {readFile}=require('node:fs/promises'),assert=require('node:assert/strict'),{createServer}=require('node:http');
const runtime=resolve('../yama-work/run-browser'), three=resolve('../yama-work/repo/node_modules/three');const dirs={candidate:resolve('workshop-dist'),prior:resolve('../gate2-work/workshop/test-repo/dist')};
const mime={html:'text/html',mjs:'text/javascript',js:'text/javascript',json:'application/json',css:'text/css',svg:'image/svg+xml',glb:'model/gltf-binary'};
const id='WG-SVC-CASSETTE-4200-ASSEMBLY';
const srv=createServer(async (req,res)=>{try{
 let path=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
 let key=path.split('/')[1],root=dirs[key];
 let f=resolve(root,'.'+path.slice(key.length+1)+(path.endsWith('/')?'index.html':''));
 if(!f.startsWith(root+sep))throw Error('path');
 res.writeHead(200,{'Content-Type':mime[f.split('.').at(-1)]??'application/octet-stream'});res.end(await readFile(f));
 }catch(e){res.end('Unavailable')}});
const ready=p=>p.waitForFunction(()=>document.getElementById('status')?.dataset.state==='ready',undefined,{timeout:12000});
const save=async p=>{await p.locator('#save').click();await ready(p);return JSON.parse(await p.locator('#json').inputValue())};
const load=async(p,a)=>{await p.locator('#json').fill(JSON.stringify(a));await p.locator('#load').click();await ready(p)};
(async()=>{await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));const base='http://127.0.0.1:'+srv.address().port;
try{
for(const [engine,api] of [['chromium',chromium],['webkit',webkit]]) {
const b=await api.launch({executablePath:engine==='chromium'?runtime+'/chromium':runtime+'/webkit-2336/pw_run.sh',
 args:engine==='chromium'?['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]});
try{
for(const width of [1280,390]){
 const p=await b.newPage({viewport:{width,height:960}});
 await p.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',r=>{
 const f=resolve(three,r.request().url().split('/three@0.180.0/')[1]);
 return f.startsWith(three+sep)?r.fulfill({path:f,contentType:'text/javascript'}):r.abort();
 });
 p.on('pageerror',e=>console.error('page-error',String(e)));
 const waitReady=async()=>{try{await ready(p)}catch(err){throw Error(await p.locator('#status').textContent()+' '+String(err))}};
 await p.goto(base+'/prior/stage4a/workshop/');await waitReady();
 await p.locator('#definition').selectOption('WG-P2-4200-ASSEMBLY');await p.locator('#add').click();await waitReady();const old=await save(p);
 await p.goto(base+'/candidate/stage4a/workshop/');await waitReady();
 await load(p,old);const after=await save(p);
 assert.deepEqual(after.instances,old.instances);
 await p.locator('#definition').selectOption(id);await p.locator('#add').click();await waitReady();const fresh=await save(p);
 assert.deepEqual(fresh.instances.slice(0,-1),old.instances);
 assert.equal(fresh.instances.at(-1).definition_id,id);
 assert.equal(fresh.instances.at(-1).revision,'WG-SVC-CASSETTE-R0');
 await load(p,fresh);assert.deepEqual(await save(p),fresh);
 await p.locator('#fit').click();
 await p.screenshot({path:'out/workshop-'+engine+'-'+width+'.png',fullPage:true,timeout:20000});
 console.log(JSON.stringify({engine,width,priorRev5Import:true,newDefinitionAdd:true,v2Roundtrip:true,preservedOldInstances:old.instances.length}));
 await p.close()
 }
}finally{await b.close()}
}
}finally{srv.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
