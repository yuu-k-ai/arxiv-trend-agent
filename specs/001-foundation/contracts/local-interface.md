# Contract: ローカル環境の使い方

## ポート（すべて 127.0.0.1）

| サービス | ポート | 認証 |
|---|---|---|
| postgres | 5432 | ユーザー `arxiv`、DB `arxiv`、パスワードあり |
| opensearch | 9200 | なし |
| dashboards | 5601 | なし |
| grafana | 3000 | ユーザー `admin`、パスワードあり |

## 環境変数（`.env` は任意）

| 名前 | 既定値 | 用途 |
|---|---|---|
| `POSTGRES_PASSWORD` | `localdev` | ローカル専用 |
| `GRAFANA_ADMIN_PASSWORD` | `localdev` | ローカル専用 |

## `uv run python scripts/check_services.py`

サービスごとに 1 行 `OK <名前>` か `NG <名前>: <理由>` を出す。1 つ失敗しても残りを確認する。
全部成功なら終了コード 0、それ以外は 1。準備中は待ち、120 秒で失敗にする。認証の失敗は再試行しない。

| 名前 | 成功の条件 |
|---|---|
| postgres | パスワードで接続でき、一時テーブルでベクトルの類似検索ができる |
| opensearch | クラスタが green か yellow で、ヒープの上限が 512MB |
| dashboards | `/api/status` の全体の状態が正常 |
| grafana | 管理者のパスワードで API を呼べる |

パスワードは環境変数、`.env`、既定値の順に読み、出力には表示しない。

## `AWS_PROFILE=<名前> uv run python scripts/check_bedrock.py`

`<名前>` は Bedrock 専用の SSO プロファイル。`.env` は読まない。

モデルごとに 1 行を出し、片方が失敗してももう片方を確認する。全部成功なら終了コード 0。

- Haiku: 回答が空でなければ `OK`
- Titan: ベクトルの次元数が 1024 なら `OK`
- 失敗: `NG <モデル ID>: <エラー名> — <次にすること>`
- `AWS_PROFILE` が未指定のときは、呼び出さずに理由を出して終了する

回答の本文、認証情報、アカウント ID は出力しない（エラー文に含まれる ARN も伏せる）。
