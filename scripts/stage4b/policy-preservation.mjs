import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';

const root='evidence/stage4b/policy-migration/';
const records={
 "AGENTS.md": { prior:"AGENTS.md.txt", before:"214c11b29e29c95284150648314ec7c9faaa41c42e89ab7c365af796f5ab09de", after:"9e369db30e5ec846a046be5ffbe3905b0bf8d860a0cb3d439bb0aa1c4d8285fe" },
 "scripts/stage2d/preservation.mjs": { prior:"stage2d-preservation.mjs.txt", before:"efe2cc3fc367162c0f104f0d41756456f0a611378c5c207a24aef78b3cb4b37b", after:"d709e94e01771afa0ad777b38fb3e6480523691691619ab6373a9d9e30b5ef1c" },
 "cad/stage2c/check.py": { prior:"stage2c-check.py.txt", before:"de60923b7c47261ebab5a932d5c5a4451c65f57021910f6bde58ee4cec0642ef", after:"20a3b6498c822afb9398f0bf7446be834c7f5dac0f7350db0208672664efaff9" },
};
const completionReceipt=root+'pr81-completion-policy.json';
const completionHashes={
 'AGENTS.md':'a7243eb26d42c92ca9f524ef2f18155b6478bb389b584b026951e92ee428ee3f',
 'cad/stage2c/check.py':'b7992699ea60f7d827e6d1d8a1bfc56bebbe9e35e753477767b58352c67f697e',
};

const exactAgentsAppend = Buffer.from("\n## 開発・提出の基本単位（2026-11-27 JST・所有者方針）\n\n- Stage 4-B 以降の原則は、単体部品1点ではなく、左門扉・柵ユニットなど建築上意味のある**組立単位**で開発・提出すること。単体試作と個別の作業・妥当性検証は引き続き可能。\n- 同形状部品は一つの原本・型式を参照し、配置・姿勢・個数は組立側で管理する。提供時は版、固定コミット、ハッシュ、座標系、根拠、未確定事項を明記する。\n- [開発ロードマップ](docs/development-roadmap.md)を参照。展示室の部品観察と設計工房を維持し、城別採用、歴史的確証、構造安全性、本番公開は組立の技術的受入と別判断とする。\n",'utf8');
const h=b=>createHash('sha256').update(b).digest('hex');

const ciEvidenceCurrent = {
  "scripts/design-evidence.mjs": "d7a7eebf102b3731889ee1df2123c219695674cf6c6a19aca9debfa5c73a4fad",
  "scripts/verification-evidence.mjs": "f20c4156405f1296e59af08d00930c91a76b60aec0b1e8e99dd684fa8e8b977b",
  "cad/stage2c/check.py": "2fd1b0d0c71b97897f7bee7ea453010d9f039a43d8ab72822d8499d96e038a68"
};

function ciEvidencePrevious(path, current, read) {
 if(!Object.hasOwn(ciEvidenceCurrent,path)||h(current)!==ciEvidenceCurrent[path])return null;
 const raw = read('evidence/stage4b/policy-migration/pr113-ci-evidence.json');
 assert.equal(h(raw),'300a447877e448f8c6d8851bc840278a03fe0a2f08311f90a340c84b75b2c69a','CI evidence migration receipt bytes not pinned');
 const migration = JSON.parse(raw);
 const entry = path==='cad/stage2c/check.py' ? migration.checker : migration.files[path];
 assert.equal(entry.after_sha256,ciEvidenceCurrent[path]);
 const previous = read(entry.archive);
 assert.equal(h(previous),entry.before_sha256,'CI evidence migration archived original not pinned');
 return previous;
}

