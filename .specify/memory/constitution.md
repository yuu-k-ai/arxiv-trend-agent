# arxiv-trend-agent Constitution

## Core Principles

### I. 仕様が先
実装は、承認済みの `spec.md` の受け入れ条件からだけ始める。MUST: 仕様にない機能は足さない。
仕様が曖昧なときは、推測で進めずに質問する。
理由: 個人のポートフォリオとして範囲を絞り、毎週完成させるため。

### II. 毎週動くものを作る
1 週間のスプリントごとに、`docker compose up` で動くものを `main` に置く。
MUST: スプリントの終わりに `main` が起動できる状態にする。大きな作業は、動く単位に分けて取り込む。

### III. テストで確かめる
受け入れ条件ごとに pytest のテストを書く。MUST: 外部サービス（Bedrock、AWS）はテストでモックする。
テストが通らない変更は `main` に入れない。

### IV. 秘密を守る
- MUST NOT: アクセスキー、トークン、`.env`、`tfstate` などの秘密情報をコミットしない。
- MUST: 権限は最小にする。AWS へは IAM ロールで接続する。
- MUST: 自然文から作った SQL は、読み取り専用の DB ユーザーで実行し、SELECT 文だけを許可し、取得件数に上限を付ける。

### V. コストに上限を置く
AWS の費用は月 1,000 円以内とする。MUST NOT: 常時起動で課金されるリソースを作らない。
デモ用の EC2 はデモのときだけ作り、終わったら `terraform destroy` で消す。

### VI. シンプルに保つ
依存ライブラリやサービスを増やすときは、MUST: `plan.md` にその理由を書く。
理由が書けない追加は行わない。

### VII. 人が決める
仕様の承認とマージは、人が行う。AI のレビューは参考意見として扱い、承認の代わりにしない。

## 追加の制約

- 技術スタック：Python 3.12 / uv、LangGraph、Streamlit、PostgreSQL + pgvector、OpenSearch（OSS 版）、
  DynamoDB、Grafana、Amazon Bedrock、Docker Compose（ローカル）、Terraform（AWS）。
  変更するときは原則 VI に従う。
- IAM ポリシーに `"Action": "*"` や `"Resource": "*"` を使うときは、理由をコメントに書く。
- `terraform apply` は CI では実行せず、手元からだけ行う。
- ログに質問文や個人情報を出しすぎない。例外は握りつぶさない。

## 開発ワークフロー

- 1 Issue = 1 ブランチ = 1 PR とし、差分は 400 行以内を目安に分ける。
- コミットは Conventional Commits に従う。
- PR の本文に `Closes #<Issue番号>` と、満たした受け入れ条件を書く。
- PR のレビューは `CLAUDE.md` の観点の順に確認する。原則への違反は `[必須]` として指摘する。
- マージ前に `uvx ruff check .` と `uv run pytest -q` が通ること。

## Governance

この constitution は、他の開発ルールより優先する。ただし、実際の運用ルールの詳細は `CLAUDE.md` に置く。

- 変更の手順：原則の変更は PR で行い、レトロスペクティブで気づいたことを反映する。
  変更の理由を PR 本文に書き、人が承認してからマージする。
- バージョン管理：セマンティックバージョニングに従う。
  MAJOR は原則の削除や意味の変更、MINOR は原則やセクションの追加・大きな拡張、PATCH は文言の修正とする。
- 遵守の確認：すべての PR とレビューで、原則に違反していないかを確認する。
  原則から外れる場合は、その理由を `plan.md` か PR 本文に書く。

**Version**: 1.0.0 | **Ratified**: 2026-12-12 | **Last Amended**: 2026-12-12
