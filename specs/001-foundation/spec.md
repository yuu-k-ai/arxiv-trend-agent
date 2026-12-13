# Feature Specification: ローカルの開発基盤 (001-foundation)

**Feature Branch**: `spec/001`

**Created**: 2026-12-13

**Status**: Approved

**Input**: User description: "001-foundation：ローカルの開発基盤を作る。開発者として、docker compose up だけで PostgreSQL（pgvector入り）、OpenSearch（ヒープ512MB）、OpenSearch Dashboards、Grafana を起動し、接続を確認できるようにしたい。また、AWS Budgets で月1,000円の予算通知を設定し、PCから Bedrock の Claude Haiku と Titan Text Embeddings V2 を呼び出せることを確かめたい。AWSに常時課金されるリソースは作らない。"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - ローカルの 4 サービスを起動して接続を確かめる (Priority: P1)

開発者は、リポジトリを取得した PC で `docker compose up` を実行し、PostgreSQL（pgvector 入り）、
OpenSearch、OpenSearch Dashboards、Grafana をまとめて起動する。起動後、それぞれに接続できることを確かめる。

**Why this priority**: 以降のすべてのスプリント（検索、集計、グラフ化）がこの 4 サービスの上で動くため。

**Independent Test**: AWS のアカウントがなくても、サービスの起動と接続確認だけで試せる。

**Acceptance Scenarios**:

1. **Given** Docker が動く PC とコンテナがない状態、**When** `docker compose up` を実行する、**Then** 4 サービスがすべて起動し、利用できる状態になる。
2. **Given** 4 サービスが起動している、**When** 接続確認の手順を実行する、**Then** サービスごとに成功か失敗かが分かる。
3. **Given** PostgreSQL が起動している、**When** データベースに接続する、**Then** 追加の手作業なしでベクトル型の列を作り、類似検索ができる。
4. **Given** OpenSearch が起動している、**When** 設定を確認する、**Then** ヒープサイズが 512MB になっている。
5. **Given** ブラウザ、**When** OpenSearch Dashboards と Grafana の画面を開く、**Then** 画面が表示され、OpenSearch Dashboards は OpenSearch に接続できている。
6. **Given** データを入れたサービスを停止した、**When** もう一度起動する、**Then** データが残っている。
7. **Given** `.env` がない、**When** `docker compose up` を実行する、**Then** ローカル専用の既定値で起動する。
8. **Given** `.env` に別のパスワードを書いた、コンテナもデータもない状態、**When** 起動する、**Then** そのパスワードで接続できる。
9. **Given** 4 サービスが起動している、**When** 公開されているポートを確認する、**Then** すべて `127.0.0.1` だけで待ち受けている。

---

### User Story 2 - 月 1,000 円の予算通知を受け取る (Priority: P2)

開発者は、AWS の月の費用が予算に近づいたら、メールで知らせを受け取る。

**Why this priority**: AWS を使い始める前に、費用の上限に気づける仕組みが必要なため。

**Independent Test**: AWS Budgets の設定内容（金額、期間、通知の条件、通知先）を確認すれば試せる。

**Acceptance Scenarios**:

1. **Given** AWS アカウント、**When** 予算の設定手順を実行する、**Then** 月ごとの費用予算が、1,000 円を超えない金額で作られる。
2. **Given** 予算が設定されている、**When** 実際の費用が予算の 50%・80%・100% を超える、または月末の予測が 100% を超える、**Then** 指定したメールアドレスに通知が届く設定になっている。
3. **Given** 公開リポジトリ、**When** コミット内容を確認する、**Then** 通知先のメールアドレスと AWS アカウント ID は含まれていない。

---

### User Story 3 - PC から Bedrock の 2 つのモデルを呼び出す (Priority: P3)

開発者は、自分の PC から Claude Haiku に短い質問を送って回答を受け取り、
Titan Text Embeddings V2 に短い文章を送ってベクトルを受け取る。

**Why this priority**: 次のスプリントの前に、権限・リージョン・モデルの利用申請の問題を見つけておくため。

**Independent Test**: ローカルの 4 サービスを起動せずに、確認の手順だけで試せる。

**Acceptance Scenarios**:

1. **Given** 有効な AWS の認証情報、**When** 確認の手順を実行する、**Then** Claude Haiku から空でない回答が返る。
2. **Given** 有効な AWS の認証情報、**When** 確認の手順を実行する、**Then** Titan Text Embeddings V2 から、指定した次元数のベクトルが返る。
3. **Given** 認証情報がない、期限切れ、または権限がない状態、**When** 確認の手順を実行する、**Then** どのモデルが、なぜ失敗したかと、次にすることが表示される。

---

### Edge Cases

