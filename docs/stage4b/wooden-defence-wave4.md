# Stage 4-B 第4便：木柵・簡易木戸の組立参考模型

対象は [Issue #61](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/61)、YAM-006/007。
基準 Git commit `c2f2ed8f5170d372208d739276eb0bca4d5c110a`、tree `a1a81970fda151a06a2748c540d9a1339b826bfb`。
#60 は第3便の記録更新であり、このブランチには取り込まない。西木戸口D0/D1/D2の原本・配置・公開経路はそのまま。
組立識別子は `PAL-GATE-REFERENCE-D`、データは `assembly/stage4b-wave4/` の部品定義・元配置・v2保存例。
原本・変換物・図面・監査の固定SHA-256は [wave4-SHA256SUMS](wave4-SHA256SUMS)。

| 区分 | ID・版 | 寸法・構成の要点 |
| --- | --- | --- |
| 再利用 | PAL-ASSEMBLY 改訂B0、U01（カタログID PAL-U01） | 1区画4.950 m幅、柱高2.2 m。柱5・横材2。U02および木柵改訂B1/B2は配置に含めない。 |
| 再利用 | GATE-SIMPLE-01 stage3a-fixed、B0姿勢 | 上横材・左右柱・扉・模式軸・左右接続材の7部材。外幅2.100 m、最大高2.350 m、開口1.200 m。固定材を作り直さない。 |
| 比較の再利用 | GATE-SIMPLE-01-B1 / -B2 | 既存のB1 45°とB2 90°のCAD・GLB。木柵改訂とは別の識別体系。回転アニメーションではない。 |
| 新規 | 組立データと検査のみ | 新規制作した物理部品・CAD原本なし。両側接続材は木戸の既存部材。 |

配置の単位はm、右手系Z上・木戸中央を原点、組立の左右はX軸。GLB表示変換は既存工房と同じ `(x,z,-y)`。
初期配置は #48/#49 の F01/G01/F02（X=-3.525/0/+3.525 m）。上横材ポートは木柵ローカルX±2.475 m・木戸X±1.050 m、Y=-0.1245 m、Z=1.46666666666667 m。接続端の外向きは±X、同一タイプ `upper-rail-end-v1` で対向する。部材を磁着・固定・支持できるという意味ではない。任意の工房配置は従来どおりアンカー契約だけを確認する。
既存のポート合わせでF03を右隣に +8.475 m、F02から4.950 m間隔で追加。F03左ポートとF02右ポートで3接続になる。反対側への追加、組立同士の直列・コーナー配置も検討できるが、今回のCAD検査は右側直線1区画のみ。接合工法、地盤、コーナーの離隔と連続運動は別検証を要する。

CAD検査は保存姿勢（0°・45°・90°の標本各210組）と0°右延長（378組）でFCStd/STEP配置から距離・共有面積・交差体積を計測。門接続の上横材対は各8,316 mm²で面接触、終端柱とは辺接触。延長継ぎ目は柱面330,000 mm²、上下横材の各8,316 mm²、縁4組。同名の材が面接触しても一体化や仕口は認定しない。測定スクリプトは離隔1 mm、1 mm内側への侵入、寸法外枠を変えない形状欠損を負対照とする。数値許容差は距離1e-6 mm、体積1e-3 mm³、面積1e-4 mm²。計算誤差上界や数学的包含証明ではない。

CAD原本の形状と再読込STEPを1部材ずつ対応させ、両体積と共通体積および外接範囲を検査。BlenderとGLBはCAD由来の面・頂点・体積との比較から、箱と模式軸の限られた形状を検査する。模式円柱はポリゴン近似で、円柱の体積は0.3%内。箱の同一外接範囲での角改変はどちらの形式でも拒否する。
設計値は推定C復元や史跡の実測値ではない。[木戸の根拠区分](../stage3a/research-boundary.json)・[旧接続監査](../../cad/stage3a/generated/connection-audit.json)を参照。再利用部品の史実形状・寸法・仕口、実物強度、安全性と実Solid安全性は UNKNOWN。GUIネイティブ操作、現地適合、実機Safariは NOT_TESTED。山中城側の採用・配置は NOT_AUTHORIZED。YAM-008は既存需要と [#46](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/46) による調査のみ。閂・案内・受け・戸当たりは追加・変更しない。

再現：`node --test`、`node scripts/build-stage2d-site.mjs`、`node --test scripts/stage4a-pages-check.mjs`。
`sha256sum -c docs/stage4b/wave4-SHA256SUMS`、`node scripts/stage4b/wave4/poses-json.mjs > /tmp/poses.json`。空の作業用出力先を作成し、FreeCAD Pythonオフスクリーンで `native.py /tmp/poses.json <out>`、Blenderバックグラウンドで `mesh.py -- <out>/cad-mesh-reference.json`。操作とローカルCDN依存固定は `scripts/stage4b/wave4/browser.mjs`、正式原証拠は各CI run/attemptの原ZIP・ログ（HEAD / tree、SHA256SUMS、CAD観測、スクリーンショットを含む）。原本の恒久保存・外部再取得は別に記録する。

作業環境：Work Cloud Linux x86_64（Debian 13、Node.js 24.22.3、FreeCAD 1.0.0 / OCCT 7.8.1、Blender 4.3.2）。正式CIは別環境で検証し、ランの実測値はDraft PR側に記録します。
