#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 Hugging Face 数据集与本地 04-原始资料 是否一致。"""
import sys
from pathlib import Path

from huggingface_hub import HfApi

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

REPO_ID = "hfhfn/vibe-coding-raw-materials"
LOCAL = Path("04-原始资料")

api = HfApi()
files = set(api.list_repo_files(REPO_ID, repo_type="dataset"))
files.discard(".gitattributes")

local = [p for p in LOCAL.rglob("*") if p.is_file() and "__pycache__" not in str(p)]
local_names = {p.relative_to(LOCAL).as_posix() for p in local}

print("远端文件数:", len(files))
print("本地文件数:", len(local_names))

missing = sorted(local_names - files)
extra = sorted(files - local_names)
print("本地有、远端缺失:", len(missing))
for m in missing[:10]:
    print("  -", m)
print("远端有、本地无:", len(extra))
for e in extra[:10]:
    print("  +", e)

# 抽样比对大小
import random
random.seed(11)
sample = random.sample(sorted(files & local_names), min(5, len(files & local_names)))
print("\n抽样比对大小:")
for name in sample:
    local_p = LOCAL / name
    try:
        info = api.get_paths_info(REPO_ID, [name], repo_type="dataset")[0]
        remote_size = info.size
        local_size = local_p.stat().st_size
        ok = "✓" if remote_size == local_size else "✗"
        print(f"  {ok} {name[:55]}: 本地 {local_size//1024}KB / 远端 {remote_size//1024}KB")
    except Exception as e:
        print(f"  ? {name[:55]}: {str(e)[:60]}")

print("\n结论:", "完全一致" if not missing and not extra else "存在差异")
