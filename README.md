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

アプリのセットアップ手順は、スプリント 1 で追記します。
