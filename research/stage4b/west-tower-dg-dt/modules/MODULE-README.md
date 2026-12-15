# DO / DP — 一間モジュールの限定研究

## すぐ確認する
* M1は、前工程の固定原ソースから別フォルダに再生成した対照。柱芯1,800・2,100・2,400mm、梁・関連孔・関連ピンの連動、独立ピン不変を確認。原配布ZIPを上書きしていない。
* M2は `M2-2100.FCStd` を FreeCAD 1.0.0 で開く。ツリーの `Params` → B列（mm）。`Span`・`PostWidth`・`BeamWidth`・`BeamDepth`・`RootWidth`・`RootDepth`・`RootLength`・`FitGap`・`PinDiameter` が入力。柱芯と断面、ほぞ・孔・ピンの形状と位置がネイティブ式で更新される。モデルの個別固体表示が必要なら LeftPost、RightPost、MainBeam、PinLeft、PinRight を表示し、中間工具と材料下地を非表示にする。ズーム範囲を広げると固定対照ピンも見える。
* M3は `M3-*.FCStd` の別試作。床の開口、床支持部、根太・受け替え材の幾何対照。FCStdの部材は編集可能だが、`Params` 表は入力記録であり再配置用のネイティブ式ではない。部材の数を含む変更は下記の外部再生成を使う。現行西櫓への反映はしていない。
* 各ケースの `STEP` はB-rep交換用、`GLB` は確認用。GLBはFreeCAD由来の三角形（許容0.3 mm、座標変換は (X,Z,-Y)/1000、単位m）。閲覧切替は固定CADを切り替えるもので、ブラウザ内再計算ではない。
* 寸法はすべて研究値。柱芯2,100mmは暫定設計値。1,800mm・2,400mmも史実寸法ではない。M2のほぞ底面、M3の受け条件は幾何接触で、仕口・水平拘束、荷重能力、建築安全性、施工方法の認定を意味しない。M3の床板割付・詳細金物・階段接合は未実装。GUIでの手操作および物理Windows/iPhoneは未試験。

## 再現（Debian 13 / FreeCAD 1.0.0 のシステムPython）
初回の書き出しは新規ディレクトリで実行。元の成果物の上では実行しない。

```sh
export PYTHONPATH=/usr/lib/freecad/lib
/usr/bin/python3 Build-Parametric-Bay-M1-upstream.py
/usr/bin/python3 Build-Timber-Modules.py
/usr/bin/python3 Build-Timber-Modules.py M3 M3-Custom-Example.json ./new-m3-output
blender -b -t 1 --python-exit-code 99 --python Verify-Blender-Readback.py
```

M1出典 HEAD `df3ee1f6722d60e104b3e949825afefd8351174a`、tree `b746c3b9fbd1e6ab1612b870986f9b55b6ca1a50` の research/west-tower-cs-dg/parametric/Build-Parametric-Bay.py。M2/DP実装者：west_module（ルート担当から委任、Dot Cloud、FreeCAD Python 1.0.0 / Python 3.13系、補助読戻し Blender 4.3.2）。固定試験の正確なUTCは Module-Verification.json、M1は Parametric-Bay-Verification.json。これらは実装担当の試験であり独立審査ではない。

## 検証と判定
M2は 3/3 ケース、M3は 3/3 ケース。ネイティブ保存・読戻し、別生成の幾何一致、STEP固体の外形・体積一致、GLBの構造・部材ID・メッシュ外形を確認。M3で根太割付位置と根太本数、開口矩形、前後の支持・横架材端部の接触を確認。故障対照 5/5 はピン位置ずれ、孔とピンの零隙間、ピンがほぞを貫き余肉が不足、支持材の離脱、開口位置が支持帯を侵す異常を検出。

初回のSTEP照合FAILは `Initial-Module-Verification.json` に保全。ネイティブ解析B-repとSTEP解析B-repを比較する前に、GLB作成用のtessellateを行うとCADカーネルが三角形を保持した状態で曲面の外形を照会していた。STEPとネイティブを別プロセスで先に読戻して体積・外形の一致を確認後、試験器を解析B-rep → GLBの順序へ改訂。GLBの対照基準も三角形化前の解析外形に固定した。初回結果は上書きしていない。
