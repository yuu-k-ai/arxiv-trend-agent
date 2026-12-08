# 開発プロセス（AI 駆動 × 仕様駆動）

仕様を先に書いて AI に実装させ、人は「仕様の承認」と「マージ」の 2 か所で判断します。
道具は GitHub Spec Kit、Claude Code、Claude Code GitHub Actions の 3 つです。

## 流れ

1. 仕様を書く（AI が下書き）→ 人が承認する
2. 計画とタスクを作る（plan.md・tasks.md）
3. タスクを GitHub Issue にして、スプリントに割り当てる
4. AI がブランチを切ってコードとテストを書き、PR を出す
5. CI と AI レビューが自動で走る
6. 人が指摘を確かめてマージする（指摘があれば 4 に戻る）

## 役割分担

| 工程 | AI（Claude Code） | 人 |
| --- | --- | --- |
| 仕様 | spec.md の下書き、曖昧な点の洗い出し | 内容を直して承認する |
| 設計 | 構成・データモデル・ライブラリの提案 | 技術の選び方を確認する |
| タスク分解 | タスクに分けて Issue にする | 粒度とスプリントを確認する |
| 実装 | コードとテストを書き、PR を出す | 手元で動きを確かめる |
| レビュー | 仕様・セキュリティ・コストの観点で自動レビュー | 指摘を取捨選択し、マージする |
| ふりかえり | KPT の下書き | AI への指示で困ったことを CLAUDE.md に書き足す |

## Spec Kit のコマンド

| コマンド | 成果物 |
| --- | --- |
| `/speckit.constitution` | プロジェクトの原則（constitution.md） |
| `/speckit.specify` | 何を・なぜ作るか（spec.md） |
| `/speckit.clarify` | 曖昧な点の質問と回答 |
| `/speckit.plan` | どう作るか（plan.md） |
| `/speckit.tasks` | 実装タスク（tasks.md） |
| `/speckit.taskstoissues` | タスクを GitHub Issue にする |
| `/speckit.implement` | タスクを実装する |

コマンド名は Spec Kit の版で変わることがあります。導入後に Claude Code のコマンド一覧で確認してください。

## 仕様の単位

| 仕様 | スプリント | バックログ |
| --- | --- | --- |
| 001-foundation | S0 | PB-01〜03 |
| 002-walking-skeleton | S1 | PB-04〜08 |
| 003-hybrid-search | S2 | PB-09〜13 |
| 004-analytics-viz | S3 | PB-14〜18 |
| 005-aws-deploy | S4 | PB-19〜21 |

## GitHub の運用ルール

- 1 Issue = 1 ブランチ = 1 PR。ブランチ名は `feat/<Issue番号>-<短い名前>`。
- コミットは Conventional Commits。PR は `Closes #<番号>` で Issue と紐づける。
- 作業中の PR は下書き（Draft）で出す。下書きの間は AI レビューが走らない。
- マージは Squash だけ。マージ後にブランチは自動で消える。
- main はルールセットで保護する（PR 必須、CI の成功が必須、強制プッシュ禁止）。

## 自動化

| ワークフロー | きっかけ | やること |
| --- | --- | --- |
| `ci.yml` | PR の作成・更新、main への push | ruff、pytest、Terraform の整形と構文、Docker Compose の設定チェック |
| `claude-code-review.yml` | PR の作成・更新 | Claude が CLAUDE.md の観点でレビューし、行ごとにコメントする |
| `claude.yml` | Issue や PR のコメントの `@claude` | 質問への回答、修正の実装、Issue からの PR 作成 |

Claude 関連の 2 本は、Claude Code の `/install-github-app` で作成します。

## スプリントとの関係

| イベント | やること |
| --- | --- |
| プランニング（月曜） | specify → clarify → plan → tasks → Issue 化。spec.md を承認したら開始 |
| 実装（週末） | Issue ごとに Claude Code で実装 → PR → CI と AI レビュー → マージ |
| レビュー（日曜） | マージ済みの PR と動くデモを確認し、受け入れ条件にチェックを入れる |
| レトロ（日曜） | AI が間違えたこと、レビューが見逃したことを CLAUDE.md と constitution に書き足す |
