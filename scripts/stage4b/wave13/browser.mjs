import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
const out=resolve(process.env.STAGE4A_OUT??'wave13-evidence');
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
const roofOnlyId='TIMBER-ROOF-ONLY-BAY-D', testId='TIMBER-ROOF-BAY-D', partId='TIMBER-ROOF-POST-D', sharedId='TIMBER-ROOF-RIDGE-TWO-D', doubleId='TIMBER-ROOF-TWO-BAY-D';
const rows=[];
let status=0;
try{
  for(const engine of process.env.STAGE4A_ENGINE?[process.env.STAGE4A_ENGINE]:['chromium','webkit']){
    let b;
    const executablePath=process.env['WAVE13_'+engine.toUpperCase()+'_PATH'];
    try{
      b=await pw[engine].launch({headless:true,executablePath,
        ...(engine==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']}:{}),
      });
      for(const width of [1280,390]){
        const c=await b.newContext({viewport:{width,height:900}});
        const p=await c.newPage(), checks=[], errors=[];
        p.on('pageerror',e=>errors.push(e.message));
        const screenshot=async label=>{
          await p.locator('#viewport').screenshot({path:resolve(out,engine+'-wave13-'+width+'-'+label+'.png')});
        };
        try{
          await p.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',async route=>{
            const path=new URL(route.request().url()).pathname.split('/three@0.180.0/')[1];
            const x=resolve(assets,path);
            if(!x.startsWith(assets+sep))return route.abort();
            return route.fulfill({status:200,contentType:'text/javascript',body:await readFile(x)});
          });
          await p.goto(base);await p.locator('#timber-wave13').click();await ready(p);
          assert.match(await p.locator('#summary').textContent(),/配置数：1 .*メッシュ数：39/);
          assert.equal(await p.locator('canvas').count(),1);checks.push('linked exhibit and 39 mesh initialization');
          await p.locator('#underfloor-oblique').click();await screenshot('oblique');
          if(width===1280)await p.screenshot({fullPage:true,path:resolve(out,engine+'-wave13-exhibition.png')});
          await p.locator('#underfloor-side').click();await screenshot('side');
          await p.locator('#underfloor-hide').click();assert.equal(await p.locator('#underfloor-hide').getAttribute('aria-pressed'),'true');
          await screenshot('without-floor');
          await p.locator('#underfloor-detail').click();await screenshot('roof-detail');
          assert.match(await p.locator('#roof-title').textContent(),/桁の上から棟木まで/);
          await p.locator('#underfloor-hide').click();
          await p.locator('#roof-only').click();assert.equal(await p.locator('#roof-only').getAttribute('aria-pressed'),'true');
          await screenshot('roof-only');await p.locator('#roof-only').click();
          assert.equal(await p.locator('#roof-only').getAttribute('aria-pressed'),'false');
          await p.locator('#underfloor-explode').click();
          assert.equal(await p.locator('#underfloor-explode').getAttribute('aria-pressed'),'true');
          await screenshot('exploded');checks.push('floor hiding, exploded, camera modes and roof isolation');
          for(const [id,n] of [['TIMBER-UPPER-BAY-D',28],[doubleId,62],[partId,1],[sharedId,1],['TIMBER-ROOF-SLOPE120-D',39],['TIMBER-UPPER-CROSS-BEAM-D',1],['TIMBER-ROOF-RIDGE-POST-D',1],['TIMBER-ROOF-PURLIN-D',1],['TIMBER-ROOF-PURLIN-TWO-D',1],['TIMBER-ROOF-RIDGE-D',1],[roofOnlyId,11],['TIMBER-ROOF-ONLY-TWO-BAY-D',15],['TIMBER-ROOF-ONLY-SLOPE120-D',11]]){
            await p.selectOption('#underfloor-model',id);await p.locator('#underfloor-load').click();await ready(p);
            assert.ok((await p.locator('#summary').textContent()).includes('メッシュ数：'+n+' /'));
            assert.equal(await p.locator('#underfloor-explode').getAttribute('aria-pressed'),'false');
            assert.equal(await p.locator('#roof-only').getAttribute('aria-pressed'),'false');
            if(id===doubleId)await screenshot('two-bay');
            if(id===partId||id===sharedId){
              await p.locator('#roof-only').click();
              assert.equal(await p.locator('#roof-only').getAttribute('aria-pressed'),'false');
            }
          }
          checks.push('Wave 12 comparison, Wave 13 two-bay/step, six individual assets and reset');
          await p.locator('#roof-workshop').click();await ready(p);
          assert.match(await p.locator('#free-placement-note').textContent(),/構造安全性は自動判定しません/);
          for(const id of [testId,testId,roofOnlyId,sharedId,partId]){
            await p.selectOption('#definition',id);await p.locator('#add').click();await ready(p);
          }
          await p.locator('#x').fill('3.25');await p.locator('#y').fill('-.5');await p.locator('#z').fill('.2');
          await p.locator('#move').click();await ready(p);await p.locator('#right').click();await ready(p);
          await p.locator('#save').click();await ready(p);
          const saved=JSON.parse(await p.locator('#json').inputValue());
          const post=saved.instances.find(i=>i.definition_id===partId);
          assert.deepEqual(post.translation_m,[3.25,-.5,.2]);assert.equal(post.yaw_quarters,1);
          assert.equal(saved.instances.filter(i=>i.definition_id===testId).length,2);
          assert.equal(saved.instances.filter(i=>i.definition_id===roofOnlyId).length,1);
          await p.locator('#load').click();await ready(p);await p.locator('#save').click();await ready(p);
          assert.deepEqual(JSON.parse(await p.locator('#json').inputValue()),saved);
          assert.equal(saved.instances.filter(i=>i.definition_id===sharedId).length,1);
          await p.locator('#json').fill(await readFile('assembly/stage4b-wave13/example-two.json','utf8'));
          await p.locator('#load').click();await ready(p);
          await p.locator('#fit').click();await screenshot('workshop');
          if(width===1280)await p.screenshot({fullPage:true,path:resolve(out,engine+'-wave13-workshop.png')});
          checks.push('normal shop adds multiple assemblies and individual roof parts, moves, rotates, saves/reloads exact v2');
          for(const path of ['assembly/stage4a/example.json','assembly/stage4b-wave6/example.json','assembly/stage4b-wave9/example.json','assembly/stage4b-wave10/example-two.json','assembly/stage4b-wave11/example-two.json','assembly/stage4b-wave11/example-slope.json','assembly/stage4b-wave12/example.json','assembly/stage4b-wave12/example-two.json','assembly/stage4b-wave12/example-slope.json','assembly/stage4b-wave13/example.json','assembly/stage4b-wave13/example-two.json','assembly/stage4b-wave13/example-slope.json','assembly/stage4b-wave13/example-roof.json','assembly/stage4b-wave13/example-roof-two.json','assembly/stage4b-wave13/example-roof-slope.json']){
            await p.locator('#json').fill(await readFile(path,'utf8'));await p.locator('#load').click();await ready(p);
          }
          checks.push('legacy Stage4A / Wave6 / Wave9 / Wave10 and Wave11/Wave12 imports');
          const broken=structuredClone(saved);broken.instances[0].definition_id='INVALID';
          await p.locator('#json').fill(JSON.stringify(broken));await p.locator('#load').click();
          await p.locator('#status[data-state=error]').waitFor();assert.match(await p.locator('#status').textContent(),/最後の有効配置を保持/);
          await p.locator('#roof-frame-exhibit').click();await ready(p);
          assert.match(await p.locator('#summary').textContent(),/メッシュ数：39/);
          assert.deepEqual(errors,[]);checks.push('corrupt save rejected, no page errors');
          rows.push({engine,browser:b.version(),width,checks,status:'PASS'});
        }catch(e){rows.push({engine,width,checks,errors,status:'FAIL',error:String(e)});status=1;await p.screenshot({path:resolve(out,engine+'-wave13-failure-'+width+'.png')}).catch(()=>{});}
        finally{await c.close()}
      }
    }catch(e){rows.push({engine,status:'NOT_TESTED',error:String(e)});status=1}
    finally{await b?.close()}
  }
}finally{await new Promise(r=>server.close(r))}
const git=(...args)=>execFileSync('git',args,{encoding:'utf8'}).trim();
await writeFile(resolve(out,'wave13-browser.json'),JSON.stringify({head:git('rev-parse','HEAD'),tree:git('rev-parse','HEAD^{tree}'),rows},null,2)+'\n');
console.log(JSON.stringify(rows,null,2));process.exitCode=status;
