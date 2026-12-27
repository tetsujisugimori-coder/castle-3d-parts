import {mkdirSync,writeFileSync,readFileSync,readdirSync} from 'node:fs';import {execFileSync,spawnSync} from 'node:child_process';import {createHash} from 'node:crypto';import {join} from 'node:path';
const out=process.argv[2]||'design-evidence';mkdirSync(out,{recursive:true});
const manifest={head:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),tree:execFileSync('git',['rev-parse','HEAD^{tree}'],{encoding:'utf8'}).trim(),started_at:new Date().toISOString(),node:process.version,commands:[],files:{}};
for(const args of [['--test',...readdirSync('tests').filter(x=>x.endsWith('.test.mjs')).map(x=>'tests/'+x)],['scripts/design-register.mjs'],['scripts/design-register.mjs','search','--status','held'],['scripts/build-site.mjs']]){const result=spawnSync('node',args,{encoding:'utf8'});const name=`command-${manifest.commands.length+1}.log`;writeFileSync(join(out,name),(result.stdout||'')+(result.stderr||''));manifest.commands.push({args,exit:result.status,signal:result.signal,log:name});}
const paths = execFileSync('git', ['ls-files', '-z'], { encoding: 'utf8' }).split('\0').slice(0, -1);
for (const path of paths) {
  manifest.files[path] = createHash('sha256').update(readFileSync(path)).digest('hex');
}
manifest.completed_at=new Date().toISOString();writeFileSync(join(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');if(manifest.commands.some(c=>c.exit!==0))process.exitCode=1;
