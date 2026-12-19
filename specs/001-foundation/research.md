# Research: ローカルの開発基盤 (001-foundation)

調査日: 2026-12-13。「未確認」は実装時に実機で確かめる。

## R1. コンテナイメージ

- **Decision**: `pgvector/pgvector:1.0.0-pg18`、`opensearchproject/opensearch:3.10.1`、`opensearchproject/opensearch-dashboards:3.10.0`、`grafana/grafana:13.3.3`。版を固定する。
- **Rationale**: Docker Hub のタグ一覧で存在を確認した。固定すれば、取得のたびに版が変わらない。
- **Alternatives**: `latest`（再現できないため不採用）。
- **確認済み（2026-12-13）**: OpenSearch 3.10.1 と Dashboards 3.10.0 の組み合わせで起動し、Dashboards の状態が green になる。
- **注意**: PostgreSQL 18 のイメージは、ボリュームを `/var/lib/postgresql` にマウントする（`/var/lib/postgresql/data` ではない）。

## R2. OpenSearch の認証

- **Decision**: ローカルでは OpenSearch と Dashboards の security plugin を無効にする（`DISABLE_SECURITY_PLUGIN=true`、`DISABLE_SECURITY_DASHBOARDS_PLUGIN=true`）。ヒープは `-Xms512m -Xmx512m`。
- **Rationale**: ポートは `127.0.0.1` にだけ公開する。有効にすると強いパスワードと証明書の扱いが必要になり、`localdev` の既定値が使えない。
- **Alternatives**: 有効にして強い既定値を置く（設定が増える）。
- **影響**: この PC 上のプログラムとほかのコンテナ（`host.docker.internal` 経由、確認済み）は、認証なしで読み書きできる。知らない `Host` の要求にも応答するため、DNS リバインディングの余地がある（ブラウザ側で防げるかは未確認）。このリスクは受け入れ、README で停止を案内する（2026-12-13 に決定）。
- **005 への申し送り**: AWS では、`localdev` の既定値と認証なしの設定を使わない。

## R3. Bedrock のモデル

- **Decision**: 回答は `jp.anthropic.claude-haiku-5-5`（東京から呼び、推論は東京と大阪）、埋め込みは `amazon.titan-embed-text-v2:0`（東京）。次元数は 1024。
- **Rationale**: Haiku 5.5 は東京では推論プロファイル経由でだけ使え、日本向けプロファイルならデータが国内に留まる。1024 は Titan V2 の既定値。
- **Alternatives**: Haiku 4.5（単価が高い）、`global.` プロファイル（国外で処理される）、512/256 次元（003 で検索の精度を見て再検討できる）。
- **呼び方**: Haiku は Converse API、Titan は InvokeModel（`inputText`, `dimensions`, `normalize`）。
- **注意**: Haiku 5.5 は思考（adaptive thinking）が既定で有効。回答のうち text のブロックだけを取り出し、`maxTokens` は 512 にする。
- **料金（第三者の情報、未確認）**: 10 万トークン以下の入力で、100 万トークンあたり入力 0.10 USD、出力 0.50 USD。
- **初回だけ必要**: Anthropic のモデルは、利用目的の申請（コンソール）が必要。初回の呼び出しで Marketplace の購読が行われるため、初回は管理者の権限（`arxiv-admin`）で行う。

## R4. AWS の認証情報と実行場所

- **Decision**: 呼び出し確認は、ホストで `AWS_PROFILE=<名前> uv run python scripts/check_bedrock.py` を実行する。プロファイルは `arxiv-bedrock`（許可セット `ArxivBedrockInvoke`。R5 のポリシーだけを付ける）。管理者の作業には、用途ごとに別のプロファイルを使う: 予算の作成は `arxiv-budget`（`ArxivBudgetAdmin`、`docs/iam/budget-policy.json`）、利用目的の申請と初回の呼び出しは `arxiv-admin`（`ArxivAdmin`、AWS 管理の `AdministratorAccess`）。`rag-poc` とルートユーザーは、管理者の作業に使わない。
- **Rationale**: ホストなら、認証情報をコンテナに渡さずに済み、作るものも少ない。権限を分けることで、確認の手順が管理者の権限で動かないようにする。
- **Alternatives**: `~/.aws` を読み取り専用でマウントしたコンテナ（コンテナからの呼び出しが必要になる 002 以降で扱う）。
- **002 への申し送り**: botocore の `aws login` 用の処理は、期限が近いと認証情報を更新して `~/.aws` に書き戻す（`develop` ブランチの `credentials.py` と `utils.py` で確認）。読み取り専用のマウントでは失敗するおそれがある。

## R5. 最小権限の IAM ポリシー

- **Decision**: ポリシーの JSON を `docs/iam/bedrock-invoke-policy.json` に置き（アカウント ID は `<ACCOUNT_ID>`）、開発者が Bedrock 専用の SSO 許可セット `ArxivBedrockInvoke` に、これだけを設定する。許可は `bedrock:InvokeModel` だけで、対象は次の 4 つ。
  - `arn:aws:bedrock:ap-northeast-1:<ACCOUNT_ID>:inference-profile/jp.anthropic.claude-haiku-5-5`
  - `arn:aws:bedrock:ap-northeast-1::foundation-model/anthropic.claude-haiku-5-5`（条件 `bedrock:InferenceProfileArn` 付き）
  - `arn:aws:bedrock:ap-northeast-3::foundation-model/anthropic.claude-haiku-5-5`（同上）
  - `arn:aws:bedrock:ap-northeast-1::foundation-model/amazon.titan-embed-text-v2:0`
- **Rationale**: 地域の推論プロファイルは、プロファイルと各リージョンのモデルの両方の許可が必要。
- **Alternatives**: `AmazonBedrockFullAccess`（FR-011 に反する）、Terraform で IAM を管理（許可セットは 1 回の手作業で足りる）。

## R6. 予算通知

- **Decision**: Terraform の `aws_budgets_budget`（`infra/budget/`）で、月 **5 USD** の費用予算を作る。通知は実績 50%・80%・100% と予測 100%。クレジットと返金は計算に含めない。
- **Rationale**: 2026 年 12 月の為替は 1 USD = 約 161 円。5 USD は約 805 円で、消費税 10% を足しても約 890 円。クレジットを含めると費用が 0 に見えて、通知が届かないことがある。通知だけの予算は無料。
- **Alternatives**: 6 USD（税込みで 1,000 円を超える）、コンソールで手作成（再現と確認ができない）。
- **注意**: 予測の通知は、利用の履歴が約 5 週間たまるまで届かないことがある。
- **秘密**: 通知先は変数 `notification_email` で渡す（`terraform.tfvars` か `TF_VAR_notification_email`）。state は手元に置き、コミットしない。

## R7. テストと依存

- **Decision**: 依存は `boto3`（Bedrock）と `psycopg[binary]`（パスワードとベクトル検索の確認）。開発用は `pytest`。HTTP の確認は標準ライブラリを使う。
- **テスト**: 通常のテストは、`docker compose config --format json` の結果、Terraform のファイル内容、確認スクリプト（通信と Bedrock はモック）を調べる。起動が必要な受け入れ条件は `integration` の印を付け、手元で実行する（CI では実行しない）。
- **Alternatives**: `terraform test` のモック（1.7 以上が必要で、手元は 1.5.7）、PyYAML（`docker compose config` で足りる）。
