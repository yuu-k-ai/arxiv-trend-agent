# CLAUDE.md

このファイルは、Claude Code（ローカルと GitHub Actions の両方）が毎回読むプロジェクトのルールです。
短く保ち、レトロスペクティブで気づいたことを書き足していきます。

## プロジェクト概要

arXiv の論文をチャットで検索・集計・グラフ化する RAG エージェント。個人のポートフォリオとして公開する。
v1.0 の範囲と完了条件は `specs/` 以下の各 spec.md に書く。

## 技術スタック

- Python 3.12、パッケージ管理は uv
- LangGraph（エージェント）、Streamlit（画面）
- PostgreSQL + pgvector、OpenSearch（OSS 版）、DynamoDB、Grafana
- Amazon Bedrock：Claude Haiku（回答）、Titan Text Embeddings V2（埋め込み）
- Docker Compose（ローカル）、Terraform（AWS）

## よく使うコマンド

- 静的解析と整形：`uvx ruff check .` / `uvx ruff format .`
- テスト：`uv run pytest -q`
- ローカル起動：`docker compose up -d`（スプリント 0 で追加）
- Terraform の確認：`terraform fmt -recursive infra` / `terraform -chdir=infra/<dir> validate`

## 仕様駆動の進め方

- 実装の前に、必ず対応する `specs/<番号>-<名前>/spec.md`、`plan.md`、`tasks.md` を読む。
- 仕様にないことは実装しない。仕様が曖昧なら、推測で進めずに質問する。
- 1 Issue = 1 ブランチ = 1 PR。ブランチ名は `feat/<Issue番号>-<短い名前>`、`fix/…`、`spec/<仕様番号>`。
- コミットは Conventional Commits（`feat:` `fix:` `docs:` `test:` `refactor:` `chore:`）。本文は日本語でよい。
- PR の本文に `Closes #<Issue番号>` と、満たした受け入れ条件を書く。差分は 400 行以内を目安に分ける。

## コーディング規約

- 型ヒントを付ける。関数は小さく、1 つの役割にする。
- 受け入れ条件ごとに pytest のテストを書く。外部サービス（Bedrock、AWS）はテストでモックする。
- 例外は握りつぶさない。ログには質問文や個人情報を出しすぎない。

## セキュリティ

- アクセスキー、トークン、`.env`、`tfstate` をコミットしない。AWS へは IAM ロールで接続する。
- IAM ポリシーは最小権限にする。`"Action": "*"` や `"Resource": "*"` を使うときは理由をコメントに書く。
- `compose.yaml` の既定パスワード（`localdev`）と認証なしの OpenSearch はローカル専用。AWS など、ほかの環境では使わない。
- 自然文から作った SQL は、読み取り専用の DB ユーザーで実行する。SELECT 文だけを許可し、取得件数に上限を付ける。

## AWS のプロファイルの使い分け

IAM Identity Center の許可セットごとに、SSO プロファイルを分ける。用途に合うものだけを使い、`rag-poc` とルートユーザーは使わない。

| プロファイル | 許可セット | 用途 |
|---|---|---|
| `arxiv-budget` | `ArxivBudgetAdmin`（`docs/iam/budget-policy.json`） | 予算の作成（`infra/budget` の `terraform apply`） |
| `arxiv-bedrock` | `ArxivBedrockInvoke`（`docs/iam/bedrock-invoke-policy.json`） | Bedrock の呼び出し確認（`check_bedrock.py`） |
| `arxiv-admin` | `ArxivAdmin`（`AdministratorAccess`） | Bedrock の利用申請など、管理者の手作業だけ |

## コスト

- 月の AWS 費用は 1,000 円以内。常時起動で課金されるリソースを作らない（NAT Gateway、マネージドの OpenSearch、RDS、OpenSearch Serverless の従来型コレクションなど）。
- EC2 はデモのときだけ作り、終わったら `terraform destroy` で消す。
- `terraform apply` は CI では実行しない。手元からだけ行う。

## レビューの観点（自動レビューでも使う）

PR をレビューするときは、次の順で確認し、指摘は日本語で `[必須]` か `[提案]` を付けて書く。

1. 対応する spec.md の受け入れ条件を満たしているか
2. 秘密情報の直書き、SQL インジェクション、広すぎる IAM 権限がないか
3. 常時課金される AWS リソースを作っていないか
4. テストがあり、既存の動きを壊していないか
5. 読みやすさ（命名、関数の大きさ、重複）
