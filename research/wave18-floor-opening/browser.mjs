import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const pw=await import(pathToFileURL(resolve(process.env.PW_MODULE)));
const inFile=pathToFileURL(resolve(process.argv[2]));const out=resolve(process.argv[3]);
await fs.mkdir(out,{recursive:true});const rows=[];
for(const engine of ['chromium','webkit']){
 const browser=await pw[engine].launch({executablePath:process.env['W18_'+engine.toUpperCase()],headless:true,
   ...(engine==='chromium'?{args:['--no-sandbox']}:{})});
 try{
  for(const width of [1280,390]){
   const context=await browser.newContext({viewport:{width,height:840}});
   const http=[];
   await context.route(/^https?:\/\//,r=>{http.push(r.request().url());return r.abort()});
   const page=await context.newPage(),errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(inFile.href);
   const sel=page.locator('#view');
   const choices=await sel.locator('option').evaluateAll(opts=>opts.map(o=>[o.value,o.textContent]));
   assert.equal(choices.length,14);
   for(const [key,name] of choices){
     await sel.selectOption(key);
     const svg=page.locator('#art svg');
     assert.equal(await svg.getAttribute('aria-label'),name);
     assert.ok(await svg.locator('polygon').count()>50);
     if(['one','a','b','bx','c','d','e','ab'].includes(key))await page.screenshot({path:resolve(out,engine+'-'+width+'-'+key+'.png'),fullPage:true});
   }
   await sel.focus();await page.keyboard.press('Home');
   assert.equal(await sel.inputValue(),'one');
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   assert.deepEqual(http,[]);assert.deepEqual(errors,[]);
   rows.push({engine,version:browser.version(),width,views:choices.length,keyboard:'PASS',httpCount:http.length,status:'PASS'});
   await fs.writeFile(resolve(out,'results.json'),JSON.stringify(rows,null,2)+'\n');
   await context.close();
  }
 }finally{await browser.close()}
}

