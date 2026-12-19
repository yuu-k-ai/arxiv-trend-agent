# arXiv Trend Agent

arXiv の論文をチャットで検索・集計・グラフ化できる RAG エージェントです。
「RAG 関連の論文は増えている？」と聞くと、SQL で集計してグラフを出し、「代表的な手法は？」と聞くと、根拠の論文付きで答えます。

> 状態：開発中（v1.0 の公開目標は 2027-01-11）

## できること（v1.0 の予定）

- cs.AI・cs.CL などの分野で、直近 2 年分の論文を検索する
- 根拠の論文（タイトルと arXiv へのリンク）付きで回答する
- 「〜の論文数の推移」などの質問に SQL で集計し、グラフを画面の横に表示する
- Grafana で分野別・月別の論文数のダッシュボードを見る
- Terraform で AWS 上に作成・削除でき、月 1,000 円以内で動く

## 構成

| 役割 | 使うもの |
| --- | --- |
| エージェント | LangGraph（振り分け／検索／SQL／グラフ化） |
| 画面 | Streamlit |
| 検索 | OpenSearch（キーワード検索＋ベクトル検索のハイブリッド） |
| データベース | PostgreSQL（pgvector）、DynamoDB（会話履歴） |
| LLM・埋め込み | Amazon Bedrock（Claude Haiku、Titan Text Embeddings V2） |
| ダッシュボード | Grafana |
| インフラ | Docker Compose（ローカル）、Terraform（AWS） |

## 開発の進め方

仕様駆動開発（GitHub Spec Kit）と AI 駆動開発（Claude Code）で進めています。
仕様 → 計画 → タスク → Issue → 実装 → CI と AI レビュー → マージ、の流れです。
詳しくは [docs/development-process.md](docs/development-process.md) を見てください。

## セットアップ

いまできるのは、ローカルの開発基盤の起動と接続確認、AWS の予算通知の設定です。アプリの手順はスプリント 1 で追記します。

### 必要なもの

