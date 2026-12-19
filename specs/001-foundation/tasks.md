# Tasks: ローカルの開発基盤 (001-foundation)

**Input**: [spec.md](spec.md)、[plan.md](plan.md)、[research.md](research.md)、[data-model.md](data-model.md)、
[contracts/local-interface.md](contracts/local-interface.md)、[quickstart.md](quickstart.md)

**Tests**: FR-015 と constitution III により、テストを含める。各ストーリーで先にテストを書き、失敗を確認してから実装する。

- `[P]`: 別のファイルで、未完了のタスクに依存しないため並行できる
- `（手動）`: 開発者本人が行う。AI は実行しない

## Phase 1: Setup

- [X] T001 `pyproject.toml` を作り、`uv.lock` を生成する。Python 3.12、依存は `boto3` と `psycopg[binary]`、開発用は `pytest`。パッケージ化はしない。pytest は `pythonpath = ["."]`、`testpaths = ["tests"]`、`addopts = "-m 'not integration'"`、marker `integration` を設定する。ruff の設定は既存の `ruff.toml` のままにする

## Phase 2: Foundational

- [X] T002 `tests/conftest.py` に、`docker compose --env-file <指定> config --format json` の結果を返す fixture を作る。指定する `.env` と追加の環境変数を引数にでき、手元の `.env` と `POSTGRES_PASSWORD`、`GRAFANA_ADMIN_PASSWORD` の影響を受けないようにする（Docker デーモンは不要）

## Phase 3: User Story 1 - ローカルの 4 サービスの起動と接続確認 (P1) 🎯 MVP

**Goal**: `docker compose up` で 4 サービスが起動し、接続を確認できる。

**Independent Test**: AWS アカウントなしで、quickstart.md の「1. ローカルの 4 サービス」が通る。

### Tests

- [X] T003 [P] [US1] `tests/test_compose.py` を作る。確かめること: サービスが `postgres`、`opensearch`、`dashboards`、`grafana` の 4 つ、公開ポートがすべて `127.0.0.1`、イメージの版が research.md の R1 と一致、ヒープが `-Xms512m -Xmx512m`、`discovery.type=single-node`、各サービスに healthcheck と（postgres、opensearch、grafana に）名前付きボリュームがある、`.env` なしでパスワードが `localdev`、一時ファイルの `.env` で上書きできる、`.env.example` がある
- [X] T004 [P] [US1] `tests/test_check_services.py` を作る。通信と psycopg をモックし、contracts の出力形式、終了コード、1 つ失敗しても残りを確認すること、準備中は再試行して 120 秒で失敗すること（時計はモック）、ヒープが 512MB でなければ NG、パスワードの読み込み順（環境変数、`.env`、既定値）、パスワードが出力に出ないことを確かめる
- [X] T005 [P] [US1] `tests/integration/test_local_stack.py` を作る（`integration` の印）。起動中のサービスに対し、check_services の成功、`vector` 型の列の作成と類似検索、`/_nodes/jvm` のヒープ上限、Dashboards の状態が正常、書き込んだ PostgreSQL の行と OpenSearch の文書が `docker compose down` と `up` の後も残ること、`.env` なしと別パスワードの `.env` の両方で接続できること（後者は別の project 名 `-p` を使い、そのボリュームだけを最後に消す。開発用のボリュームは消さない）を確かめる

### Implementation

