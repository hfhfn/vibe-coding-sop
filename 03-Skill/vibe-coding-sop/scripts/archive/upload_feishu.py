#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 04-原始资料/vibe_coding飞书文档 上传到 Hugging Face 数据集。

用 commit 批量接口（create_commit）一次提交多个文件，比 upload_folder
逐个文件上传快得多，也更不容易在大量小文件时卡住。

用法：
    python upload_feishu.py [--dry-run]
"""
import sys
import time
from pathlib import Path

from huggingface_hub import HfApi, CommitOperationAdd

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

REPO_ID = "hfhfn/vibe-coding-raw-materials"
LOCAL = Path("04-原始资料/vibe_coding飞书文档")
BATCH = 40  # 每个 commit 的文件数


def main():
    dry = "--dry-run" in sys.argv
    api = HfApi()

    files = [p for p in LOCAL.rglob("*") if p.is_file()]
    files.sort()
    total_bytes = sum(p.stat().st_size for p in files)
    print(f"待上传 {len(files)} 个文件，共 {total_bytes/1024/1024:.1f}MB")

    if dry:
        for p in files[:10]:
            print("  ", p.relative_to(LOCAL))
        return 0

    done = 0
    t0 = time.time()
    for i in range(0, len(files), BATCH):
        chunk = files[i:i + BATCH]
        ops = [
            CommitOperationAdd(
                path_in_repo="vibe_coding飞书文档/" + p.relative_to(LOCAL).as_posix(),
                path_or_fileobj=str(p),
            )
            for p in chunk
        ]
        size = sum(p.stat().st_size for p in chunk)
        try:
            api.create_commit(
                repo_id=REPO_ID,
                repo_type="dataset",
                operations=ops,
                commit_message=f"add: 飞书文档 {i+1}-{i+len(chunk)}",
            )
        except Exception as e:
            print(f"  批次 {i+1}-{i+len(chunk)} 失败: {str(e)[:150]}")
            continue
        done += len(chunk)
        pct = 100 * done / len(files)
        print(f"  [{pct:5.1f}%] {done}/{len(files)}  {size/1024/1024:.1f}MB  "
              f"{time.time()-t0:.0f}s", flush=True)

    print(f"完成: {done}/{len(files)}，耗时 {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
