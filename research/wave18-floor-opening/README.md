# 西櫓 第18便｜床開口の比較（YAM-009、試作D）
 
[制作需要 #93](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/93)。親は[第17便 #94](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/94)の `901abbdc8b0e23e6ab7ec536bb513af64a43c966`／tree `256186ac24e88dd90ff40ba827378fdaba7151de`。第16便 #92 → 第17便 #94 → 第18便の参照順。設計原則 PR #96 とコード・資産の依存なし。受入時の設計原則との照合は別。正式CI・正式供給・公開は今回の研究候補には適用していない。

## 採用範囲

**A：常時開口を暫定参照とし、蓋を新設しない。** 確認範囲は模型の幾何と有限姿勢。南側に離脱するW17の動線、梁・根太・床板・梯子・受け材の切断なし。開口620×590 mmは床板の名目切欠き（CAD座標 x180–800、y210–800、床基準 z3300 mm）、梯子の投影を差し引いた実効開口ではない。下部z0は地盤の基準面で完成床ではない。通常工房で用いるのは既存W17のIDと資産だけ。W18比較部品をv2で配置可能なカタログに登録せず、既存利用者の保存・部材の置換は行わない。

|案|Work Cloud実CADの比較|通行・施工・保守の判定|
|---|---|---|
|A 常時開口|新規0部材、梁・根太無加工。一間110・二間157・段差120 mm版110立体、5,995／12,246／5,995の部材対を幾何選別し意図しない干渉0。|3変種で小柄・基準包絡の進入・昇降・離脱は全段階通過。大型包絡は既存下部支持柱と干渉。転落対策・現地固定不可知。新規施工・開閉操作なし。|
|B 両側の低い囲い|柱4、上部横材2。床接触各4,225 mm²、部材間接触各4,225 mm²、既存部材との重なり0。上端z4065 mm。|基準包絡はAと同じ。東西のみ、南北は閉じない。柱脚の横方向固定・横荷重・転落防止機能は未試験。床表面との接触だけでは成立しないため候補止まり。|
|C 取り外し候補・上載せ木蓋|上載せ板と置き材2本。静置で体積交差0、梯子15 mm離隔、床上40 mm。左右の受け面20,650／17,700 mm²。|置いたままでは基準包絡が昇降・離脱できない。持ち上げ・収納・脱落止め・人が載る用途は検証外。|
|D 回転式の単板対照|面一板、Y=800・Z=3300 mmの仮想軸回り。0〜90°の11姿勢で閉位置529,000 mm³干渉、90°のみ重なり0。|ヒンジ金物・折り畳み・連続掃引・留め具は未設計。閉じられない具体案を落としただけで他の回転式を否定しない。|
|E 梯子と開口の位置調整|開口・受け材を固定し、梯子本体を南へ75 mm移す試作。固定側への新規体積交差0、左右とも既存上端受け接触0 mm²。|移動単独では支持を失う。新しい受け材を設計した案や他の移動量は未評価。支持なしのまま採用しない。|

同じ寸法条件で3変種の比較を実施。Aは各233姿勢の簡略包絡。支持面・重なりと、壁窓・出入口の建具、下階床、上階への実人体離脱、耐荷重は別。防御上の利点や当時の使い方は史料から確定しない。転落防止が必要な実用途を正当化しない。

## 史料

[三島市の発掘調査の成果](https://www.city.mishima.shizuoka.jp/page/1301.html)の西櫓と、[第17便の史料台帳](../../docs/stage4b/timber-ladder-wave17-sources.md)を継承。松江城の小屋裏点検口と片引き板戸は通常動線とは用途が異なり、姫路城南御廊下の階段吹抜けも西櫓の蓋の実証にならない。[松本市の現存階段解説](https://www.city.matsumoto.nagano.jp/soshiki/135/4118.html)と[姫路市の二の渡櫓資料](https://www.city.himeji.lg.jp/castle/0000015809.html)も急な移動や床の開口の比較に限る。山中城の階数・梯子・蓋は未確認。Aは史料の空白を新仕様で埋めず、既存模型に部品を足さない比較上の選択。

## 実行・再生成

Work Cloud Debian、FreeCAD Python 1.0.0／OCCT 7.8.1、Blender 4.3.2、Node 24。FreeCADで名前付きBRep・面接触・干渉を計測し、各FCStd・STEPを再読込。BlenderでCAD tessellationの寸法を再照合し、blend／GLBを再読込・5 mmずれ負対照を実施。比較GLBは研究用、Aの工房正規配布物は従来W17。投影HTMLは元CADメッシュの静止図を切り替えるもので、3D回転や実歩行の試験ではない。Windows／iPhone実機は未試験。

```sh
PYTHONPATH=/usr/lib/freecad-python3/lib /usr/bin/python3 research/wave18-floor-opening/native.py ../w18-cad
blender -b -t 2 --python-exit-code 1 --python research/wave18-floor-opening/mesh.py -- ../w18-cad ../w18-mesh
python3 research/wave18-floor-opening/views.py ../w18-cad ../w18-views
PW_MODULE=/path/playwright/index.mjs W18_CHROMIUM=/path/chromium W18_WEBKIT=/path/pw_run.sh node research/wave18-floor-opening/browser.mjs ../w18-views/West-Tower-Floor-Opening.html ../w18-browser
node --test tests/stage4b-wave17-web.test.mjs
```

3変種についてW16目録に記載された各4種類のファイルのハッシュと、再生成W17名付きBRepの境界をW17目録と照合する。旧W18試作 `d56870b0fc0ca646da720e7d1bba961cce752a78` は[比較記録](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/93#issuecomment-7470446830)を引継ぎ、今回のCは別生成で旧ZIPとバイト同一ではない。既存資料・旧失敗原票を上書きしない。GitHubの本PRには再生成コードと判定を記録し、大きい編集正本・配布物・実行原票は本人用保管。最終受入は別工程。

## 建築全体の棚卸し（N、2026-12-07 JST）

|工程|部材・状態|次の扱い|
|---|---|---|
|第6便 [#68](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/68)|柱・梁・一間床架構、main統合済。|西櫓に向けた参照原本として第9便以降で再利用。独立の第6便供給票は未照合。|
|第7・8便 [#70](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/70)／[#72](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/72)|門の柱芯・交換式柱脚、main統合済。|西櫓の直接依存ではない。現地基礎と混同しない。|
|第9〜11便 [#75](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/75)／[#77](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/77)／[#80](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/80)|床下・中央受け梁・根太端と外周支持、main統合済。|第10便の供給票は[山中城 #72](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7392756456)。第9・11便の個別票はここでは未照合。|
|第12〜15便 [#84](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/84)／[#86](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/86)／[#88](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/88)／[#90](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/90)|上部柱梁・小屋組・垂木と軒・板葺屋根、main統合・供給済。|固定版の[第14便](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7435907492)・[第15便](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7438785238)を参照。地形への載せ替えは山中城側。|
|第16便 #92／第17便 #94|壁・妻壁、開口枠、大型包絡を除く梯子動線・上階開口・受け材は制作済み受入待ち。|完成床・動く建具ではない。未統合のため正式供給待ち。|
|第18便（今回）|上階開口のA〜E実CAD、A暫定比較・B〜E比較専用。|蓋・囲いを必須としない。固定具・可動機構・強度・現地安全は後続。|
|次の必要部材|下階入口の建具、下階地盤と段差の接続、上階の観察用動線。窓建具は用途確認。|**次便は第16便の戸口を固定してから、扉の付け根・床または敷居との干渉を詰める。** 窓建具、下階内装、固有地盤基礎は別条件。大型包絡の干渉を残件として明示し、荷物を持つ経路を勝手に保証しない。|