- [X] T006 [P] [US1] `docker/postgres/init.sql` に `CREATE EXTENSION IF NOT EXISTS vector;` を書く
- [X] T007 [US1] `compose.yaml` に 4 サービスを書く。イメージは research.md の R1、OpenSearch の設定は R2、ポート・ユーザー名・DB 名・環境変数は contracts/local-interface.md、ボリュームは data-model.md（`pgdata` は `/var/lib/postgresql` にマウント）に従う。パスワードは `${POSTGRES_PASSWORD:-localdev}` と `${GRAFANA_ADMIN_PASSWORD:-localdev}` にし、既定値がローカル専用であることをコメントに書く。各サービスに healthcheck を付け、`dashboards` は `opensearch` の healthy を待つ
- [X] T008 [P] [US1] `.env.example` に `POSTGRES_PASSWORD`、`GRAFANA_ADMIN_PASSWORD` を説明のコメント付きで書く。AWS の認証情報は書かない
- [X] T009 [US1] `scripts/check_services.py` を contracts/local-interface.md のとおりに実装する。postgres は一時テーブルで類似検索をする。grafana は管理者の認証で `/api/org` を呼ぶ
- [X] T010 [US1] `README.md` のセットアップ節に、起動、接続確認、画面の URL、停止（`down` と `down -v` の違い）を書く。既定値がローカル専用であること、OpenSearch は認証なしであること、Docker のメモリは 4GB 以上、ポートが使用中のときの確認方法、データがある状態ではパスワードの変更が反映されないことと変更方法も書く
- [X] T011 [US1] Docker Desktop を起動し、`docker compose up -d`、`uv run python scripts/check_services.py`、`uv run pytest -q -m integration` を実行する。3 回続けて成功すること（SC-002）と、5 分以内（SC-001）を確かめる。OpenSearch 3.10.1 と Dashboards 3.10.0 が合わない場合は、`compose.yaml` と research.md の版を直す

**Checkpoint**: PR 1（T001〜T011、T025）

## Phase 4: User Story 2 - 月 1,000 円の予算通知 (P2)

**Goal**: 費用が予算に近づいたらメールが届く設定がある。

**Independent Test**: `terraform plan` の追加が予算 1 件だけで、AWS Budgets の画面で金額と通知 4 件を確認できる。

### Tests

- [X] T012 [P] [US2] `tests/test_budget.py` を作る。`infra/budget/*.tf` を読み、resource が `aws_budgets_budget` だけ、名前が `arxiv-trend-agent-monthly`、`COST`・`MONTHLY`・`5`・`USD`、通知が ACTUAL 50/80/100 と FORECASTED 100、`include_credit` と `include_refund` が false、`notification_email` に既定値がなく `sensitive`、`terraform.tfvars.example` のアドレスが `example.com` であることを確かめる

### Implementation

- [X] T013 [US2] `infra/budget/main.tf` と `infra/budget/variables.tf` を作る。research.md の R6 と data-model.md に従う。AWS provider は `~> 6.0`、`required_version` は `>= 1.5.7`
- [X] T014 [P] [US2] `infra/budget/terraform.tfvars.example` に `notification_email = "you@example.com"` を書く
- [X] T015 [US2] `terraform -chdir=infra/budget init -backend=false` と `validate`、`terraform fmt -recursive infra` を実行し、`infra/budget/.terraform.lock.hcl` をコミット対象にする。CI（Linux）用に `terraform providers lock -platform=linux_amd64 -platform=darwin_arm64` も実行する
- [X] T016 [US2] `README.md` に、予算の作成と確認の手順を書く。予算は通知だけで費用を止めないこと、予測の通知は約 5 週間の履歴が必要なこと、state と `terraform.tfvars` をコミットしないことも書く
- [X] T017 [US2] （手動）予算用のプロファイル（`arxiv-budget`、許可セット `ArxivBudgetAdmin`）で `terraform -chdir=infra/budget plan` を確認して `apply` し、AWS Budgets の画面で月 5 USD と通知 4 件を確かめる

**Checkpoint**: PR 2（T012〜T017）

## Phase 5: User Story 3 - PC から Bedrock の 2 モデルを呼び出す (P3)

**Goal**: ホストの Bedrock 専用プロファイルで、Haiku と Titan の呼び出しを確認できる。

**Independent Test**: 4 サービスを起動せずに、`AWS_PROFILE=<名前> uv run python scripts/check_bedrock.py` で `OK` が 2 行出る。

### Tests