/** Return the pinned historical bytes of an explicitly recorded migration. */
export function priorPolicyBytes(path,current,read){
 const previous = ciEvidencePrevious(path,current,read);
 if(previous) return path==='cad/stage2c/check.py' ? priorPolicyBytes(path,previous,read) : previous;
 if(!Object.hasOwn(records,path))return null;
 let raw;
 try{raw=read(root+'manifest.json')}
 catch(e){if(e.code==='ENOENT')return null;throw e;}
 const {files}=JSON.parse(raw);
 assert.deepEqual(Object.keys(files),Object.keys(records));
 const e=files[path], fixed=records[path];
 assert.equal(e.previous,root+fixed.prior);
 assert.equal(e.before_sha256,fixed.before,'unexpected predecessor fingerprint');
 assert.equal(e.after_sha256,fixed.after,'unexpected approved replacement fingerprint');
 const currentHash=h(current);
 const aggregate=Object.hasOwn(approvedAggregate.files,path)&&approvedAggregate.files[path];
 if(aggregate && currentHash===aggregate.after_sha256){
  const receipt=read("evidence/stage4b/policy-migration/pr73-aggregate-policy.json");
  assert.deepEqual(receipt,Buffer.from(JSON.stringify(approvedAggregate,null,2)+"\n"),'aggregate receipt bytes not pinned');
  for(const [p,e] of Object.entries(approvedAggregate.files)){
   const candidate = p===path ? current : read(p);
   const aggregateBytes = p==='cad/stage2c/check.py' ? ciEvidencePrevious(p,candidate,read) ?? candidate : candidate;
   assert.equal(h(aggregateBytes),e.after_sha256,'aggregate paired current not pinned');
   assert.equal(h(read(e.previous)),e.before_sha256,'aggregate paired archive not pinned');
  }
  const preceding=read(aggregate.previous);
  assert.equal(h(preceding),aggregate.before_sha256,'aggregate predecessor not pinned');
  if(path==='AGENTS.md'){
   assert(current.length>preceding.length&&current.subarray(0,preceding.length).equals(preceding),'aggregate policy must be append-only');
   assert.equal(h(current.subarray(preceding.length)),approvedAggregate.policy_append_sha256,'aggregate append not pinned');
  }
  const original=priorPolicyBytes(path,preceding,read);
  assert(original,'aggregate predecessor must be previously approved');
  return original;
 }
 const structural=Object.hasOwn(approvedStructural.files,path)&&approvedStructural.files[path];
 if(structural && currentHash===structural.after_sha256){
  const receipt=read("evidence/stage4b/policy-migration/pr96-structural-policy.json");
  assert.deepEqual(receipt,Buffer.from(JSON.stringify(approvedStructural,null,2)+"\n"),'structure-policy receipt bytes not pinned');
  assert.equal(h(read("docs/structural-design-principles.md")),approvedStructural.policy_document_sha256,'structure-policy document not pinned');
  const preceding=read(structural.previous);
  assert.equal(h(preceding),structural.before_sha256,'structure-policy predecessor not pinned');
  if(path==='AGENTS.md') assert(current.length>preceding.length&&current.subarray(0,preceding.length).equals(preceding),'structure policy must be append-only');
  const original=priorPolicyBytes(path,preceding,read);
  assert(original,'structure-policy predecessor must be previously approved');
  return original;
 }
 const completion=Object.hasOwn(completionHashes,path)&&currentHash===completionHashes[path];
 if(currentHash!==fixed.after&&!completion)return null;
 if(completion){
  const receipt=JSON.parse(read(completionReceipt));
  assert.equal(receipt.policy_commit,'50750747fd30fb0884b38fa8492e94f89c86fd15');
  assert.deepEqual(Object.keys(receipt.files),Object.keys(completionHashes));
  assert.deepEqual(receipt.files[path],{before_sha256:fixed.after,after_sha256:completionHashes[path]});
 }
 const prior=read(e.previous);
 assert.equal(h(prior),fixed.before);
 if(path==='AGENTS.md'){
  const assemblyPolicy=Buffer.concat([prior,exactAgentsAppend]);
  if(completion){
   assert.equal(h(assemblyPolicy),fixed.after);
   assert(current.length>assemblyPolicy.length&&current.subarray(0,assemblyPolicy.length).equals(assemblyPolicy),'unapproved policy edit');
  }else assert(current.equals(assemblyPolicy),'unapproved policy edit');
 }
 return prior;
}

const approvedStructural={
  "approved_policy_head": "baa870d908381d52d697b2a0b6132165ecc6cde0",
  "approved_policy_issue": 95,
  "policy_document_sha256": "81d343cf70fcc2c9a8d3d4179871e203c5dbb5dcb715cf8335cd3806d1e0a3b1",
  "files": {
    "AGENTS.md": {
      "previous": "evidence/stage4b/policy-migration/AGENTS-pr81.md.txt",
      "before_sha256": "a7243eb26d42c92ca9f524ef2f18155b6478bb389b584b026951e92ee428ee3f",
      "after_sha256": "7dfef3c32d4919c3ef2b2ed7d8f43b48c19c5f77d04903ce2b789968da559695"
    },
    "cad/stage2c/check.py": {
      "previous": "evidence/stage4b/policy-migration/stage2c-check-pr81.py.txt",
      "before_sha256": "b7992699ea60f7d827e6d1d8a1bfc56bebbe9e35e753477767b58352c67f697e",
      "after_sha256": "07e95ba8d225dccd42df60bef221e0619225974d5f7f0d9f783bb65c47311612"
    }
  }
};

const approvedAggregate={
  "predecessor_head": "c7c31d32a4364460fea07395b45d310b4e0bf023",
  "source_pr_heads": {
    "45": "0db6e62c63df863447dc28f8f8ec3e7d818d9110",
    "73": "7fccf8fe3aa8c1d6687964d9c295daef98b2a93b"
  },
  "policy_append_sha256": "0487822a30fe212fb761aa0c339f6e5dc8cc4b6644f46efe16a88bf7da28fbdb",
  "original_section_sha256": {
    "45": "39e1236a61f0f92647162bca9c95c18dfbe712a8de0b5572db8ed1d416e56804",
    "73": "b731d52fc3813f1512750ecb79a53cc5a0fe74cc992d5af5db4313a9aa5a5117"
  },
  "files": {
    "AGENTS.md": {
      "previous": "evidence/stage4b/policy-migration/AGENTS-pr96.md.txt",
      "before_sha256": "7dfef3c32d4919c3ef2b2ed7d8f43b48c19c5f77d04903ce2b789968da559695",
      "after_sha256": "946d7d6245f8fdcea599db05b2739791f0eb6639b24e8cd5c03ca18d99f25f16"
    },
    "cad/stage2c/check.py": {
      "previous": "evidence/stage4b/policy-migration/stage2c-check-pr96.py.txt",
      "before_sha256": "07e95ba8d225dccd42df60bef221e0619225974d5f7f0d9f783bb65c47311612",
      "after_sha256": "ad2398f065a880cc31b654e3e5c616707040915ae2bd0a90aa6a59a6a70d2514"
    }
  }
};
