# Stage 4-B 第6便　柱・梁・床の一間架構

[Issue #67](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/67)、需要YAM-009（優先度3）。YAM-001〜008は先行便の供給候補があり、YAM-010は個別需要未確認。YAM-009は、[山中城の調査台帳](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/blob/3499f5a5367d29cc97774d126223be6c4ca9f793/research/stage3b2/ledger.json)で西櫓の形式・寸法・位置が未確定のため、転用可能な試作Dの床架構を1間だけ制作する。西櫓は未配置（geometry=null、placementAllowed=false）。山中城での採用・配置は NOT_AUTHORIZED。

## 組立

[設計JSON](../../assembly/stage4b-wave6/design.json)は右手系Z上、寸法単位mm。組立原点は4柱の中央・柱下端の高さ。GLBはm・Y上へ変換する。全体は幅・奥行とも2,400 mm、床上端は3,300 mm。寸法は技術試作の選択値。

| 部材 | 個数 | 寸法 mm | 配置 |
| --- | ---: | --- | --- |
| 柱 | 4 | 300×300×3,000 | 既存D1柱原本を4配置。柱芯2,100×2,100 |
| 梁 | 2 | 2,400×300×240 | 2本ずつの柱の上 |
| 床根太 | 3 | 140×1,800×180 | 2本の梁の間。根太天端を梁と同じ高さに配置 |
| 床板 | 8 | 2,400×300×60 | 両端2枚は梁上、中央6枚は根太上 |

床根太と梁の側面は接触させる。仕口や金物を仮定する前の固定姿勢で、強度・安定性・床板の支持能力は未検証。屋根・壁・架構の補強部材は形式資料が得られるまで保留。

## 原本・検証

[CAD・STEP・Blender・GLBの固定版とSHA-256](../../cad/stage4b/timber-bay/timber-floor-bay.manifest.json)。[工房v2形式の保存例](../../assembly/stage4b-wave6/example.json)は既存契約で一体配置を扱う。原本側の17部材を自由に編集する形式ではなく、部品棚・Pagesへの統合は後続工程。

Work Cloud Debian、FreeCAD 1.0.0、Blender 4.3.2。FCStdとSTEPを再読込し各17ソリッドを照合。136組で交差体積を検査し、面接触37組、体積交差0。1 mmの重なりと隙間を検出する2件の負対照を通過。BlenderとGLB再読込で17部材・204三角形、CAD座標からの転送と実寸を確認。

既存FreeCAD Pythonモジュールを指定してリポジトリルートで再生成する。出力先に新しいパスを指定する。

```sh
PYTHONPATH=/usr/lib/freecad-python3/lib /usr/bin/python3 scripts/stage4b/wave6/native.py ../wave6-check
blender -b -t 4 --python-exit-code 2 --python scripts/stage4b/wave6/mesh.py -- ../wave6-check
node --test tests/stage4b-wave6.test.mjs
```

数値照合は再生成版を検査する。固定配布原本のファイルハッシュは生成環境や日時に依存し得る。
