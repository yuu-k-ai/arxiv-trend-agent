# Data Model: 001-foundation

この仕様では、テーブルと検索インデックスを作らない。扱うのは設定と保存場所だけ。

| 対象 | 内容 | 消えるとき |
|---|---|---|
| ボリューム `pgdata` | PostgreSQL のデータ。初回に `vector` 拡張を有効にする | `docker compose down -v` |
| ボリューム `osdata` | OpenSearch のデータ（Dashboards の保存内容を含む） | 同上 |
| ボリューム `grafanadata` | Grafana の設定とユーザー | 同上 |
| 予算 `arxiv-trend-agent-monthly` | 月 5 USD、通知 4 件 | `terraform destroy` |

パスワードは初回の起動でボリュームに保存される。後から `.env` を変えても反映されない。
