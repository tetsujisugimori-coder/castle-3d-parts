# Stage 3-B 通信診断：固定HEADでの実行と原票保全

Issue #43／PR #44専用。診断基盤のPASSは旧通信障害の解決ではない。障害PENDING／根本原因UNKNOWN、元PR #40 HOLDを維持する。

## GitHub Actions：default branchへの導入後

1. `Stage 3-B transport diagnostic (bounded)` の `Run workflow` で `expected_head` に対象Git commitの**40桁SHA**を指定する。
2. 実際のcheckout SHAを `git rev-parse HEAD` から取得し、手動時は指定SHAと比較。artifact名に**実checkout SHA**とrun ID／attemptを含める。起動refの `github.sha` を対象コミットと誤認しない。
3. workflowの外側15分上限、依存バージョン、専用原票（identity/results/evidence-status/transport/trace/PNG）、GitHub artifact digestを確認する。
4. 手動workflowはdefault branchへの導入後だけ使える。指定commitに診断ソースがない場合は失敗する。既存runの再実行は新しいSHAの選択ではない。

## 対象版と証拠の確認

手動起動では既定ブランチの承認済みworkflowを使用する。入力は診断専用の構成を持つ審査済みコミットに限る。ブランチ名・タグ・短縮SHA・空白付き入力は受け付けない。checkout後に実SHAを照合し、旧構成のStage 3-B用PowerShellファイルを含む版は依存導入・診断前に中止する。PR時はGitHubの検査用SHAとの一致を確認する。入力値の形式検査だけでは対象版の承認にならない。

正常は390pxのChromium reduce 3件・no-preference 1件、WebKit reduce 1件。Chromium reduceの合成遮断1件は検出器の負対照。証拠欠落はINCOMPLETE（exit 2）、証拠完備で期待値違反はFAIL（exit 1）。初期ロードのみを対象とし、Stage 3-Bの全条件試験には代用しない。

Run・attempt・Job、提出SHAと実checkout・tree・両親を記録する。公式一括原ログZIPとArtifact原ZIPを別に取得し、サイズ・SHA-256・CRC、内部目録と各traceを照合する。画像・通信記録・モデルを含む原物は本人限定の案件別領域で保全し、別担当の直接取得・隔離復元まで確認する。

## 受入境界

初回CIの履歴FAILと同一HEAD再実行PASS、合成故障は分離する。元原ZIPを上書きせず、再発時はブラウザ`requestfailed/response/pageerror`とNode`request/connection/clientError/socket`を時系列照合する。
