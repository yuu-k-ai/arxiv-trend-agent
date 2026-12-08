#!/usr/bin/env bash
# PB-01: GitHub リポジトリの作成と初期設定を一度に行うスクリプト。
# 自分の Mac で、リポジトリのフォルダから 1 回だけ実行する：
#   bash scripts/bootstrap_github.sh [リポジトリ名]
# 必要なもの：GitHub CLI（gh）にログイン済みであること（gh auth login）。
set -euo pipefail

REPO_NAME="${1:-arxiv-trend-agent}"
DESCRIPTION="arXiv の論文をチャットで検索・集計・グラフ化する RAG エージェント（LangGraph × AWS）"

cd "$(dirname "$0")/.."

command -v gh >/dev/null || { echo "gh が見つかりません。brew install gh でインストールしてください。"; exit 1; }
gh auth status >/dev/null || { echo "gh auth login でログインしてください。"; exit 1; }

OWNER="$(gh api user -q .login)"
REPO="$OWNER/$REPO_NAME"

echo "== 1. ローカルの git を準備"
if [ ! -d .git ]; then
  git init -b main
fi
git add -A
git commit -m "chore: 開発プロセスの土台を追加 (PB-01)" || echo "（コミットする変更はありません）"

echo "== 2. 公開リポジトリを作成して push: $REPO"
if gh repo view "$REPO" >/dev/null 2>&1; then
  echo "（$REPO はすでにあります。作成をスキップします）"
else
  gh repo create "$REPO_NAME" --public --source . --remote origin --push --description "$DESCRIPTION"
fi

echo "== 3. マージ方法を Squash だけにし、マージ後にブランチを自動で削除"
gh repo edit "$REPO" \
  --enable-squash-merge \
  --enable-merge-commit=false \
  --enable-rebase-merge=false \
  --delete-branch-on-merge

echo "== 4. ラベルを作成"
gh label create "type:feature" --repo "$REPO" --color "1F6FEB" --description "機能の追加" --force
gh label create "type:bug"     --repo "$REPO" --color "D73A4A" --description "不具合の修正" --force
gh label create "type:spec"    --repo "$REPO" --color "8250DF" --description "仕様（spec・plan・tasks）の変更" --force
gh label create "type:chore"   --repo "$REPO" --color "6E7781" --description "設定・依存関係・雑務" --force

echo "== 5. main のルールセット（PR 必須・CI 必須・強制プッシュと削除の禁止）"
if gh api "repos/$REPO/rulesets" -q '.[].name' | grep -qx "main-protection"; then
  echo "（ルールセット main-protection はすでにあります）"
else
  gh api -X POST "repos/$REPO/rulesets" --input - <<'JSON'
{
  "name": "main-protection",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 0,
        "dismiss_stale_reviews_on_push": false,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_review_thread_resolution": false
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": false,
        "required_status_checks": [{ "context": "ci" }]
      }
    }
  ]
}
JSON
fi

echo "== 6. GitHub Projects のボードを作成（失敗しても続行）"
if PROJECT_NUMBER="$(gh project create --owner "$OWNER" --title "$REPO_NAME" --format json -q .number 2>/dev/null)"; then
  gh project link "$PROJECT_NUMBER" --owner "$OWNER" --repo "$REPO" || true
  echo "ボードを作成しました（#$PROJECT_NUMBER）。"
else
  echo "ボードを作れませんでした。gh auth refresh -s project を実行してから、もう一度このスクリプトを流してください。"
fi

cat <<EOF

完了しました：https://github.com/$REPO

残りの手作業：
  1. GitHub Projects のボードで、ビューをボード表示にし、「Iteration」項目（1 週間）を追加する
  2. Claude Code で /install-github-app を実行し、@claude と自動レビューのワークフローを入れる
  3. Spec Kit を導入し、/speckit.constitution に docs/constitution-draft.md を読ませる
  4. 試しの PR を出して、CI と自動レビューが動くことを確かめる
EOF
