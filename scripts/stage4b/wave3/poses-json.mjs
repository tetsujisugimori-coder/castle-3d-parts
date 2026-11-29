import {readFileSync} from 'node:fs';
import {modelPose} from '../../../assembly/stage4b-wave3/poses.mjs';
const j=p=>JSON.parse(readFileSync('assembly/'+p,'utf8'));
console.log(JSON.stringify(modelPose(j('stage4b-wave3/catalog.json'),j('stage4b-wave3/design.json'),{
 d1:j('stage4b-wave2/design.json'),left:j('stage4b/example.json')
},'closed')));
