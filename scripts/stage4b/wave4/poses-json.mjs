import {readFile} from 'node:fs/promises';
import {poseDocument} from '../../../assembly/stage4b-wave4/poses.mjs';
const j=async n=>JSON.parse(await readFile('assembly/stage4b-wave4/'+n+'.json','utf8'));
const [cat,layout]=await Promise.all([j('catalog'),j('layout')]);
const result={};
for(const p of ['closed','half','open','extension'])result[p]=JSON.parse(await poseDocument(cat,layout,p));
console.log(JSON.stringify(result,null,2));
