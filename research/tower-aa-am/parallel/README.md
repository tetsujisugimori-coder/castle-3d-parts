# 汎用木橋 A/B/C 第2次（AH/AI）
研究模型・現地未採用。寸法、耐荷重、実物の支持・施工を承認する文書ではない。

## 開く
展開したフォルダの `START-BRIDGE.cmd` または `index.html`。展覧はローカルのHTML/JSだけ（Python・通信不要）。FreeCADは編集時のみ。iPhone Safari実機・Windows実機・正式CIは別結果。ブラウザで「左右視点」「分解表示」「支持」「縦断」を選択できる。立体図はCAD座標からのSVG投影で、GLBをブラウザで再生した試験ではない。GLB/STEPは別供給候補。

## CADと機械的境界
- 固定旧版 [城郭パーツ #106](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/106) HEAD ac933e84f1488e99157d37d2ce81d4a5f1836b7c。A 7,600×1,200 mm（端支持2列）、B 19,630×1,450 mm（中間支持1列）、C 18,130×1,550 mm（中間1列＋端の受けブロック）。全て参照寸法。新案は別資産で旧CADを上書きしない。
- FreeCAD Spreadsheet「編集表」で Span・DeckWidth・GirderDepth/GirderWidth・DeckThk・片側ずつの Leg_n_n・SideGap 等を変更できる。初期生成時の板枚数と支持列・接続の分類は型式別トポロジーで、表の参考 PanelCount を触っても再配置はしない。全体変更時には必ず干渉、意図した接触、幅内支持を再検査。90°回転や材料変形はモデル化していない。
- 形状・鉛直接触・一部無荷重運動の実CAD検査。1kNの仮想集中入力・隣接支承の単純支持モデルで非負反力、鉛直合計と両軸まわりのモーメントを算術照合した。連続桁の剛性・個々の実反力・根固め・せん断・引抜き・転倒を評価しない。横ガイドは±3mmの横移動 envelope の幾何上の止まり。横桁との接合、抵抗力、縦移動と浮上は未証明。筋交い・高欄は仮定しない。ガイドなし対照と横移動の±側の衝突を分けた。
- 留め具なしの D00 を上方向へ500 mm連続掃引。板を外す前の桁持上げは干渉を検出、全板を除いた場合のG0は連続掃引可能。分解表示、無荷重の幾何経路、荷重保持・仮支持を混同しない。

## 地形・山中城への照会事項（根拠を確定してから再測）
旧R6段差列は #106 の旧モデルの数値。新R8「中心の端の高さを合わせる」は R6 参考測線を踏襲し、モデルを横桁位置で地表に押し付けず、上端面の中心をつなぐ高さ関数を仮定。R8公表旧比較のA約65 mmは模型上端線対旧CSV地盤点の中心侵入で、部材幅と桁厚を含む本測定の桁下面最大干渉とは別。R6段差との改善率を算出しない。橋端は起点/終点、横3地点を別に記録。桁と支持座は実CADの footprint を無改変DEMの三角面にクリップして全重なり領域の標高差極値・±10mm帯の面積を計算。10mmは比較器の名目幅のみ、地形精度や実支持の推定には使わない。1m先地形を中心線のみ抽出するが、取付路の立体模型・通行・地盤は未成立。
 
山中城側へ確認する入力：架橋位置と両岸接点（同一座標系・標高基準・測定誤差）、方向・橋長・有効幅、土橋接点と法面、支持位置と地盤調査、通路・切盛土・排水、発掘原図/現代整備図区分、展示許容範囲。いずれも新部品の正式供給や現地採用の指示ではない。

[三島市・環境整備事業](https://www.city.mishima.shizuoka.jp/page/1301.html)の発掘成果は本丸西堀の土橋切断と複合形態の可能性を述べる。四本柱痕を確認した本丸北堀・北条丸西堀から位置や構法を移さない。[三島市・再整備事業](https://www.city.mishima.shizuoka.jp/page/2118.html)は現代整備。[R8来歴](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/blob/7c51e8759ead0cb20242524e0ea3c9e76617dc31/research/r8-study/PROVENANCE.md)では発掘実測原図、両岸基準点、歴史的支点/橋長は未確定。Atlas [#86](https://github.com/tetsujisugimori-coder/historical-source-atlas/pull/86)は史料台帳であり、測量ではない。

## 再生成
Debian Work Cloud、システム Python／FreeCAD 1.0.0 (OCCT)、手元の固定 R8 ZIP のみ読取。元地形データを複製配布しない。AH/AI担当が下記を実行し、制作と再審査を分離する。
```
/usr/bin/python3 build.py out
/usr/bin/python3 terrain.py out --r8-zip ../exact-r8-delivery.zip
/usr/bin/python3 transfer.py out .
```
R8 ZIPがないときは既知SHAの共有 honmaru-A.glb を `--dem-glb` で指定し由来の弱さを明示。両入力がない場合、6件の仮想地盤対照のみで、山中城の実デジタル地形比較は NOT_RUN。
