import assert from 'node:assert/strict';
import fs,{mkdtempSync,writeFileSync,mkdirSync,rmSync} from 'node:fs';
import {join,dirname} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import test from 'node:test';
import {priorPolicyBytes as validate} from '../scripts/stage4b/policy-preservation.mjs';
const root=fileURLToPath(new URL('../',import.meta.url)), pre='evidence/stage4b/policy-migration/',receipt=pre+'pr73-aggregate-policy.json';
const A='AGENTS.md',P='cad/stage2c/check.py',oldA=pre+'AGENTS-pr96.md.txt',oldP=pre+'stage2c-check-pr96.py.txt';
const origA=fs.readFileSync(join(root,pre+'AGENTS.md.txt')), origP=fs.readFileSync(join(root,pre+'stage2c-check.py.txt'));
const read0=p=>fs.readFileSync(join(root,p));
const paths=[A,P,receipt,oldA,oldP,pre+'pr96-structural-policy.json',pre+'AGENTS-pr81.md.txt',pre+'stage2c-check-pr81.py.txt','docs/structural-design-principles.md'];
const both=(read)=>{assert.deepEqual(validate(A,read(A),read),origA);assert.deepEqual(validate(P,read(P),read),origP);};
test('aggregate: Node approved',()=>both(read0));
test('aggregate: Node retained #96 predecessor',()=>both(p=>p===A?read0(oldA):p===P?read0(oldP):read0(p)));
test('aggregate: Node retained #81 predecessor',()=>both(p=>p===A?read0(pre+'AGENTS-pr81.md.txt'):p===P?read0(pre+'stage2c-check-pr81.py.txt'):read0(p)));
for(const p of paths){test('aggregate: Node changed '+p,()=>assert.throws(()=>both(q=>q===p?Buffer.concat([read0(q),Buffer.from('x')]):read0(q))));}
for(const p of [receipt,oldA,oldP,pre+'pr96-structural-policy.json']){
 test('aggregate: Node missing '+p,()=>assert.throws(()=>both(q=>{if(q===p)throw Error('missing');return read0(q);})));
}
test('aggregate: Node AGENTS-only rejects changed paired checker',()=>assert.throws(()=>validate(A,read0(A),p=>p===P?Buffer.concat([read0(p),Buffer.from('x')]):read0(p))));
test('aggregate: Node checker-only rejects changed paired AGENTS',()=>assert.throws(()=>validate(P,read0(P),p=>p===A?Buffer.concat([read0(p),Buffer.from('x')]):read0(p))));
const forge=files=>{const x=JSON.parse(files.get(receipt));x.source_pr_heads['45']='0'.repeat(40);files.set(receipt,Buffer.from(JSON.stringify(x,null,2)+'\n'));};
const extra=files=>{const x=JSON.parse(files.get(receipt));x.files['unexpected.txt']=x.files[A];files.set(receipt,Buffer.from(JSON.stringify(x,null,2)+'\n'));};
const duplicate=files=>{files.set(receipt,Buffer.from(files.get(receipt).toString('utf8').replace('{','{"policy_append_sha256":"x",')))};
const cases=[['approved',true,()=>{}],
 ['retained #96',true,f=>{f.set(A,f.get(oldA));f.set(P,f.get(oldP));}],
 ['retained #81',true,f=>{f.set(A,f.get(pre+'AGENTS-pr81.md.txt'));f.set(P,f.get(pre+'stage2c-check-pr81.py.txt'));}],
 ...paths.map(p=>['changed '+p,false,f=>f.set(p,Buffer.concat([f.get(p),Buffer.from('x')]))]),
 ...[receipt,oldA,oldP,pre+'pr96-structural-policy.json'].map(p=>['missing '+p,false,f=>f.delete(p)]),
 ['forged source',false,forge],['extra path',false,extra],['duplicate key',false,duplicate]];
const py="import hashlib,runpy,sys\nfrom pathlib import Path\np=Path(sys.argv[1]);root=Path(sys.argv[2]); ns=runpy.run_path(str(p/'cad/stage2c/check.py')); prior=(p/'evidence/stage4b/policy-migration/AGENTS.md.txt').read_bytes(); ns['validate_policy_append'](prior,(root/'AGENTS.md').read_bytes(),hashlib.sha256(prior).hexdigest(),root)\n";
for(const [name,pass,mut] of cases){
 test('aggregate: Python '+name,()=>{const d=mkdtempSync(join(tmpdir(),'castle-aggregate-'));try{let files=new Map(paths.map(p=>[p,read0(p)]));mut(files);for(const [p,b] of files){const tgt=join(d,p);mkdirSync(dirname(tgt),{recursive:true});writeFileSync(tgt,b);}const r=spawnSync('python3',['-I','-B','-c',py,root,d],{encoding:'utf8'});assert.ifError(r.error);assert.equal(r.status,pass?0:1,r.stdout+r.stderr);}finally{rmSync(d,{recursive:true,force:true});}});
}
