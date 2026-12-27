# Stage 4-B 第17便：梯子・床開口および第18便への接続（YAM-009）
Issue #93。第16便 Draft #92 の HEAD 707f668db6b286b1c655e2454577aa47fb93338f、tree 6ed53a3f46d91b42cebbff9e7113e9f0f1ffd2e6 に積む作業。親Draftの正式受入はHOLD。main・本番・正式供給に変更を加えない。

- [史料と推定](timber-ladder-wave17-sources.md)。
- [実CAD対照表・人体検査原票](../../cad/stage4b/timber-ladder/cad-report.json)、[接続仕様](../../cad/stage4b/timber-ladder/ladder-interface.json)。FCStd・STEP・Blender/GLBとSHA一覧は同ディレクトリ。
- 下部Z0は地盤の模型基準。下階の完成した床ではない。上階床はZ3300。120 mm段差模型でも梯子脚の点は局所Z0を仮定している。実地への位置合わせ・支持・階段・落下防止と運用は別途検証する。
- 開口の検討：400×530 mmの旧探査案、拡大620×590 mm（x180〜800、y210〜800）、600 mmの床板割付方向案、補助材なし、傾斜83°・88°・62°占有比較。62°は急階段の水平投影を比較する直線CAD代用で、実階段完成模型ではない。600 mm割付案も体積を測った比較止まり。梁・根太には手を加えず、該当する床板だけ既存を残して派生部材で置換。補助材は空間・面接触の模型で、実物の荷重伝達証明ではない。
- 採用比較：床板の切欠き620×590 mm／83°。切欠き全体が空いた有効開口ではなく、北側に梯子側材が入る。左右側材外幅490、踏桟の正味幅380、軸に沿う踏桟ピッチ約251.9（鉛直250）。採用根拠はCAD上の支持面と通過可能な人体包絡を両立し、現行架構に切込を入れないこと。地盤基準面から支え板40 mm、側材の始端Z40から床上端まで3260 mm。寸法史実とはしない。
- 人体：小柄・基準・厚着/携行想定を同じ折れ線経路に乗せ、入口から脚元、昇り、床移乗の模型との体積干渉を約28 mm以下間隔で確認。手・足の踏桟/側材との意図した接触は除外し、梁・根太・壁・梯子に対する胴体・頭部は比較。関節の逐次運動、足の順番、手の実際の握り、動的な安全、荷重、最小安全寸法は証明しない。
- 第18便：北側軸候補、閉蓋の基準箱と可動領域はインターフェースで分離。可動範囲は候補。矩形の面一蓋をいま置くと北寄りの側材と最上段に当たるため、そのまま採用不可。切欠き、かさ上げ、梯子上端の再配置のいずれかを第18便で比較し、閉開状態と横切り経路を再試験する。溝/ラッチや蓋の回転中の干渉は未確認。開放時に梯子・人の経路を保持することを次便の条件とする。出入口扉・窓は第16便の局所座標を継承。第19便で西櫓全体の統合模型を仕上げ、山中城での採用・地形接続は別。家具等は3d-object-workshop側の供給候補。

## 再生成と環境
Work Cloud Debian 13、FreeCAD 1.0/OCCT、Blender 4.3、Node。FreeCAD出力は部材別の編集可能なBRep、寸法の改版は生成スクリプトが正本の一部。FCStd/STEP再読込、GLB/Blender再読込、寸法と部材、色の整合を分ける。CAD Z-up mm／V2 Z-up m／GLB Y-up `(X,Z,-Y)/1000`。既存CADのハッシュを検査し、上書きしない。

```sh
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 scripts/stage4b/wave17/native.py /path/to/new/output
blender -b -t 2 --python scripts/stage4b/wave17/mesh.py -- /path/to/new/output
python scripts/stage4b/wave17/manifest.py /path/to/new/output
blender -b -t 2 --python scripts/stage4b/wave17/views.py -- /path/to/new/output /path/to/images
```

## 第16便残件の参照
[固定レビュー](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/92#pullrequestreview-6206636720)と[Actions Reliability Lab追補](https://github.com/tetsujisugimori-coder/github-actions-reliability-lab/issues/2#issuecomment-7447049122)。第15便の正常原票と第16便の失敗原票の比較で、旧Stage 3-A関連32配信資産・旧試験・主要依存は同一。初回Windows接続切断の原因帰属はUNKNOWN。初回公式失敗ZIP約179 MBと前回の独立再取得物の全バイト比較は一致。旧初回CADの独立再取得はBLOCKED、サービス保持保証UNKNOWN。第17便によって第16便の判定を上書きしない。
