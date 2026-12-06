#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VC-SOP 任务状态机 —— tasks.yaml 状态的**唯一**修改入口。

用法：
    python task.py next     --specs specs/V0.1-auth          # 打印下一个 todo 任务
    python task.py done T03 --specs specs/V0.1-auth          # 先跑 verify，通过才置 done
    python task.py block T03 --specs specs/V0.1-auth --reason "等接口文档"
    python task.py status   --specs specs/V0.1-auth          # 汇总进度
    python task.py list     --specs specs/V0.1-auth          # 列出全部任务

设计原则：
    - `done` 之前必须先跑通该任务的 verify 命令，失败则**不修改状态**并以非零码退出。
    - 状态只由本脚本改；AI 不得手改 tasks.yaml 的 status 字段。
    - 优先使用 PyYAML（若已安装）；否则用内置的最小解析器，适配本 Skill 的模板格式。
    - 零强制依赖，Python 3.8+，Windows / Linux / macOS 通用。
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

# Windows 控制台默认 GBK，中文会乱码；统一改成 UTF-8（失败则忽略）
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass

try:  # 可选依赖
    import yaml  # type: ignore

    HAS_YAML = True
except Exception:  # pragma: no cover
    HAS_YAML = False


# ---------------------------------------------------------------- 定位文件

def find_tasks_file(specs: str) -> Path:
    p = Path(specs)
    if p.is_file():
        return p
    cand = p / "tasks.yaml"
    if cand.exists():
        return cand
    alt = p / "tasks.yml"
    if alt.exists():
        return alt
    # 兜底：目录下任意 tasks.yaml
    hits = sorted(p.glob("tasks.y*ml"))
    if hits:
        return hits[0]
    raise FileNotFoundError("在 %s 下找不到 tasks.yaml" % specs)


# ---------------------------------------------------------------- 解析

