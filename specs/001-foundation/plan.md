# Implementation Plan: ローカルの開発基盤

**Branch**: `spec/001` | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)

## Summary

`compose.yaml` で 4 サービスを起動し、Python のスクリプトで接続を確認する。Bedrock の確認もホストのスクリプトで行い、
予算は Terraform で作る。判断の理由は [research.md](research.md) にある。

## Technical Context

**Language/Version**: Python 3.12（uv）、Terraform 1.5.7 以上
**Primary Dependencies**: boto3、psycopg[binary]（開発用に pytest）
**Storage**: PostgreSQL 18 + pgvector 1.0.0、OpenSearch 3.10（Docker の名前付きボリューム）
**Testing**: pytest（通常はモックと設定の検査、`integration` は起動中のサービスが必要）
**Target Platform**: macOS（arm64、メモリ 16GB）の Docker Desktop。割り当てメモリは 4GB 以上を推奨
**Project Type**: 単一プロジェクト（開発基盤と確認用の CLI）
**Performance Goals**: 起動と接続確認が 5 分以内、モデルの確認が 1 分以内
**Constraints**: 月 1,000 円以内、常時課金のリソースなし、ポートは `127.0.0.1` のみ
**Scale/Scope**: 利用者 1 人

## Constitution Check

| 原則 | 判定 | 内容 |
|---|---|---|
| I. 仕様が先 | OK | spec.md の FR だけを扱う。spec.md の承認は人が行う |
| II. 毎週動くもの | OK | `docker compose up` で起動する状態を `main` に置く |
| III. テスト | OK | AWS と Bedrock はモック。起動が必要な条件は `integration` で手元実行 |
| IV. 秘密を守る | OK（注記） | ローカル専用の既定値 `localdev` は FR-007 で決定。Bedrock は専用の最小権限プロファイルで呼ぶ。SQL の原則は今回の対象外 |
| V. コスト | OK | 作るのは Budgets だけ。Bedrock は従量課金 |
| VI. シンプル | OK | 依存の理由は research.md の R7 |
| VII. 人が決める | OK | マージと `terraform apply` は人が行う |

設計後の再確認（Phase 1 の後）: 違反なし。`"Resource": "*"` は使わない。

## Project Structure

### Documentation

```text
specs/001-foundation/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/local-interface.md
└── tasks.md（/speckit-tasks で作る）
```

### Source Code

```text
compose.yaml                     # 4 サービス
.env.example
pyproject.toml, uv.lock
docker/postgres/init.sql         # CREATE EXTENSION vector
scripts/
├── check_services.py
└── check_bedrock.py
infra/budget/                    # main.tf, variables.tf, .terraform.lock.hcl
docs/iam/bedrock-invoke-policy.json
tests/                           # test_compose.py, test_check_services.py,
                                 # test_check_bedrock.py, test_budget.py, integration/
README.md
```

**Structure Decision**: アプリのコードはまだないため `src/` は作らない（002 で追加する）。

## PR の分け方（400 行以内の目安）

1. ローカルの 4 サービスと接続確認（User Story 1）
2. 予算通知（User Story 2）
3. Bedrock の呼び出し確認（User Story 3）

## 開発者が手で行うこと

- Docker Desktop を起動する。
- Bedrock 専用の SSO 許可セット `ArxivBedrockInvoke` とプロファイル `arxiv-bedrock` を新しく作り、R5 のポリシーだけを付ける。
- Anthropic の利用目的を申請し、初回の呼び出しを管理者の権限（`arxiv-admin`）で行う。
- `arxiv-budget` で `terraform apply` を実行し、予算と通知先を確認する。

## Complexity Tracking

違反はないため、記載しない。
