# 城郭3D部品ライブラリ 開発ロードマップ追補

2026-11-27 JST。2026-11-24ロードマップを置き換えず、Stage 4-B以降の提出単位と西木戸口を追補する。

1. **Stage 4-A 組立基盤**：[#47](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/47)の部品組立データ基盤、山中城向け需要台帳、工房の編集・保存・再読込、展示室と工房の相互移動を活用する。展示室の個別部品観察の役割を残す。[第1便の記録](stage4a/README.md)・[配信統合 #51](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/51)。
2. **Stage 4-B 部品を建築単位で提供**：個別のCAD試作・形状検査を許容しつつ、成果・試験・資料は建築上意味のある組立単位で提出する。第1便は [#52](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/52) の左門扉、板材6配置と上下横桟2配置。正本と配置を別管理。根拠が不足する接合は仮定またはUNKNOWNで、史実・強度・実稼働を認定しない。
3. **後続**：需要と根拠を照合後、右門扉、門柱、門全体、城別採用に分けて判断する。今便に含めない。開閉、荷重、連続運動は別研究。西櫓等の他需要は未配置・未採用のまま扱う。
4. **役割と受入**：歴史体験側は優先順位、部品ライブラリは根拠・正本・版・組立技術試験、山中城側は城内での採用・配置・公開。Draft提出→CI→独立レビュー→必要な証拠保全→明示承認の順とし、限定受入だけで公開や採用を進めない。

Stage 4-B 第2便の提出候補は [西木戸口の左右の門（D1）](stage4b/west-gate-wave2.md)。山中城での試験導入は別判断。第3便の設計・公開・供給記録は下節を参照。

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
