# Quickstart: 001-foundation の確認

詳しい約束は [contracts/local-interface.md](contracts/local-interface.md) を参照。実装後に使う手順。

## 1. ローカルの 4 サービス（US1）

Docker Desktop を起動してから実行する。

```bash
docker compose up -d        # フォアグラウンドなら -d を外す
uv run python scripts/check_services.py    # 期待: OK が 4 行
docker compose ps           # 期待: ポートがすべて 127.0.0.1
docker compose down && docker compose up -d   # データが残ること
uv run pytest -q -m integration
```

画面: http://127.0.0.1:5601 と http://127.0.0.1:3000

## 2. 予算通知（US2）

予算用のプロファイル（`arxiv-budget`）で実行する。`notification_email` は入力するか、`terraform.tfvars`（コミットしない）に書く。

```bash
aws sso login --profile arxiv-budget
export AWS_PROFILE=arxiv-budget
terraform -chdir=infra/budget init
terraform -chdir=infra/budget plan      # 期待: 追加は予算 1 件だけ
terraform -chdir=infra/budget apply
unset AWS_PROFILE
```

AWS Budgets の画面で、月 5 USD と通知 4 件を確認する。

## 3. Bedrock（US3）

事前に、`arxiv-admin` での利用目的の申請と初回の呼び出し、`arxiv-bedrock` プロファイルの作成を済ませる（plan.md を参照）。

```bash
aws sso login --profile arxiv-bedrock
AWS_PROFILE=arxiv-bedrock uv run python scripts/check_bedrock.py   # 期待: OK が 2 行
```

## 4. 通常のテスト

```bash
uvx ruff check . && uvx ruff format --check . && uv run pytest -q
```