- [ ] T018 [P] [US3] `tests/test_check_bedrock.py` を作る。boto3 をモックし、contracts の `check_bedrock.py` の条件を確かめる: 成功、text 以外のブロックを含む回答、空の回答は NG、次元数が 1024 でなければ NG、認証なし・期限切れ・`AccessDeniedException` の表示、片方が失敗しても両方実行、`AWS_PROFILE` 未指定では呼び出さない、出力に回答の本文・ARN・12 桁の ID が出ない
- [ ] T019 [P] [US3] `tests/test_bedrock_policy.py` を作る。`docs/iam/bedrock-invoke-policy.json` の Action が `bedrock:InvokeModel` だけ、Resource が research.md の R5 の 4 件で `*` を含まないことを確かめる

### Implementation

- [ ] T020 [P] [US3] `docs/iam/bedrock-invoke-policy.json` を research.md の R5 のとおりに作る。アカウント ID は `<ACCOUNT_ID>`
- [ ] T021 [P] [US3] `scripts/check_bedrock.py` を実装する。リージョンは `ap-northeast-1`、モデルと呼び方は research.md の R3、出力と終了条件は contracts/local-interface.md に従う
- [ ] T022 [US3] `README.md` に、利用目的の申請と初回の呼び出し、Bedrock 専用の SSO プロファイルの作り方、`aws sso login`、確認コマンド、期限切れのときの対処、呼び出しに少額の料金がかかることを書く
- [ ] T023 [US3] （手動）管理者のプロファイル（`arxiv-admin`、許可セット `ArxivAdmin`）で Anthropic の利用目的を申請し、Haiku を 1 回呼ぶ。`docs/iam/bedrock-invoke-policy.json` だけを付けた許可セット `ArxivBedrockInvoke` と、それを使う SSO プロファイル `arxiv-bedrock` を作る
- [ ] T024 [US3] （手動）`arxiv-bedrock` プロファイルで `aws sso login` の後、`check_bedrock.py` を実行し、`OK` が 2 行、1 分以内（SC-003）であることを確かめる。結果で research.md の R3 の「未確認」を更新し、AWS の料金ページで Haiku の単価を確かめる

**Checkpoint**: PR 3（T018〜T024、T026）

## Phase 6: Polish

- [X] T025 [P] `tests/test_no_secrets.py` を作る。`git ls-files` の対象に、`AKIA`/`ASIA` で始まるキー、ARN 内の 12 桁のアカウント ID、`example.com` と `anthropic.com` 以外のメールアドレス、`.env`、`tfstate`、`terraform.tfvars` がないことを確かめる（FR-014、SC-005）
- [ ] T026 `uvx ruff check .`、`uvx ruff format --check .`、`uv run pytest -q`、`docker compose config -q` を通し、quickstart.md を最初から実行して、違いがあれば `specs/001-foundation/quickstart.md` か `README.md` を直す

## Issues

Issue はユーザーストーリーごとに 1 件で、PR と同じ単位にする（`/speckit-taskstoissues` は使わない）。
進み具合は、このファイルと Issue のチェックリストの両方に反映する。

| Issue | ストーリー | タスク |
|---|---|---|
| #4 | US1 | T001〜T011、T025 |
| #5 | US2 | T012〜T017 |
| #6 | US3 | T018〜T024、T026 |

## Dependencies & Execution Order

- T001 → T002 → User Story の順。
- US1 → US2 → US3 の順に PR を出す。US2 は US1 の T001 だけに依存する。US3 は `README.md` を US1 と共有するため、US1 の後にする。
- 各ストーリー内は、テスト → 実装 → 実機の確認。
- T023 は時間がかかることがあるため、早めに行ってよい。
- T025 は最初の PR に入れる。T026 は最後の PR で行う。

### 並行できる例

- US1: T003、T004、T005 を並行。続けて T006、T008 を並行
- US2: T012 の後、T014 は T013 と並行
- US3: T018、T019 を並行。続けて T020、T021 を並行

## Implementation Strategy

MVP は US1（T001〜T011）。ここで一度止めて、手元で動くことを確かめてからマージする。
続けて US2、US3 を 1 本ずつ追加する。PR が 400 行を超えそうなら（`uv.lock` を除く）、テストと実装の単位で分ける。
