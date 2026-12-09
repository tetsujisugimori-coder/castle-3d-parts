const {chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE);
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const base=process.env.PWROOT;
(async()=>{for(const [name,e,exe,args] of [['chromium',chromium,base+'/chromium',['--no-sandbox']],['wpe',webkit,base+'/webkit-2336/minibrowser-wpe/MiniBrowser',[]]]){
 const b=await e.launch({executablePath:exe,args});try{for(const width of [1280,390]){
  const p=await b.newPage({viewport:{width,height:900}});await p.goto('file://'+path.resolve('package/OPEN-TOWER.html'));
  for(const id of ['tower-full','tower-section','tower-detail','tower-exploded']){
   await p.locator('[data-view='+id+']').click();assert.equal(await p.locator('[data-view='+id+']').getAttribute('aria-pressed'),'true');
   assert(Number(await p.locator('canvas').getAttribute('data-drawn'))>100);
   if(name==='chromium')await p.screenshot({path:'package/図版/'+name+'-'+width+'-'+id+'.jpg',type:'jpeg',quality:90});
  }
  await p.locator('#opposite').click();await p.locator('#in').click();assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  console.log(name,width,'PASS');await p.close();
 }}finally{await b.close();}
}})().catch(e=>{console.error(e);process.exitCode=1;});
