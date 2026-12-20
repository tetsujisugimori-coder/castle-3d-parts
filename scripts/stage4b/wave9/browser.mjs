import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
const out=resolve(process.env.STAGE4A_OUT??'wave9-evidence');
await mkdir(out,{recursive:true});
const root=resolve('dist'),prefix='/castle-3d-parts/';
const assets=resolve(process.env.THREE_ROOT);
const types={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.glb':'model/gltf-binary'};
const server=createServer(async (req,res)=>{
  try{
    const u=new URL(req.url,'http://local').pathname;
    if(!u.startsWith(prefix))throw Error('bad prefix');
    const file=resolve(root,decodeURIComponent(u.slice(prefix.length))+(u.endsWith('/')?'index.html':''));
    if(!file.startsWith(root+sep))throw Error('outside the site');
    res.setHeader('Content-Type',types[extname(file)]??'application/octet-stream');
    res.end(await readFile(file));
  }catch{res.statusCode=404;res.end('not found')}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base='http://127.0.0.1:'+server.address().port+prefix;
const pw=await import(pathToFileURL(resolve(process.env.PW_MODULE)).href);
const ready=p=>p.locator('#status[data-state="ready"]').waitFor({timeout:25000});
const testId='TIMBER-UNDERFLOOR-REFERENCE-D', partId='TIMBER-UNDERFLOOR-POST-D', doubleId='TIMBER-UNDERFLOOR-TWO-BAY-D';
const rows=[];
let status=0;
try{
  for(const engine of process.env.STAGE4A_ENGINE?[process.env.STAGE4A_ENGINE]:['chromium','webkit']){
    let b;
    const executablePath=process.env['WAVE9_'+engine.toUpperCase()+'_PATH'];
    try{
      b=await pw[engine].launch({headless:true,executablePath,
        ...(engine==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']}:{}),
      });
      for(const width of [1280,390]){
        const c=await b.newContext({viewport:{width,height:900}});
        const p=await c.newPage(), checks=[], errors=[];
        p.on('pageerror',e=>errors.push(e.message));
        const screenshot=async label=>{
          if(width===1280)await p.locator('#viewport').screenshot({path:resolve(out,engine+'-wave9-'+label+'.png')});
        };
        try{
          await p.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',async route=>{
            const path=new URL(route.request().url()).pathname.split('/three@0.180.0/')[1];
            const x=resolve(assets,path);
            if(!x.startsWith(assets+sep))return route.abort();
            return route.fulfill({status:200,contentType:'text/javascript',body:await readFile(x)});
          });
          await p.goto(base);await p.locator('#timber-wave9').click();await ready(p);
          assert.match(await p.locator('#summary').textContent(),/配置数：1 .*メッシュ数：20/);
          assert.equal(await p.locator('canvas').count(),1);checks.push('linked exhibit and 20 mesh initialization');
          await p.locator('#underfloor-oblique').click();await screenshot('oblique');
          await p.locator('#underfloor-side').click();await screenshot('side');
          await p.locator('#underfloor-hide').click();assert.equal(await p.locator('#underfloor-hide').getAttribute('aria-pressed'),'true');
          await screenshot('without-floor');
          await p.locator('#underfloor-hide').click();await p.locator('#underfloor-explode').click();
          assert.equal(await p.locator('#underfloor-explode').getAttribute('aria-pressed'),'true');
          await screenshot('exploded');checks.push('floor hiding, exploded, both camera modes');
          for(const [id,n] of [[doubleId,36],[partId,1],['TIMBER-UNDERFLOOR-STEP-D',20]]){
            await p.selectOption('#underfloor-model',id);await p.locator('#underfloor-load').click();await ready(p);
            assert.ok((await p.locator('#summary').textContent()).includes('メッシュ数：'+n+' /'));
            assert.equal(await p.locator('#underfloor-explode').getAttribute('aria-pressed'),'false');
          }
          checks.push('two-bay, individual post, height sensitivity and reset');
          await p.locator('#underfloor-workshop').click();await ready(p);
          for(const id of [testId,testId,partId]){
            await p.selectOption('#definition',id);await p.locator('#add').click();await ready(p);
          }
          await p.locator('#x').fill('3.25');await p.locator('#y').fill('-.5');await p.locator('#z').fill('.2');
          await p.locator('#move').click();await ready(p);await p.locator('#right').click();await ready(p);
          await p.locator('#save').click();await ready(p);
          const saved=JSON.parse(await p.locator('#json').inputValue());
          const post=saved.instances.find(i=>i.definition_id===partId);
          assert.deepEqual(post.translation_m,[3.25,-.5,.2]);assert.equal(post.yaw_quarters,1);
          assert.equal(saved.instances.filter(i=>i.definition_id===testId).length,2);
          await p.locator('#load').click();await ready(p);await p.locator('#save').click();await ready(p);
          assert.deepEqual(JSON.parse(await p.locator('#json').inputValue()),saved);
          await screenshot('workshop');
          checks.push('normal shop adds multiple assemblies and part, moves, rotates, saves and reloads exact v2');
          for(const path of ['assembly/stage4a/example.json','assembly/stage4b-wave6/example.json']){
            await p.locator('#json').fill(await readFile(path,'utf8'));await p.locator('#load').click();await ready(p);
          }
          checks.push('stage4a and Wave6 save compatibility');
          const broken=structuredClone(saved);broken.instances[0].definition_id='INVALID';
          await p.locator('#json').fill(JSON.stringify(broken));await p.locator('#load').click();
          await p.locator('#status[data-state=error]').waitFor();assert.match(await p.locator('#status').textContent(),/最後の有効配置を保持/);
          assert.deepEqual(errors,[]);checks.push('corrupt save rejected, no page errors');
          rows.push({engine,browser:b.version(),width,checks,status:'PASS'});
        }catch(e){rows.push({engine,width,checks,errors,status:'FAIL',error:String(e)});status=1;await p.screenshot({path:resolve(out,engine+'-wave9-failure-'+width+'.png')}).catch(()=>{});}
        finally{await c.close()}
      }
    }catch(e){rows.push({engine,status:'NOT_TESTED',error:String(e)});status=1}
    finally{await b?.close()}
  }
}finally{await new Promise(r=>server.close(r))}
const git=(...args)=>execFileSync('git',args,{encoding:'utf8'}).trim();
await writeFile(resolve(out,'wave9-browser.json'),JSON.stringify({head:git('rev-parse','HEAD'),tree:git('rev-parse','HEAD^{tree}'),rows},null,2)+'\n');
console.log(JSON.stringify(rows,null,2));process.exitCode=status;
