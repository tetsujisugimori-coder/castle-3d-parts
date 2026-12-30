# 第7便：西木戸口・柱芯4,200 mmの水平比較用組立

[城郭パーツ Issue #69](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/69)／[山中城の需要・供給起点 #67](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/67)。基準 main `5dc3046bc6f7ca7375a4482c98ed7164f8c37ee9`、tree `3eefd5a6f3fbc07c916f826a2f135f6c41ae7e85`。第6便 #68 は既にこの基準へ統合済み。第6便のブランチ・CAD・供給記録は変更しない。

## 判定範囲

- 組立識別子 `YAM-WEST-GATE-COMPARISON-D4200`。設計根拠は参照模型 D。4,200 mm は推定 C に合わせるための**比較設計値**で、発掘実測・史実寸法ではない。
- 名目水平配置・離散開閉のみ。木材・仕口・荷重・抜け止め・実公差・連続掃引・標高・地表干渉・歴史形状の妥当性は受入外。山中城での比較試験は別作業、正式採用・本番配置は `NOT_AUTHORIZED`。
- D1単体を基準とし、支持を含むD2の同間隔版を補助基準にする。D4200は支持付きなので、D1と異なる点は柱芯間隔だけではない。

## A/B/C の選定

| 案 | 既存配置の流用（D2の31配置を分母） | 新規型式 | 閉鎖・接続 | 判断 |
| --- | ---: | ---: | --- | --- |
| A：同一部品を左右200 mm内側へ平行移動 | 31/31候補 | 0 | 同高の横桟が360 mm重複。既存横架材の座も柱芯と合わない | 不採用、負対照 |
| B：六枚を等幅化し横桟・横架材を変更 | 14/31 | 3 | 六枚を名目236.666… mm、隙間各20 mmで揃えれば全体幅1,520 mm。全12配置が派生板となり、実CAD・開閉は未評価 | 検討のみ |
| C：内端だけを調整。横桟・横架材を変更 | 24/31（77.4%） | 3 | 既存270 mm×5と新70 mm×1を各葉に使用。柱・軸受・支持部は剛体の位置移動のみ | **採用：比較の目的に集中** |

Cの別案として、既存270 mm×4と170 mm×2でも同じ葉幅を作れる。70 mmの細板が実構造に適切かは未検証で、強度や仕口が必要なら次便の候補。基準の 40 mm を維持するために板・金物を一律拡縮したり、確認できない公差で帳尻を合わせたりしない。

## 名目寸法と座標

| 寸法（mm） | D1／必要時D2を併記 | 4,200 mm比較 |
| --- | ---: | ---: |
| 柱芯／柱内面間／回転軸間 | 4,600／4,300／4,000 | 4,200／3,900／3,600 |
| 門柱断面・高さ | 300×300×3,000 | 同じD1原本 |
| 各葉の板材外幅／高さ／板厚 | 1,720／2,850／130 | 1,520／2,850／130 |
| 板構成（片葉、間隙20 mm×5） | 270×6 | 270×5＋70×1 |
| 横桟（長さ×奥行×高さ、上下各1） | 1,850×170×150 | 1,650×170×150 |
| 閉鎖時の左右横桟の離隔／板端の離隔 | 40／170 | 40／170 |
| 上部横架材 | D1なし・D2は5,500×390×390 | 5,100×390×390 |
| 床面仮基準からの板下端／柱上端 | +20／+3,000 | 同じ |
| 支持面（柱下／柱脚台下／仮基礎下） | D2: 0／−150／−350 | 同じ |

右手系。原点は門中央の仮基準面、+Xは左から右、+Yは開放方向、+Zは鉛直上。柱芯 Y=200 mm、D4200の軸は (−1800,200)・(+1800,200)、D1は (−2000,200)・(+2000,200)。いずれもZ軸、軸受基準高さ400・2,100 mm。CADは Z上 mm、配置・ポートは Z上 m、GLBは Y上 m、基準変換は `(x,y,z)_CAD → (x,z,−y)_GLB / 1000`。左開は+角、右開は−角。上部材原点 (0,200,3000) mm、座は局所 X=±2100 mm。基礎下面を現地に置く標高は定めない。

閉鎖状態の配置・接合の正本は [工房v2例](../../assembly/stage4b-wave7/example.json) と [部品カタログ](../../assembly/stage4b-wave7/catalog.json)。ポート一致は寸法上の接続契約で、幾何・荷重検証の代用ではない。閂・案内・受け・戸当たりは別組立で、4,200 mmモデルへのそのままの接合や作動は未確認。登録・供給の対象に含めない。

## 資産と供給

- 新規3型式／7配置：`YAM-WEST-BOARD-4200`（2）、`YAM-WEST-RAIL-4200`（4）、`YAM-WEST-LINTEL-4200`（1）、すべて `D4200`。
- 再利用6型式／24配置：D0板（10）、D1柱（2）・軸受（4）・ピン（4）、D2柱脚台（2）・仮基礎（2）。D4200合計31配置・14接続。基準D1は26配置・8接続。
- D1正本固定：公開コミット `8f07c93ce0ed9a68dcae03d0debb5fd21ba43e6d`、tree `3cbd845807f63f3819b91ba90493e41d24197697`。[D1設計・再現手順](https://github.com/tetsujisugimori-coder/castle-3d-parts/blob/8f07c93ce0ed9a68dcae03d0debb5fd21ba43e6d/docs/stage4b/west-gate-wave2.md)・[D1ハッシュ](wave2-SHA256SUMS)。D2原本は `c2f2ed8f5170d372208d739276eb0bca4d5c110a`／`a1a81970fda151a06a2748c540d9a1339b826bfb`、[D2ハッシュ](wave3-SHA256SUMS)。
- 新規 [FCStd・STEP・GLBと個別マニフェスト](../../cad/stage4b/west-gate-wave7/)・[Blender](../../blender/stage4b/wave7/)・[供給ハッシュ一覧](wave7-SHA256SUMS)。D1/D2資産を新しい場所に複製しない。固定比較版のコミットとtreeは自己参照を避けるためDraft PRと #67 の供給票に記す。
- 取得後、リポジトリルートで `sha256sum -c docs/stage4b/wave7-SHA256SUMS`。工房には固定例を開く。v2の回転はYAWの90°刻みのため中間角はCAD検査記録で比較し、保存形式は拡張しない。CAD/GLB単体は、開発環境に依存せず対応ビューアーから再読込可能。

## 再生成・受入

再生成は原本を上書きせず新規の検証用領域で行う。CAD/STEP/Blender/GLBの同等性は再読込で判定し、再生成バイナリのタイムスタンプ等による差と、配布原本ハッシュ照合は別。

[生成・検査スクリプト](../../scripts/stage4b/wave7/) と [Node契約試験](../../tests/stage4b-wave7.test.mjs) を参照。個々の結果は、固定版のDraft PRにローカル／正式CI／独立追試として区別する。

### ローカルCAD・配信確認の再実行（読み取り側）

Debian 13／FreeCAD 1.0.0・OCCT 7.8.1／Blender 4.3.2／Node.js 24.22.3。下記は Debian 配置例。別環境は FreeCAD の Python モジュール所在に合わせる。

```sh
OUT="$(mktemp -d)"
export PYTHONPATH=/usr/lib/freecad-python3/lib
export LD_LIBRARY_PATH=/usr/lib/freecad-python3/lib
sha256sum -c docs/stage4b/wave7-SHA256SUMS
/usr/bin/python3 -B scripts/stage4b/wave7/native.py --mesh "$OUT/native-mesh.json"
blender -b --python-exit-code 1 --python scripts/stage4b/wave7/mesh.py -- check "$OUT/native-mesh.json"
/usr/bin/python3 -B scripts/stage4b/wave7/manifest.py
/usr/bin/python3 -B scripts/stage4b/wave7/dimensions.py --out "$OUT/dimensions.json"
/usr/bin/python3 -B scripts/stage4b/wave7/sweep.py --out "$OUT/sweep.json"
node --test tests/stage4b-wave7.test.mjs
blender -b --python-exit-code 1 --python scripts/stage4b/wave7/render.py -- "$OUT/views"
```

形状を作り直すには、検証用複製で新規3型式の生成対象を含まないディレクトリを準備し、`native.py --generate --mesh <未存在の出力>`、`mesh.py -- generate <tessellation>`、`manifest.py --generate`、`node scripts/stage4b/wave7/build-catalog.mjs` の順で実行。固定配布ファイルをこの操作で置き換えない。ブラウザ版は静的配信用ビルド `node scripts/build-stage2d-site.mjs` を使い、ローカルHTTPで通常工房 `/stage4a/workshop/` または比較展示 `/stage4b/wave7/exhibit/` を開く。外部通信なしで使うには、`three@0.180.0` を事前取得し、`node scripts/stage4b/wave7/offline.mjs /path/to/node_modules/three /new/output` でローカル専用コピーを作る。コピーを受け取った側では `python -m http.server 8716 --bind 127.0.0.1 --directory /path/to/output` 等で配信してルートを開く。HTMLファイルを個別にダブルクリックする手順ではない。公開用 dist のデータや CDN 設定は変更しない。

### 幾何検証の読み方

実STEPで11固定姿勢（閉鎖、片側30°二種、両側30/45/60/90°、非対称4種）を全ペア評価。5°刻みの独立左右開放を追加し、動く葉どうしは左右の直積、固定部への干渉は該当する葉の角度を走査する。D1は325部材ペア・38,485組、D4200は465部材ペア・40,425組。意図しない接触・体積交差はサンプル内0。指定接触は固定姿勢ごとに32／38、指定外最小離隔2 mmは軸受・ピン。距離判定0.001 mm・体積判定0.001 mm³は検査の閾値で、OCCT誤差保証ではない。

故障対照：A案の同高横桟重なり360 mm・9,180,000 mm³、別の1 mm重なり25,500 mm³、1 mm支持隙間、4 mm軸偏位、10°軸傾き、元CADと異なる同外接寸法の派生形状、ポートずれ・誤単位・不正部品ID・壊れたv2保存。既存の未変更軸受・ピン・支持原本の出所を固定する。連続無干渉、公差、地形適合・物理的安全はUNKNOWN／NOT_TESTED。

### 引継ぎ段階

| 段階 | 状態の根拠 |
| --- | --- |
| 部品制作 | 新規3型式の原本・派生・ハッシュとケース一式をこのブランチに固定 |
| 試験用供給 | Draftの固定SHAとtree・原本取得方法を #67 に別途記録して成立。公開供給ではない |
| オフライン再現 | 上記の再読込／配置契約。受領側の再現結果は山中城作業で記録 |
| 山中城側比較試験 | NOT_TESTED（このリポジトリで現地地形とは干渉検証していない） |
| 正式採用／本番配置 | NOT_AUTHORIZED |
