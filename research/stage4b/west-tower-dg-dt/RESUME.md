# DG〜DT 再開
1. 旧確認ZIPの全体SHA-256と目録を確認する。新規作業域に `old`、`out` を作り、旧ZIPを `old` に展開する。前版・納品済み版に書き戻さない。
2. このキットの `source/compare.py`、`source/detail.py`、`source/revise.py` を比較用作業域にコピーする。Debian 13 の FreeCAD 1.0.0 (OCCT 7.8.1) とシステム Python 3.13 系を利用する。Python に FreeCAD のライブラリをロードできる環境が必要。Windowsでの単純閲覧には不要。
3. 比較用作業域で `PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 compare.py ./old ./out` を実行（引数は絶対パス推奨）。STEP再生成、保存・再読込と別バイト再取得は別検査。
4. 追加の局所解析・修正スクリプトは前工程の固定出力を依存とし、手順と条件はスクリプト先頭・作業ログを読む。試験の初回失敗を消さず、再走査結果を別に保存する。
5. `source/build-viewer.py --prior ./old --candidate ./out/DG-DT-CAD.json --module ./modules/Module-Verification.json --output ./viewer` を実行すると、同じ入力から別作業域に操作版と静的版を生成する。
6. `modules/MODULE-README.md` はFreeCAD内での式連動と外部生成との違い、BlenderのGLB読込みおよび各出力の操作方法を記載。人体外形交換の検証は `source/test_exchange.py`、支持・連続経路・STEP・GLBの独立検査は `review`。
7. `source-history.bundle` はGitHub研究ソース履歴。CAD/STEP/GLBなどの保全は別。新規作業域で `git clone source-history.bundle repo` とし、`git rev-parse HEAD HEAD^{tree}` をFIXED.txtの値に照合。
8. 結果の読み替え禁止：研究試験PASS ≠ 独立技術完成 ≠ 正式CI ≠ 長期保全 ≠ 史実認定 ≠ 現地採用 ≠ 供給。正式CIの承認・予算・保全条件が成立するまではDraft作成をしない。
