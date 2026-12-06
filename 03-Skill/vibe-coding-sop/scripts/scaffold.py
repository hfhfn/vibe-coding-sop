#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VC-SOP 脚手架：创建 SOP 目录结构并填入模板。

用法：
    python scaffold.py --project . --version V0.1 --slug auth --level L2
    python scaffold.py --project . --version V0.1 --slug auth --level L1 --dry-run

设计原则：
    - 只创建缺失的文件，**绝不覆盖**已存在的内容（已存在则跳过并提示）。
    - 零第三方依赖，Python 3.8+。
    - 所有路径用 pathlib，Windows / Linux / macOS 通用。
"""
import argparse
import datetime
import shutil
import sys
from pathlib import Path

# Windows 控制台默认 GBK，中文会乱码；统一改成 UTF-8（失败则忽略）
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = SKILL_DIR / "assets" / "templates"

# level -> 需要生成的文件清单（模板名, 目标相对路径模板）
PLANS = {
    "L1": [
        ("intent.md", "specs/{ver}-{slug}/intent.md"),
        ("spec-lite.md", "specs/{ver}-{slug}/spec-lite.md"),
        ("tasks.yaml", "specs/{ver}-{slug}/tasks.yaml"),
        ("acceptance.md", "specs/{ver}-{slug}/acceptance.md"),
        ("CLAUDE.md", "CLAUDE.md"),
        ("constitution.md", "docs/constitution.md"),
        ("glossary.md", "docs/glossary.md"),
    ],
    "L2": [
        ("constitution.md", "docs/constitution.md"),
        ("CLAUDE.md", "CLAUDE.md"),
        ("REVIEW.md", "REVIEW.md"),
        ("glossary.md", "docs/glossary.md"),
        ("intent.md", "specs/{ver}-{slug}/intent.md"),
        ("spec.md", "specs/{ver}-{slug}/spec.md"),
        ("design.md", "specs/{ver}-{slug}/design.md"),
        ("tasks.yaml", "specs/{ver}-{slug}/tasks.yaml"),
        ("acceptance.md", "specs/{ver}-{slug}/acceptance.md"),
        ("retro.md", "specs/{ver}-{slug}/retro.md"),
    ],
    "L3": [
        ("constitution.md", "docs/constitution.md"),
        ("CLAUDE.md", "CLAUDE.md"),
        ("REVIEW.md", "REVIEW.md"),
        ("glossary.md", "docs/glossary.md"),
        ("intent.md", "specs/{ver}-{slug}/intent.md"),
        ("spec.md", "specs/{ver}-{slug}/spec.md"),
        ("design.md", "specs/{ver}-{slug}/design.md"),
        ("tasks.yaml", "specs/{ver}-{slug}/tasks.yaml"),
        ("acceptance.md", "specs/{ver}-{slug}/acceptance.md"),
        ("retro.md", "specs/{ver}-{slug}/retro.md"),
    ],
}

EXTRA_DIRS = ["docs/adr", "eval", "tests"]


def render(text: str, ctx: dict) -> str:
    for k, v in ctx.items():
        text = text.replace("{{%s}}" % k, v)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description="创建 VC-SOP 目录结构")
    ap.add_argument("--project", default=".", help="项目根目录（默认当前目录）")
    ap.add_argument("--version", default="V0.1", help="版本号，如 V0.1")
    ap.add_argument("--slug", default="feature", help="功能短名（英文小写，短横线分词）")
    ap.add_argument("--level", default="L2", choices=["L1", "L2", "L3"], help="执行等级")
    ap.add_argument("--name", default=None, help="项目名（默认取目录名）")
    ap.add_argument("--dry-run", action="store_true", help="只打印将要做什么，不写文件")
    args = ap.parse_args(argv)

    root = Path(args.project).resolve()
    if not root.exists():
        print("[错误] 项目目录不存在: %s" % root)
        return 2
    if not TEMPLATE_DIR.exists():
        print("[错误] 找不到模板目录: %s" % TEMPLATE_DIR)
        return 2

    ctx = {
        "VERSION": args.version,
        "SLUG": args.slug,
        "DATE": datetime.date.today().isoformat(),
        "PROJECT_NAME": args.name or root.name,
    }

    plan = PLANS[args.level]
    created, skipped = [], []

    for tpl_name, rel_tpl in plan:
        rel = rel_tpl.format(ver=args.version, slug=args.slug)
        dst = root / rel
        src = TEMPLATE_DIR / tpl_name
        if not src.exists():
            print("[警告] 模板缺失，跳过: %s" % src)
            continue
        if dst.exists():
            skipped.append(rel)
            continue
        if args.dry_run:
            created.append(rel + "  (dry-run)")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        content = render(src.read_text(encoding="utf-8"), ctx)
        dst.write_text(content, encoding="utf-8")
        created.append(rel)

    for d in EXTRA_DIRS:
        p = root / d
        if p.exists():
            continue
        if args.dry_run:
            created.append(d + "/  (dry-run)")
            continue
        p.mkdir(parents=True, exist_ok=True)
        if d == "eval":
            (p / ".gitkeep").write_text("", encoding="utf-8")
            (p / "README.md").write_text(
                "# eval（只读）\n\n"
                "评测集与指标脚本。**AI 不得修改本目录**；改动需人工签字。\n"
                "每条线上事故应沉淀为一条常驻评测用例。\n",
                encoding="utf-8",
            )
        created.append(d + "/")

    # 把任务状态机脚本复制进项目，方便直接调用
    task_src = SKILL_DIR / "scripts" / "task.py"
    task_dst = root / "scripts" / "task.py"
    if task_src.exists() and not task_dst.exists():
        if args.dry_run:
            created.append("scripts/task.py  (dry-run)")
        else:
            task_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(str(task_src), str(task_dst))
            created.append("scripts/task.py")

    print("== VC-SOP 脚手架（%s, %s-%s）==" % (args.level, args.version, args.slug))
    print("项目根目录: %s" % root)
    if created:
        print("\n已创建:")
        for c in created:
            print("  + %s" % c)
    if skipped:
        print("\n已存在，未覆盖:")
        for s in skipped:
            print("  = %s" % s)
    if not created and not skipped:
        print("\n没有需要创建的内容。")

    print("\n下一步:")
    if args.level == "L1":
        print("  1. 填 specs/%s-%s/intent.md（目标 + 决策 + 范围外）" % (args.version, args.slug))
        print("  2. 填 spec-lite.md（做什么 / 什么算做完 / 不做什么）")
        print("  3. 拆 tasks.yaml，每任务一条 verify")
    else:
        print("  1. 填 docs/constitution.md 与 CLAUDE.md（≤1 页）")
        print("  2. 阶段 1：让 AI 拷问，产出 intent.md + glossary.md")
        print("  3. 阶段 2：写 spec.md，然后 python scripts/spec_check.py specs/%s-%s/spec.md"
              % (args.version, args.slug))
    return 0


if __name__ == "__main__":
    sys.exit(main())