def _strip_quotes(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    return s


def _parse_inline_list(s: str):
    inner = s.strip()[1:-1].strip()
    if not inner:
        return []
    # 逗号分隔，支持引号包裹
    items, buf, q = [], "", None
    for ch in inner:
        if q:
            if ch == q:
                q = None
            else:
                buf += ch
        elif ch in ("'", '"'):
            q = ch
        elif ch == ",":
            items.append(buf.strip())
            buf = ""
        else:
            buf += ch
    if buf.strip():
        items.append(buf.strip())
    return items


def parse_tasks_minimal(text: str):
    """解析本 Skill 模板格式的 tasks.yaml。够用即可，不做完整 YAML。"""
    tasks = []
    cur = None
    cur_list_key = None
    in_tasks = False

    for raw in text.splitlines():
        line = raw.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        # 顶层键
        if re.match(r"^[A-Za-z_][\w-]*\s*:", line) and not line.startswith(" "):
            in_tasks = line.split(":", 1)[0].strip() == "tasks"
            continue
        if not in_tasks:
            continue

        # 新任务： "  - id: T01"
        m = re.match(r"^\s*-\s+([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2)
            if key == "id" or cur is None:
                cur = {"id": _strip_quotes(val)}
                tasks.append(cur)
                cur_list_key = None
                continue

        # 任务字段： "    key: value"
        m = re.match(r"^\s{2,}([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if m and cur is not None and not line.lstrip().startswith("- "):
            key, val = m.group(1), m.group(2).strip()
            if val == "":
                cur[key] = []
                cur_list_key = key
            elif val.startswith("[") and val.endswith("]"):
                cur[key] = _parse_inline_list(val)
                cur_list_key = None
            elif val.lower() in ("true", "false"):
                cur[key] = val.lower() == "true"
                cur_list_key = None
            else:
                cur[key] = _strip_quotes(val)
                cur_list_key = None
            continue

        # 列表项： "      - xxx"
        m = re.match(r"^\s+-\s+(.*)$", line)
        if m and cur is not None and cur_list_key:
            cur[cur_list_key].append(_strip_quotes(m.group(1)))
            continue

    return tasks


def load_tasks(path: Path):
    text = path.read_text(encoding="utf-8")
    if HAS_YAML:
        try:
            data = yaml.safe_load(text) or {}
            tasks = data.get("tasks") or []
            if isinstance(tasks, list):
                return tasks
        except Exception:
            pass  # 退回最小解析器
    return parse_tasks_minimal(text)


# ---------------------------------------------------------------- 写状态

def set_status(path: Path, task_id: str, new_status: str) -> bool:
    """在原文上就地替换该任务的 status 行，保留格式与注释。"""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    in_target = False
    id_seen = False
    status_idx = None

    for i, line in enumerate(lines):
        m = re.match(r"^\s*-\s+id\s*:\s*['\"]?([^'\"\s]+)['\"]?\s*$", line)
        if m:
            in_target = (m.group(1) == task_id)
            if in_target:
                id_seen = True
            continue
        if in_target:
            ms = re.match(r"^(\s*)status\s*:\s*(.*?)(\s*#.*)?(\r?\n)?$", line)
            if ms:
                status_idx = i
                break
            # 遇到下一个任务就停
            if re.match(r"^\s*-\s+id\s*:", line):
                break

    if not id_seen:
        return False

    if status_idx is not None:
        old = lines[status_idx]
        indent = re.match(r"^(\s*)", old).group(1)
        comment = ""
        mc = re.search(r"(\s*#.*)$", old.rstrip("\r\n"))
        if mc:
            comment = mc.group(1)
        eol = "\r\n" if old.endswith("\r\n") else "\n"
        lines[status_idx] = "%sstatus: %s%s%s" % (indent, new_status, comment, eol)
    else:
        # 没有 status 行：在该任务块末尾追加
        insert_at = None
        for j in range(len(lines) - 1, -1, -1):
            if re.match(r"^\s*-\s+id\s*:\s*['\"]?%s['\"]?\s*$" % re.escape(task_id), lines[j]):
                insert_at = j
                break
        if insert_at is None:
            return False
        k = insert_at + 1
        while k < len(lines) and (lines[k].startswith("    ") or not lines[k].strip()):
            k += 1
        lines.insert(k, "    status: %s\n" % new_status)

    path.write_text("".join(lines), encoding="utf-8")
    return True


# ---------------------------------------------------------------- 命令

def cmd_next(tasks, **kw):
    for t in tasks:
        if str(t.get("status", "todo")).strip() == "todo":
            print("%s  %s" % (t.get("id"), t.get("title", "")))
            print("verify: %s" % t.get("verify", "(未定义)"))
            deps = t.get("depends_on") or []
            if deps:
                print("depends_on: %s" % ", ".join(map(str, deps)))
            return 0
    print("没有待办任务（全部 done / blocked）。")
    return 0


def cmd_done(tasks, path, task_id, **kw):
    target = None
    for t in tasks:
        if str(t.get("id")) == task_id:
            target = t
            break
    if target is None:
        print("[错误] 找不到任务 %s" % task_id)
        return 2

    verify = target.get("verify")
    if not verify:
        print("[错误] 任务 %s 没有 verify 命令，不允许置为 done。" % task_id)
        return 3

    deps = target.get("depends_on") or []
    if isinstance(deps, str):
        deps = [deps]
    status_map = {str(t.get("id")): str(t.get("status", "todo")) for t in tasks}
    unmet = [d for d in deps if status_map.get(str(d)) != "done"]
    if unmet:
        print("[错误] 依赖未完成: %s（先把它们置为 done）" % ", ".join(map(str, unmet)))
        return 4

    print("== 运行 verify: %s" % verify)
    sys.stdout.flush()
    rc = subprocess.call(verify, shell=True)
    if rc != 0:
        print("\n[失败] verify 退出码 %d，状态未修改。" % rc)
        print("修代码，不要改 verify 命令、测试或阈值。")
        return 5

    if not set_status(path, task_id, "done"):
        print("[错误] 无法在文件中定位任务 %s 的 status 字段。" % task_id)
        return 6
    print("\n[通过] %s → done" % task_id)
    return 0


def cmd_block(tasks, path, task_id, reason=None, **kw):
    if not any(str(t.get("id")) == task_id for t in tasks):
        print("[错误] 找不到任务 %s" % task_id)
        return 2
    if not set_status(path, task_id, "blocked"):
        print("[错误] 无法修改状态。")
        return 6
    print("[已标记] %s → blocked" % task_id)
    if reason:
        print("原因: %s" % reason)
        print("（请把原因写进 tasks.yaml 的 note 字段或 acceptance.md 的偏差记录）")
    return 0


def cmd_status(tasks, **kw):
    total = len(tasks)
    counts = {}
    for t in tasks:
        s = str(t.get("status", "todo")).strip() or "todo"
        counts[s] = counts.get(s, 0) + 1
    print("== 任务进度：共 %d 个" % total)
    for k in ("done", "doing", "todo", "blocked"):
        if counts.get(k):
            print("  %-8s %d" % (k, counts[k]))
    for k, v in counts.items():
        if k not in ("done", "doing", "todo", "blocked"):
            print("  %-8s %d" % (k, v))
    if total:
        pct = 100.0 * counts.get("done", 0) / total
        print("  完成度   %.0f%%" % pct)
    return 0


def cmd_list(tasks, **kw):
    if not tasks:
        print("（tasks.yaml 中没有任务，或格式无法解析）")
        return 0
    for t in tasks:
        print("%-6s %-10s %s" % (t.get("id"), t.get("status", "todo"), t.get("title", "")))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="VC-SOP 任务状态机")
    ap.add_argument("command", choices=["next", "done", "block", "status", "list"])
    ap.add_argument("task_id", nargs="?", help="done / block 需要指定任务 ID")
    ap.add_argument("--specs", default=".", help="规格目录或 tasks.yaml 路径")
    ap.add_argument("--reason", default=None, help="block 的原因")
    args = ap.parse_args(argv)

    try:
        path = find_tasks_file(args.specs)
    except FileNotFoundError as e:
        print("[错误] %s" % e)
        return 2

    tasks = load_tasks(path)
    if args.command in ("done", "block") and not args.task_id:
        print("[错误] %s 需要指定任务 ID" % args.command)
        return 2

    if not HAS_YAML:
        # 只在解析结果为空且文件非空时提醒
        if not tasks and path.read_text(encoding="utf-8").strip():
            print("[提示] 未安装 PyYAML，使用内置解析器；若结果异常请检查 tasks.yaml 格式。")

    return {
        "next": lambda: cmd_next(tasks),
        "done": lambda: cmd_done(tasks, path, args.task_id),
        "block": lambda: cmd_block(tasks, path, args.task_id, args.reason),
        "status": lambda: cmd_status(tasks),
        "list": lambda: cmd_list(tasks),
    }[args.command]()


if __name__ == "__main__":
    sys.exit(main())
