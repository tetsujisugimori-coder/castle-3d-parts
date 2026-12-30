const {chromium,webkit}=require('../yama-work/repo/node_modules/playwright'), {pathToFileURL}=require('node:url'),{resolve}=require('node:path'),assert=require('node:assert/strict');
const dir=resolve('../yama-work/run-browser');
(async()=>{
for(const [name,api] of [['chromium',chromium],['webkit',webkit]]) {
 const browser=await api.launch({executablePath:name==='chromium'?dir+'/chromium':dir+'/webkit-2336/pw_run.sh',args:name==='chromium'?['--no-sandbox']:[]});
 try{
 for(const width of [1280,390]){
 const p=await browser.newPage({viewport:{width,height:960}});const err=[],req=[];p.on('pageerror',e=>err.push(String(e)));p.on('request',r=>{if(/^https?:/.test(r.url()))req.push(r.url())});await p.route('http*/**',r=>r.abort());
 await p.goto(pathToFileURL(resolve('out/門扉仮支持-参考模型.html')).href);await p.getByText('表示 63 部品').waitFor();
 await p.screenshot({path:'out/'+name+'-'+width+'-assembly.png',fullPage:true});
 await p.locator('#detail').click();await p.getByText('候補全体 63 部品').waitFor();
 if(width===1280)await p.screenshot({path:'out/'+name+'-connection.png',fullPage:true});
 await p.locator('#scene').selectOption('4600-assembly');await p.getByText('表示 63 部品').waitFor();
 await p.locator('#rear').click();await p.locator('#rot').click();
 await p.locator('#scene').selectOption('support-exploded');await p.getByText('表示 8 部品').waitFor();
 await p.screenshot({path:'out/'+name+'-'+width+'-exploded.png',fullPage:true});
 assert.deepEqual(err,[]);assert.deepEqual(req,[]);assert.equal(await p.locator('canvas').evaluate(c=>c.width>250),true);
 console.log(JSON.stringify({engine:name,width,assembly63:true,exploded8:true,rotate:true,network_requests:req,errors:err}));
 await p.close();
 }}finally{await browser.close()}
}
})().catch(e=>{console.error(e);process.exit(1)})
