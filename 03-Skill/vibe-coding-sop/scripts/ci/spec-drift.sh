#!/usr/bin/env bash
# VC-SOP 规范漂移检查（放进 CI）
#
# 作用：改了 src/ 却没改 specs/ 就拦下来，要求说明。
# 这条规则能拦住 80% 的"文档与代码不同步"。
#
# 用法：.github/workflows/spec-drift.sh
# 例外：纯修复可在 PR 标题加 [no-spec] 跳过。

set -euo pipefail

BASE="${1:-origin/main}"

changed_code=$(git diff --name-only "$BASE"...HEAD -- 'src/**' 'app/**' 'lib/**' | wc -l | tr -d ' ')
changed_spec=$(git diff --name-only "$BASE"...HEAD -- 'specs/**' 'docs/**' | wc -l | tr -d ' ')

echo "== 规范漂移检查 =="
echo "代码改动文件数: $changed_code"
echo "规格/文档改动文件数: $changed_spec"

if [ "$changed_code" -gt 0 ] && [ "$changed_spec" -eq 0 ]; then
  echo ""
  echo "❌ 改了代码但没改规格。"
  echo "   请二选一："
  echo "   1. 同步更新 specs/ 或 docs/（推荐）"
  echo "   2. 若确属纯修复，在 PR 标题加 [no-spec] 并说明原因"
  exit 1
fi

# 可选：检查进行中的任务是否有 done 但 verify 没跑过的（需要 tasks.yaml）
if [ -f "scripts/task.py" ] && ls specs/*/tasks.yaml >/dev/null 2>&1; then
  echo ""
  echo "== 任务进度 =="
  for f in specs/*/tasks.yaml; do
    python scripts/task.py status --specs "$(dirname "$f")" || true
  done
fi

echo ""
echo "✅ 规范漂移检查通过"