- データが残っている状態で `.env` のパスワードを変えても、保存済みのパスワードは変わらないことがある。変更の手順を README に書く。
- 認証情報の期限が切れた場合は、`aws sso login` で再ログインする。
- 必要なポートがほかのプログラムに使われている場合、どのサービスが起動できないかが分かる。
- PC やコンテナに割り当てたメモリが足りず OpenSearch が停止した場合に備え、必要なメモリ量を手順に書く。
- OpenSearch の起動は時間がかかるため、準備ができる前の接続確認は、成功と扱わない。
- 片方のモデルの呼び出しが失敗しても、もう片方の結果は確認できる。
- AWS の費用の反映には時間差があるため、予算通知は費用を止める仕組みではなく、知らせる仕組みである。

## Requirements *(mandatory)*

### Functional Requirements

**ローカル環境**

- **FR-001**: `docker compose up` の 1 コマンドで、PostgreSQL、OpenSearch、OpenSearch Dashboards、Grafana が起動しなければならない。
- **FR-002**: PostgreSQL は、pgvector が有効な状態で使えなければならない。
- **FR-003**: OpenSearch は OSS 版を 1 ノードで動かし、ヒープサイズを 512MB にしなければならない。
- **FR-004**: 開発者は、4 サービスの接続を確認でき、サービスごとの成否が分からなければならない。
- **FR-005**: サービスのデータは、停止して再起動しても残らなければならない。
- **FR-006**: すべてのサービスのポートは `127.0.0.1` にだけ公開し、PC の外から接続できないようにしなければならない。
- **FR-007**: パスワードは、ローカル専用の既定値を compose ファイルに `${POSTGRES_PASSWORD:-localdev}` の形で書き、`.env` があればその値で上書きしなければならない。`.env` がなくても起動できなければならない。
- **FR-016**: 設定例の `.env.example` をコミットし、`.env` はコミットしてはならない。
- **FR-017**: 既定値がローカル専用であることを、README と compose ファイルのコメントに書かなければならない。

**AWS**

- **FR-008**: AWS の月ごとの費用予算を 1,000 円を超えない金額で設定し、実際の費用の 50%・80%・100% と、予測の 100% でメール通知しなければならない。
- **FR-009**: 開発者は、PC から Claude Haiku と Titan Text Embeddings V2 の呼び出しを確認できなければならない。
- **FR-010**: AWS への接続には期限付きの認証情報を使い、長期のアクセスキーを作らない。
- **FR-018**: Bedrock の呼び出し確認は、PC（ホスト）で `AWS_PROFILE` にプロファイル名を指定して実行しなければならない。使うのは、対象の 2 モデルの呼び出し権限だけを持つ Bedrock 専用の SSO プロファイルとする。
- **FR-019**: AWS の認証情報を、compose ファイルにも `.env`（`.env.example` を含む）にも書いてはならない。
- **FR-011**: Bedrock の呼び出しに使う権限は、対象の 2 モデルの呼び出しに限らなければならない。
- **FR-012**: 常時起動で課金される AWS リソースを作ってはならない。

**共通**

- **FR-013**: 起動、接続確認、予算の設定、モデルの呼び出し確認、停止の手順を README に書かなければならない。
- **FR-014**: 秘密情報と個人情報（通知先のメールアドレス、AWS アカウント ID）をコミットしてはならない。
- **FR-015**: 受け入れ条件には pytest のテストを用意し、AWS と Bedrock はモックしなければならない。実際の AWS を使う確認は、手順に沿って手で行う。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: README の手順だけで、イメージの取得時間を除き 5 分以内に 4 サービスの起動と接続確認が終わる。
- **SC-002**: 起動と接続確認を 3 回続けて行い、3 回とも 4 サービスすべてが成功する。
- **SC-003**: 2 つのモデルの呼び出し確認が、1 回の手順で 1 分以内に終わる。
- **SC-004**: この仕様の作業で作る AWS リソースの固定費は、月 0 円である。
- **SC-005**: リポジトリに含まれる秘密情報と個人情報は 0 件である。

## Assumptions

- 利用者は開発者本人 1 人で、開発用の PC は macOS。Docker と AWS アカウントは用意済み。
- AWS Budgets の金額は米ドルで指定するため、1,000 円を超えないように余裕を持って換算する。為替の変動への自動追従はしない。
- Bedrock の呼び出し確認には少額の従量課金がかかる。これは常時課金ではない。
- 利用するリージョンとモデルの版は plan.md で決める。モデルの利用に申請が必要な場合は、開発者が行う。
- Titan Text Embeddings V2 のベクトルの次元数は plan.md で決める。
- 次は対象外：テーブルと検索インデックスの設計、論文データの取り込み、Grafana のダッシュボードとデータソース設定、DynamoDB、コンテナからの Bedrock の呼び出し（002 以降）、AWS へのデプロイ（後の仕様で扱う）。
