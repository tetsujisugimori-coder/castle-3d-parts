import {placeAtPort, saveAssembly} from '../stage4a/contract.mjs';
import {modelPose as model4200} from '../stage4b-wave7/poses.mjs';
import {modelPose as model4600} from '../stage4b-wave3/poses.mjs';
import {westGateD1, leftLeaf} from '../stage4b-wave7/layout.mjs';

export const situations = Object.freeze({
  A: '平坦地への標準設置', B: '左右で支持高さを変更', C: '開閉範囲の局所整地',
  D: '整地面と階段で接続', E: '支持調整・整地・階段を併用',
});
export const supportIds = Object.freeze({
  100: 'YAM-WEST-FOOT-100',
  150: 'YAM-WEST-FOOT',
  200: 'YAM-WEST-FOOT-200',
});
export const siteIds = Object.freeze({
  landing: 'YAM-WEST-LANDING',
  stairs: 'YAM-WEST-STAIR',
});
const sides = ['L', 'R'];
const poses = ['closed', 'left', 'right', 'both'];
const rounded = value => Math.round(value * 1000) / 1000;

function definition(catalog, id) {
  const part = catalog.definitions.find(item => item.id === id);
  if (!part) throw new Error('部品定義がありません：' + id);
  return part;
}

function placement(catalog, id, definitionId, translation) {
  const part = definition(catalog, definitionId);
  return {
    id, definition_id: part.id, revision: part.revision, pose: part.pose,
    translation_m: translation, yaw_quarters: 0,
  };
}

function locate(assembly, key) {
  const part = assembly.instances.find(item => item.id === key);
  if (!part) throw new Error('支持の固定配置がありません：' + key);
  return part;
}

function connected(assembly, id, port, other, otherPort) {
  return assembly.connections.some(({a,b}) => {
    return (a.instance_id === id && a.port === port && b.instance_id === other && b.port === otherPort)
      || (b.instance_id === id && b.port === port && a.instance_id === other && a.port === otherPort);
  });
}

export function replaceSupport(catalog, assembly, side, height) {
  if (!sides.includes(side) || !Number.isInteger(height) || !Object.hasOwn(supportIds, height)) {
    throw new Error('支持は左右いずれか、100・150・200 mmから選んでください。');
  }
  const foot = locate(assembly, side + '-foot');
  const base = locate(assembly, side + '-base');
  const post = locate(assembly, side + '-post');
  if (!Object.values(supportIds).includes(foot.definition_id) || foot.yaw_quarters !== 0
      || base.definition_id !== 'YAM-WEST-BASE' || base.yaw_quarters !== 0
      || post.definition_id !== 'YAM-WEST-POST'
      || !connected(assembly, foot.id, 'top', post.id, 'd2-bottom')
      || !connected(assembly, base.id, 'top', foot.id, 'bottom')) {
    throw new Error('元の柱脚・基礎接続を備えた参考配置で交換してください。');
  }
  const part = placement(catalog, foot.id, supportIds[height], [...foot.translation_m]);
  const nextBase = placeAtPort(catalog,part,"bottom",base,"top");
  return {...assembly, instances: assembly.instances.map(row => {
    if (row.id === foot.id) return part;
    if (row.id === base.id) return nextBase;
    return row;
  })};
}

export function sitingModel(catalog, design, {span=4200, situation='E', pose='closed', lift=0}={}) {
  if (![4200,4600].includes(span) || !Object.hasOwn(situations,situation)
      || !poses.includes(pose) || ![0,100,200].includes(lift)) {
    throw new Error('門幅・設置条件・姿勢・設置高さを確認してください。');
  }
  // v2 stores quarter-turn yaw. Asymmetric state has one leaf open at 90°.
  const baseline = span === 4200 ? model4200(catalog,pose) :
    model4600(catalog,design,{d1:westGateD1,left:leftLeaf},pose);
  let assembly = {
    ...baseline,
    instances: baseline.instances.map(row => ({
      ...row, translation_m: row.translation_m.map((v,i) => i === 2 ? rounded(v+lift/1000) : v),
    })),
  };
  if (situation === 'B' || situation === 'E') {
    assembly = replaceSupport(catalog,assembly,'L',100);
    assembly = replaceSupport(catalog,assembly,'R',200);
  }
  if (['C','D','E'].includes(situation)) {
    assembly.instances.push(placement(catalog,'landing',siteIds.landing,[0,0,lift/1000]));
  }
  if (['D','E'].includes(situation)) {
    assembly.instances.push(placement(catalog,'stairs',siteIds.stairs,[0,-.8,lift/1000]));
    assembly.connections.push({a:{instance_id:'landing',port:'near'},b:{instance_id:'stairs',port:'top'}});
  }
  return assembly;
}

export function sitingDocument(catalog, design, options) {
  return saveAssembly(catalog,sitingModel(catalog,design,options));
}

export function componentDocument(catalog, id) {
  if (![...Object.values(supportIds),...Object.values(siteIds),'YAM-WEST-BASE'].includes(id)) {
    throw new Error('不明な支持・通路部品です。');
  }
  return saveAssembly(catalog,{
    schema_version:2,unit:'m',frame:catalog.frame,basis:'D',catalog_commit:catalog.baseline_commit,
    instances:[placement(catalog,'P01',id,[0,0,0])],connections:[],
  });
}
