#!/usr/bin/env bash
# VC-SOP 护栏 hook：修复任务期间禁止修改测试文件
#
# 安装：复制到项目 .claude/hooks/protect-tests.sh 并 chmod +x
# 配置：在 .claude/settings.json 里注册（见同目录 settings.example.json）
#
# 行为：
#   - 当环境变量 VC_FIXING=1（表示正在修 bug）时，拦截对 tests/ 与 eval/ 的写入
#   - 其余情况放行
#   - 拦截时把原因写到 stderr 并以 exit 2 退出（Claude 会看到这段文字）
#
# 为什么用 hook 而不是提示词：
#   提示词只能"让违规变得罕见"，hook 才能"让违规几乎不可能发生"。

set -euo pipefail

# 从 stdin 读取 hook 输入（JSON），取出目标文件路径
input=$(cat)
file_path=$(printf '%s' "$input" | python -c "import sys,json;d=json.load(sys.stdin);ti=d.get('tool_input',{});print(ti.get('file_path') or ti.get('path') or '')" 2>/dev/null || echo "")

if [ -z "$file_path" ]; then
  exit 0
fi

# 只在"修复模式"下生效
if [ "${VC_FIXING:-0}" != "1" ]; then
  exit 0
fi

case "$file_path" in
  */tests/*|tests/*|*/eval/*|eval/*)
    echo "【VC-SOP 护栏】当前处于修复模式（VC_FIXING=1），禁止修改测试/评测文件：$file_path" >&2
    echo "请修业务代码，让已有测试通过。若确实需要改测试，先说明理由并让人批准。" >&2
    exit 2
    ;;
esac

exit 0
