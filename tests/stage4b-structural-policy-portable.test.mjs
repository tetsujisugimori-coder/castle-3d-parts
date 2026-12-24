import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { priorPolicyBytes } from '../scripts/stage4b/policy-preservation.mjs';

const repo=fileURLToPath(new URL('../',import.meta.url));
const prefix='evidence/stage4b/policy-migration/';
const receipt=prefix+'pr96-structural-policy.json';
const checker='cad/stage2c/check.py';
const current='AGENTS.md';
const doc='docs/structural-design-principles.md';
const fixtures=[receipt,current,checker,doc,prefix+'AGENTS-pr81.md.txt',prefix+'stage2c-check-pr81.py.txt'];
const historical=readFileSync(join(repo,prefix+'AGENTS.md.txt'));
const python=`import hashlib,runpy,sys
from pathlib import Path
p=Path(sys.argv[1])
d=Path(sys.argv[2])
ns=runpy.run_path(str(p/'cad/stage2c/check.py'))
prior=(p/'evidence/stage4b/policy-migration/AGENTS.md.txt').read_bytes()
ns['validate_policy_append'](prior,(d/'AGENTS.md').read_bytes(),hashlib.sha256(prior).hexdigest(),d)
`;
const copy=()=>new Map(fixtures.map(p=>[p,readFileSync(join(repo,p===current?prefix+'AGENTS-pr96.md.txt':p===checker?prefix+'stage2c-check-pr96.py.txt':p))]));
const editReceipt=(files,fn)=>{const r=JSON.parse(files.get(receipt));fn(r);files.set(receipt,Buffer.from(JSON.stringify(r)))};
const altered=(files,p)=>files.set(p,Buffer.concat([files.get(p),Buffer.from('\n')]));
const cases=[
 ['unchanged candidate',true,()=>{}],
 ...fixtures.map(p=>['missing '+p,false,f=>f.delete(p)]),
 ...fixtures.filter(p=>p!==receipt).map(p=>['changed '+p,false,f=>altered(f,p)]),
 ['forged approved head',false,f=>editReceipt(f,r=>{r.approved_policy_head='0'.repeat(40)})],
 ['additional path in receipt',false,f=>editReceipt(f,r=>{r.files['site/index.html']=r.files[current]})],
 ['mismatched receipt successor',false,f=>editReceipt(f,r=>{r.files[current].after_sha256='0'.repeat(64)})],
 ['canonical receipt bytes changed without changing its JSON value',false,f=>altered(f,receipt)],
 ['duplicate approval key',false,f=>{const r=f.get(receipt).toString('utf8');f.set(receipt,Buffer.from(r.replace('{','{\"approved_policy_issue\":95,')))}],
];
for(const [name,pass,transform] of cases)test('structural policy Python: '+name,()=>{
 const dir=mkdtempSync(join(tmpdir(),'castle-policy-'));try {
  const files=copy();transform(files);for(const [p,b] of files){
   const dst=join(dir,p);mkdirSync(dirname(dst),{recursive:true});writeFileSync(dst,b);
  }
  const {status,stdout,stderr,error}=spawnSync('python3',['-I','-B','-c',python,repo,dir],{encoding:'utf8'});
  assert.ifError(error);assert.equal(status,pass?0:1,stdout+stderr);
  const read=p=>fixtures.includes(p)?readFileSync(join(dir,p)):readFileSync(join(repo,p));
  const inspect=p=>priorPolicyBytes(p,read(p),read);
  if(pass)assert.deepEqual(inspect(current),historical);
  else {
   // Check the changed entry when it has a dedicated inspector (checker).
   const path=(name.endsWith(checker)||name.endsWith('stage2c-check-pr81.py.txt'))?checker:current;
   assert.throws(()=>assert.deepEqual(inspect(path),historical));
  }
 } finally {rmSync(dir,{recursive:true,force:true})}
});
test('optimized Python cannot silently skip the checks',()=>{
 const {status,stderr,error}=spawnSync('python3',['-I','-O','-B',join(repo,checker)],{encoding:'utf8'});
 assert.ifError(error);assert.equal(status,1);assert.match(stderr,/require Python assertions enabled/);
});
