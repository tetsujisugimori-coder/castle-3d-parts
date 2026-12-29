# 城郭3D部品ライブラリ 開発ロードマップ追補

2026-11-27 JST。2026-11-24ロードマップを置き換えず、Stage 4-B以降の提出単位と西木戸口を追補する。

1. **Stage 4-A 組立基盤**：[#47](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/47)の部品組立データ基盤、山中城向け需要台帳、工房の編集・保存・再読込、展示室と工房の相互移動を活用する。展示室の個別部品観察の役割を残す。[第1便の記録](stage4a/README.md)・[配信統合 #51](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/51)。
2. **Stage 4-B 部品を建築単位で提供**：個別のCAD試作・形状検査を許容しつつ、成果・試験・資料は建築上意味のある組立単位で提出する。第1便は [#52](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/52) の左門扉、板材6配置と上下横桟2配置。正本と配置を別管理。根拠が不足する接合は仮定またはUNKNOWNで、史実・強度・実稼働を認定しない。
3. **後続**：需要と根拠を照合後、右門扉、門柱、門全体、城別採用に分けて判断する。今便に含めない。開閉、荷重、連続運動は別研究。西櫓等の他需要は未配置・未採用のまま扱う。
4. **役割と受入**：歴史体験側は優先順位、部品ライブラリは根拠・正本・版・組立技術試験、山中城側は城内での採用・配置・公開。Draft提出→CI→独立レビュー→必要な証拠保全→明示承認の順とし、限定受入だけで公開や採用を進めない。

Stage 4-B 第2便の提出候補は [西木戸口の左右の門（D1）](stage4b/west-gate-wave2.md)。山中城での試験導入は別判断。第3便の設計・公開・供給記録は下節を参照。

## 2026-12-01：Stage 4-B 第4便の限定受入・公開・供給

- [Issue #61](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/61)・[PR #62](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/62) で、木柵B0 U01・簡易木戸B0・既存左右接続材を使う参考組立 `PAL-GATE-REFERENCE-D` を限定受入。受入HEAD `619cfa2f5eda8ce98cb2deb089bed504326882cc`、mainマージ／公開コミット `347137de2a9c844e27c412d1476cb881a643a828`、共通tree `9f771117f22f492eb751e7cf1af34b7a7ca51289`。
- 固定版CIは22/22ワークフロー・41/41ジョブ成功。統合後は[main検証](https://github.com/tetsujisugimori-coder/castle-3d-parts/actions/runs/46448081132)・[Pages公開](https://github.com/tetsujisugimori-coder/castle-3d-parts/actions/runs/46448081176)が成功。[公開展示室](https://tetsujisugimori-coder.github.io/castle-3d-parts/stage4b/wave4/exhibit/)・[公開工房](https://tetsujisugimori-coder.github.io/castle-3d-parts/stage4b/wave4/workshop/)。
- [需要台帳](../assembly/stage4a/yamanaka-demand.json) YAM-006/007 は公開済みのオフライン試験導入候補。[山中城 Issue #69](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/69) に固定版、座標系、元配置、原本とSHA-256を供給済み。山中城での採用・配置は未承認。
- [固定設計・制約](stage4b/wooden-defence-wave4.md)。木戸の45°・90°は固定比較姿勢。連続開閉、現地適合、実物強度と安全性、史実・実機Safariは未確認。YAM-008は調査のみ。既存WebKit APT P3の非阻害判定は現行条件に限る。

## 2026-11-28：Stage 4-B 第2便の限定受入・公開

- [Issue #55](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/55)・[PR #56](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/56)：D1の左右門扉・門柱・支持部品を限定受入。対象HEAD `4b50b1517dc315cbc356cf02859a62f633d0548d`、mainマージ／公開コミット `8f07c93ce0ed9a68dcae03d0debb5fd21ba43e6d`、両者同一tree `3cbd845807f63f3819b91ba90493e41d24197697`。[Pages run 46078977673](https://github.com/tetsujisugimori-coder/castle-3d-parts/actions/runs/46078977673) 成功。
- [需要台帳](../assembly/stage4a/yamanaka-demand.json) の YAM-004/005 はライブラリ公開済みの試験導入候補。採用・配置は未承認で、山中城側の成果は変更しない。
- WebKit専用APTの `file://` 混在検出は非阻害P3としてOPEN。ランナーや設定の変更・一般化時に混在入力の負対照を行う。実機Safari、連続開閉全域、実物の荷重・抜け止め、現地適合・史実寸法は未確認。既存Stage 3の一般判定は不変。
- 当時の第3便候補は構想段階で、制作開始は未承認だった。現在の承認範囲は下節と #58 を参照。

### Stage 4-B 第3便：柱脚支持と上部横架材

[#58](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/58)。建築組立単位の試作D2としてD1の4,600mmを維持し、左右の柱脚台・仮基礎・上部横架材を追加する。推定Cの4,200mmとは別構成、現地適合・実物安全性・仕口の史料根拠は未確定。有限角度と連続区間のCAD検証、工房・展示の受入、独立レビューと証拠保全を分離する。[設計・引継ぎ仕様](stage4b/west-gate-wave3.md)。

## 2026-11-29：Stage 4-B 第3便の限定受入・公開・供給

- [PR #59](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/59) で柱芯4,600 mmのD2参考設計を限定受入。対象HEAD `4fc6e431457d5610b1cd256cdf8f8eee8596ff46`、mainマージ／公開コミット `c2f2ed8f5170d372208d739276eb0bca4d5c110a`、共通tree `a1a81970fda151a06a2748c540d9a1339b826bfb`。[Pages run 46254686085](https://github.com/tetsujisugimori-coder/castle-3d-parts/actions/runs/46254686085) 成功。[公開展示室](https://tetsujisugimori-coder.github.io/castle-3d-parts/stage4b/wave3/exhibit/)・[公開工房](https://tetsujisugimori-coder.github.io/castle-3d-parts/stage4b/wave3/workshop/)。
- [需要台帳](../assembly/stage4a/yamanaka-demand.json) の YAM-004/005 はライブラリ公開済みの試験導入候補。[山中城 Issue #67](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/67) に固定版・座標系・原本とハッシュを供給済み。山中城での採用・配置は未承認。
- 山中城側の次の検証は、柱芯4,600 mmのD2と柱芯4,200 mmの推定Cを比較し、軸変換・門柱位置・地形との接地・視点・表示性能を確認するオフライン試験。単純な両側200 mmの内寄せでは閉鎖時に横桟が名目360 mm重なるため、4,200 mm版は門扉幅と横架材・接続点を含めた別設計が必要。
- WebKit専用APTの混在検知P3は現行ジョブ条件で非阻害のままOPEN。史実寸法・実物の強度・実地での接地・実機Safariは未確認。[最終レビュー](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/59#pullrequestreview-6102558816)。

## 2026-12-02：Stage 4-B 第5便の限定受入・公開

- [Issue #64](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/64)・[PR #65](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/65)。閂・案内・受け・戸当たりを再利用した `PAL-GATE-LOCK-REFERENCE-D` を4固定姿勢の参考組立として限定受入。固定HEAD `533fcdde20d6e278c36cc78f86513c1daa062a74`、公開コミット `25468a570f24f2bc0f11119332524d31e22f068c`。[main検証](https://github.com/tetsujisugimori-coder/castle-3d-parts/actions/runs/46854500191)・[Pages公開](https://github.com/tetsujisugimori-coder/castle-3d-parts/actions/runs/46854500197) 成功。
- [公開展示室](https://tetsujisugimori-coder.github.io/castle-3d-parts/stage4b/wave5/exhibit/)と[公開工房](https://tetsujisugimori-coder.github.io/castle-3d-parts/stage4b/wave5/workshop/)をEdgeで確認。4姿勢、固定中の開扉拒否、開放中の閂挿入拒否、相互移動を確認済み。
- [需要台帳](../assembly/stage4a/yamanaka-demand.json)のYAM-008をオフライン試験導入候補として記録。[山中城への供給記録](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/71)。採用・配置は `NOT_AUTHORIZED`。実機Safari、連続運動、実Solidの厳密保証、実物強度、現地・史実適合は今回の受入範囲外。

### Stage 4-B 第7便：4,200 mmの水平比較

[Issue #69](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/69)。D1（4,600 mm）と、D2の支持接続を生かして別設計した4,200 mmの参考組立を、[山中城 #67](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/67)のオフライン比較へ試験供給する。[仕様・再現手順](stage4b/west-gate-wave7.md)。第6便とは分離。4,200 mmは史実寸法ではなく、採用・本番配置は未承認。第8便候補は左右柱の実効支持高・通過域の地表根拠が山中城で照合された後の、支持高さ違いの比較用アダプタ。根拠が得られない場合は設計・制作を未決とする。


### Stage 4-B 第9便：西櫓を想定した床下架構

YAM-009の参考組立。第6便の17部材に、下から根太を受ける梁と中央支持柱を追加。二間の重複排除と高低差を別比較する。 [設計と供給候補](stage4b/timber-underfloor-wave9.md)。西櫓の史実寸法・位置・上部構造・山中城での採用は別判定。

### Stage 4-B 第10便：床組の根太と回転拘束

[Issue #76](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/76)。YAM-009の第9便を対照とし、根太は原寸再利用、中央受け梁だけ肩付きに派生した参考架構を比較。[設計と供給候補](stage4b/timber-joist-restraint-wave10.md)。剛体・指定変位の範囲で横滑りとねじれの拘束を検査し、浮上や実物強度は別判定。山中城への正式供給・採用は未承認。

### 櫓の参考模型：完成優先でつなぐ暫定順序

旧節の「正式供給未承認」は当時の履歴。第10便は [山中城 #72](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7392756456) に公開固定版 `cf6df620650a4d24d0727f5f9d215f384b76a3c4` の正式供給票を記録済み。史実・現地採用・設置位置は別。

|順序|出口の目安|
|---|---|
|第11便|[#78](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/78)：外周支持・根太端、床組を一区切りとし上部柱の座標・荷重経路を引き継ぐ。|
|第12便|[#83](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/83)：[上部柱・横梁・桁と開口床板](stage4b/timber-upper-frame-wave12.md)。|
|第13便|[#85](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/85)：[参考小屋組](stage4b/timber-roof-frame-wave13.md)。第12・13便とも公開・山中城へ正式供給済み。|
|第14便|[#87](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/87)：[垂木・軒側支持](stage4b/timber-rafter-eave-wave14.md)。[正式供給票](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7435907492)。|
|第15便|[#89](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/89)：[野地・交換用板葺・棟・けらば](stage4b/timber-roof-skin-wave15.md)。[正式供給票](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7438785238)。|
|第16便|[#91](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/91)：壁・妻・出入口・採光窓の参考模型。割付と通し柱・筋交い・貫を比較。正式供給・採用は未承認。|
|第17便|[#93](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/93)：[梯子・床開口・昇降経路](stage4b/timber-ladder-wave17.md)。第16便固定Draftに積む参考案。|
|第18便の当初候補|出入口の扉・窓の建具・床開口の蓋と開閉機構。|
|第18便の比較記録|[#100](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/100) の[床開口5案](../research/wave18-floor-opening/README.md)。第17便の梯子・床開口を参照し、A（常時開口）を比較上の暫定参照、B〜Eを比較専用とした。扉・窓建具、蓋の開閉機構、実物安全、正式供給・採用は引き続き別判断。|
|第19便候補|西櫓全体の統合・建築模型としての完成。配置、地形接続、正式採用は別判断。|
|完成後|詳細仕口、内部空間、施工技術と新資料に基づく派生型の研究・改良。|

便番号は暫定。未解決事項は①上部架構制作を妨げる重大な問題、②暫定仕様で対応する問題、③完成後の詳細研究に分ける。歴史や強度のUNKNOWNは記録し、暫定採用と実物保証を混同しない。第12便以降の着手、Draft解除、マージ・公開をここで承認したものではない。

[需要台帳](../assembly/stage4a/yamanaka-demand.json)の第12〜15便の候補欄には提出時の状態を残している。後続の正式供給は上表の記録を参照する。第16〜18便の参考模型・比較資料は、正式供給・現地採用・西櫓の第1次技術完成の判定と分けて扱う。
