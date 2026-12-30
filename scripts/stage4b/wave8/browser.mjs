import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {extname,resolve,sep} from 'node:path';
import {pathToFileURL} from 'node:url';

const {chromium,webkit}=await import(pathToFileURL(process.env.PW_MODULE).href);
const args=process.argv.slice(2);
const out=resolve(args[0]);
const root=resolve(args[1]??'dist');
const offline=args.length===2;
const engines=process.env.WAVE8_ENGINE?[process.env.WAVE8_ENGINE]:['chromium','webkit'];
const three=resolve(process.env.THREE_ROOT);
const mime={'.html':'text/html','.mjs':'text/javascript','.js':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.glb':'model/gltf-binary'};
await mkdir(out,{recursive:true});
const server=createServer(async(req,res)=>{
  try{
    const route=decodeURIComponent(new URL(req.url,'http://local').pathname);
    assert.ok(route.startsWith('/castle-3d-parts/'));
    const p=resolve(root,route.slice('/castle-3d-parts/'.length)+(route.endsWith('/')?'index.html':''));
    assert.ok(p.startsWith(root+sep));
    const data=await readFile(p);
    res.setHeader('Content-Type',mime[extname(p)]??'application/octet-stream');
    res.end(data);
  }catch{
    res.writeHead(404).end('missing');
  }
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const base='http://127.0.0.1:'+server.address().port+'/castle-3d-parts/';
const rows=[];
const status=async(page,state)=>page.locator('#status[data-state='+state+']').waitFor({timeout:12000});
const click=async(page,id,state='ready')=>{
  await page.locator('#'+id).click();
  await status(page,state);
};
async function save(page){
  await click(page,'save');
  return JSON.parse(await page.locator('#json').inputValue());
}

try{
  for(const engine of engines){
    const browser=await ({chromium,webkit})[engine].launch(engine==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']}:{});
    try{
      for(const width of [1280,390]){
        const context=await browser.newContext({viewport:{width,height:width===390?844:900},isMobile:width===390&&engine==='webkit',hasTouch:width===390});
        const errors=[], external=[];
        await context.route('**/*',async route=>{
          const url=route.request().url();
          if(url.startsWith(base))return route.continue();
          external.push(url);
          const cdn='https://cdn.jsdelivr.net/npm/three@0.180.0/';
          if(!offline&&url.startsWith(cdn)){
            const p=resolve(three,url.slice(cdn.length));
            assert.ok(p.startsWith(three+sep));
            return route.fulfill({path:p,contentType:'text/javascript'});
          }
          return route.abort();
        });
        const page=await context.newPage();
        page.on('pageerror',err=>errors.push(err.message));
        page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())});
        await page.goto(base);
        await page.locator('#west-gate-wave8').click();
        await status(page,'ready');
        assert.match(await page.locator('#summary').innerText(),/33.*15/);
        await page.locator('#siting-explode').click();
        assert.equal(await page.locator('#siting-explode').getAttribute('aria-pressed'),'true');
        await page.locator('#viewport').screenshot({path:resolve(out,`${engine}-${width}-exhibit.png`)});
        await page.selectOption('#siting-component','YAM-WEST-STAIR');
        await click(page,'siting-component-load');
        assert.match(await page.locator('#summary').innerText(),/1.*0/);
        assert.equal(await page.locator('#siting-explode').getAttribute('aria-pressed'),'false');
        await page.locator('#open-wave8-workshop').click();
        await status(page,'ready');
        await page.selectOption('#siting-span','4600');
        await page.selectOption('#siting-pose','both');
        await click(page,'siting-load');
        let model=await save(page);
        assert.equal(model.instances.find(p=>p.id==='R-post').translation_m[0],2.3);
        assert.equal(model.instances.find(p=>p.id==='L-B01').yaw_quarters,1);
        await page.selectOption('#siting-side','R');
        await page.selectOption('#siting-height','100');
        await click(page,'siting-exchange');
        model=await save(page);
        assert.equal(model.instances.find(p=>p.id==='R-foot').definition_id,'YAM-WEST-FOOT-100');
        assert.equal(model.instances.find(p=>p.id==='R-base').translation_m[2],-.1);
        const saved=await page.locator('#json').inputValue();
        await page.locator('#json').fill(saved.replace('"unit": "m"','"unit": "mm"'));
        await click(page,'load','error');
        assert.equal(JSON.stringify(await save(page)),JSON.stringify(model));
        await page.locator('#json').fill(saved);
        await click(page,'load');
        assert.deepEqual(await save(page),model);
        await page.selectOption('#definition','PAL-U01');
        await click(page,'add');
        await page.locator('#x').fill('5.375');
        await click(page,'move');
        const fence=(await save(page)).instances.filter(p=>p.definition_id==='PAL-U01');
        assert.equal(fence.length,1);
        assert.equal(fence[0].translation_m[0],5.375);
        await click(page,'fit');
        await page.locator('#viewport').screenshot({path:resolve(out,`${engine}-${width}-workshop.png`)});
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'horizontal overflow');
        assert.deepEqual(errors,[]);
        if(offline)assert.deepEqual(external,[]);
        rows.push({engine,width,version:browser.version(),offline,status:'PASS'});
        await context.close();
      }
    }finally{
      await browser.close();
    }
  }
}finally{
  await new Promise(resolve=>server.close(resolve));
  await writeFile(resolve(out,'results.json'),JSON.stringify(rows,null,2)+'\n');
}