- Docker Desktop（割り当てメモリは 4GB 以上。少ないと OpenSearch が停止することがあります）
- [uv](https://docs.astral.sh/uv/)

### 起動と接続確認

```bash
docker compose up -d                       # 初回はイメージの取得に数分かかります
uv run python scripts/check_services.py    # OK が 4 行出れば成功
```

接続確認は、サービスの準備ができるまで最大 120 秒待ちます。

| サービス | 接続先 | 認証 |
|---|---|---|
| PostgreSQL（pgvector） | `127.0.0.1:5432`（DB `arxiv`） | ユーザー `arxiv` / パスワード |
| OpenSearch | http://127.0.0.1:9200 | なし |
| OpenSearch Dashboards | http://127.0.0.1:5601 | なし |
| Grafana | http://127.0.0.1:3000 | ユーザー `admin` / パスワード |

### ローカル専用の設定（ほかの環境では使わないこと）

- パスワードの既定値は `localdev` です。これは **ローカル専用** です。
- OpenSearch と Dashboards は認証なしです。この PC 上のプログラムは自由に読み書きできます。
- この PC で動くほかのコンテナからも、`host.docker.internal` で接続できます。
- OpenSearch は知らないホスト名の要求にも応答するため、悪意のある Web ページが DNS リバインディングで読み書きする余地があります。
- PostgreSQL には、パスワードの試行回数の制限がありません。
- **使わないときは `docker compose down` で停止してください。** 大事なデータは入れないでください。
- どのサービスも `127.0.0.1` にだけ公開するため、PC の外からは接続できません。

パスワードを変えるときは、初回の起動より前に `.env.example` を `.env` にコピーして編集します。
`.env` はコミットしません。

パスワードは初回の起動で保存されるため、後から `.env` を変えても反映されません。
データを消してよければ `docker compose down -v` の後に起動し直します。残したい場合は、次のコマンドで変えてから `.env` を合わせます。

```bash
docker compose exec postgres psql -U arxiv -d arxiv -c '\password arxiv'
docker compose exec grafana grafana cli admin reset-admin-password '<新しいパスワード>'
```

### 停止

```bash
docker compose down       # 停止（データは残る）
docker compose down -v    # 停止してデータも消す
```

### 起動できないとき

- `port is already allocated`: ほかのプログラムがポートを使っています。`lsof -nP -iTCP:5432 -sTCP:LISTEN` のように調べます（番号はエラーに出たもの）。
- OpenSearch がすぐ停止する: `docker compose logs opensearch` を確認し、Docker Desktop のメモリを増やします。

### AWS の予算通知

月 5 USD（1,000 円を超えない金額）の予算を作り、次のときにメールで知らせます。

- 実際の費用が予算の 50%、80%、100% を超えたとき
- 月末の予測が予算の 100% を超えたとき

必要なものは、Terraform 1.5.7 以上、AWS CLI、予算を作る権限がある SSO プロファイル（`arxiv-budget`、許可セット `ArxivBudgetAdmin`）です。
必要な権限は [docs/iam/budget-policy.json](docs/iam/budget-policy.json) にあります。

#### 1. 許可セットとプロファイルを作る（初回だけ）

1. IAM Identity Center の「許可セット」で、カスタム許可セット `ArxivBudgetAdmin` を作ります。
   インラインポリシーに `budget-policy.json` の中身を貼ります。貼る前に、エディタで `<ACCOUNT_ID>` を自分のアカウント ID に置き換えます（ファイルは書き換えず、置き換えたものはコミットしません）。
2. 「AWS アカウント」で対象のアカウントに自分のユーザーを割り当て、`ArxivBudgetAdmin` を選びます。
3. SSO プロファイルを作ります。アカウントとロール（`ArxivBudgetAdmin`）は、ブラウザでの認可の後に選びます。

   ```bash
   aws configure sso --profile arxiv-budget
   ```

4. `aws sts get-caller-identity --profile arxiv-budget` で、`Arn` に `AWSReservedSSO_ArxivBudgetAdmin_` が含まれることを確認します。出力にはアカウント ID が含まれるため、公開の場に貼らないでください。

#### 2. 予算を作る

次のコマンドを 1 行ずつ実行します。zsh の対話シェルは行末の `#` をコメントとして扱わないため、コメントは付けずに貼ってください。

```bash
aws sso login --profile arxiv-budget
export AWS_PROFILE=arxiv-budget
terraform -chdir=infra/budget init
terraform -chdir=infra/budget plan
terraform -chdir=infra/budget apply
unset AWS_PROFILE
```

`plan` では、追加が予算 1 件だけであることを確認します。`apply` では、確認の表示に `yes` と入力します。

通知先は、`plan` と `apply` の実行時に入力を求められます。毎回の入力を省くには、
`infra/budget/terraform.tfvars.example` を `terraform.tfvars` にコピーして書き換えます。

`apply` の後、AWS の「請求とコスト管理」の Budgets で、金額（5 USD）と通知 4 件を確認します。

注意:

- 予算は **知らせるだけで、費用は止めません**。費用の反映には時間差があります。
- 予測の通知は、利用の履歴が約 5 週間たまるまで届かないことがあります。
- クレジットで支払われる分も費用として数えます。
- `terraform.tfstate` と `terraform.tfvars` には、メールアドレスやアカウント ID が含まれます。コミットせず、`plan` の出力も公開の場に貼らないでください。
- state は手元にだけあります。消すと Terraform から予算を管理できなくなります。
- 予算を削除するときは `terraform -chdir=infra/budget destroy` を実行します。

### テスト

```bash
uv run pytest -q                   # 通常のテスト（サービスの起動は不要）
uv run pytest -q -m integration    # 起動中のサービスに対するテスト
```

統合テストは一度サービスを停止して起動し直します。開発用のデータは消しません。
