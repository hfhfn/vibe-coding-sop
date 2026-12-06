#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VC-SOP 规格自检（Gate 1 的自动化部分）。

用法：
    python spec_check.py specs/V0.1-auth/spec.md
    python spec_check.py specs/V0.1-auth/spec.md --strict   # 有 FAIL 时非零退出

检查项（对应 Gate 1 五问）：
    1. 无技术方案    —— 是否出现框架名 / 表名 / SQL / 类名
    2. 每条 FR 可测  —— FR 是否有编号，且带输入/成功/失败/约束
    3. 异常全覆盖    —— 异常矩阵是否覆盖 参数/权限/不存在/重复/超限/依赖/超时
    4. NFR 量化      —— 是否出现具体数字
    5. 有 Out of Scope —— 是否 ≥3 条
    6. AC 用 GWT     —— 验收标准是否 Given/When/Then

注意：这是启发式检查，不能替代人工评审。它只负责拦住"明显不合格"。
"""
import argparse
import re
import sys
from pathlib import Path

# Windows 控制台默认 GBK，中文会乱码；统一改成 UTF-8（失败则忽略）
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass

# 技术方案词表：出现在 spec 里即为越界（大小写不敏感）
TECH_WORDS = [
    "FastAPI", "Django", "Flask", "Spring", "SpringBoot", "Express", "NestJS",
    "Vue", "React", "Angular", "Svelte", "Element Plus", "Ant Design",
    "MySQL", "PostgreSQL", "MongoDB", "Redis", "Kafka", "RabbitMQ", "Elasticsearch",
    "Docker", "Kubernetes", "K8s", "Nginx", "GraphQL",
    "SQLAlchemy", "MyBatis", "Hibernate", "Prisma", "TypeORM",
    "JWT", "OAuth", "bcrypt", "pgvector",
]

# SQL DDL / 代码块的强特征
SQL_PAT = re.compile(r"\b(CREATE\s+TABLE|ALTER\s+TABLE|CREATE\s+INDEX)\b", re.IGNORECASE)

# 异常矩阵必须覆盖的类别（场景名关键词）
EXCEPTION_CLASSES = {
    "参数缺失/非法": ["参数缺失", "参数非法", "缺少参数", "格式错误", "invalid"],
    "无权限": ["无权限", "越权", "未授权", "forbidden", "403"],
    "资源不存在": ["不存在", "not found", "404"],
    "重复提交": ["重复", "幂等", "duplicate", "409"],
    "频率超限": ["频率", "限流", "超限", "too many", "429"],
    "依赖故障/超时": ["依赖", "不可用", "超时", "timeout", "503", "504", "降级"],
}

FR_PAT = re.compile(r"^#{2,4}\s*FR-\d+", re.MULTILINE)
FR_LOOSE = re.compile(r"\bFR-\d+\b")
AC_PAT = re.compile(r"^#{2,4}\s*AC-\d+", re.MULTILINE)
GWT = re.compile(r"\b(Given|When|Then)\b", re.IGNORECASE)
NUMBER_PAT = re.compile(r"\d")
QUANT_PAT = re.compile(r"\d+\s*(ms|毫秒|s\b|秒|QPS|qps|%|元|天|分钟|次|万|token|MB|GB)")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def section(text: str, title_kw: str):
    """粗取某个二级标题到下一个二级标题之间的内容。"""
    lines = text.splitlines()
    out, inside = [], False
    for line in lines:
        if re.match(r"^##\s+", line):
            if inside:
                break
            if title_kw in line:
                inside = True
                continue
        if inside:
            out.append(line)
    return "\n".join(out)


class Report:
    def __init__(self):
        self.items = []  # (level, name, detail)

    def ok(self, name, detail=""):
        self.items.append(("PASS", name, detail))

    def warn(self, name, detail=""):
        self.items.append(("WARN", name, detail))

    def fail(self, name, detail=""):
        self.items.append(("FAIL", name, detail))

    def print(self):
        icon = {"PASS": "[通过]", "WARN": "[提醒]", "FAIL": "[不通过]"}
        for lv, name, detail in self.items:
            print("%s %s" % (icon[lv], name))
            if detail:
                for d in detail.splitlines():
                    print("        %s" % d)
        fails = sum(1 for i in self.items if i[0] == "FAIL")
        warns = sum(1 for i in self.items if i[0] == "WARN")
        print("\n== 结果：%d 通过 / %d 提醒 / %d 不通过"
              % (len(self.items) - fails - warns, warns, fails))
        return fails


def check(text: str, r: Report):
    # 1. 无技术方案
    hits = []
    for w in TECH_WORDS:
        for m in re.finditer(r"\b%s\b" % re.escape(w), text, re.IGNORECASE):
            line_no = text[:m.start()].count("\n") + 1
            hits.append("L%d: %s" % (line_no, w))
    if SQL_PAT.search(text):
        hits.append("出现 SQL DDL（CREATE/ALTER TABLE 等）")
    if hits:
        r.fail("1. 无技术方案", "spec 里出现了技术选型，应挪到 design.md：\n" + "\n".join(hits[:10]))
    else:
        r.ok("1. 无技术方案")

    # 2. FR 可测
    fr_heads = FR_PAT.findall(text)
    fr_refs = set(FR_LOOSE.findall(text))
    if not fr_heads and not fr_refs:
        r.fail("2. 功能需求（FR）", "没有找到任何 FR-xx。规格必须有编号的功能需求。")
    else:
        n = len(fr_heads) if fr_heads else len(fr_refs)
        missing = []
        for m in FR_PAT.finditer(text):
            start = m.end()
            nxt = re.search(r"^#{2,4}\s*FR-\d+", text[start:], re.MULTILINE)
            block = text[start:start + (nxt.start() if nxt else 1200)]
            need = {"输入": ["输入", "input"], "成功": ["成功", "success"],
                    "失败": ["失败", "异常", "error"], "约束": ["约束", "constraint", "限制"]}
            lack = [k for k, kws in need.items()
                    if not any(kw.lower() in block.lower() for kw in kws)]
            if lack:
                missing.append("%s 缺少: %s" % (m.group(0).strip("# ").strip(), "/".join(lack)))
        if missing:
            r.warn("2. 功能需求（FR）", "共 %d 条 FR，以下条目字段不全：\n%s" % (n, "\n".join(missing)))
        else:
            r.ok("2. 功能需求（FR）", "共 %d 条，字段齐全" % n)

    # 3. 异常矩阵
    exc = section(text, "异常")
    if not exc.strip():
        r.fail("3. 异常与边界", "找不到异常矩阵章节（或为空）。只写 happy path 是上线 500 的直接原因。")
    else:
        low = exc.lower()
        uncovered = [name for name, kws in EXCEPTION_CLASSES.items()
                     if not any(k.lower() in low for k in kws)]
        if uncovered:
            r.fail("3. 异常与边界", "以下类别未覆盖：\n" + "\n".join(uncovered))
        else:
            r.ok("3. 异常与边界", "六类异常均有覆盖")

    # 4. NFR 量化
    nfr = section(text, "非功能")
    if not nfr.strip():
        r.fail("4. 非功能需求（NFR）", "找不到 NFR 章节。")
    else:
        if QUANT_PAT.search(nfr):
            r.ok("4. 非功能需求（NFR）", "检测到量化指标")
        else:
            r.fail("4. 非功能需求（NFR）", "NFR 里没有带单位的数字。不许写'高性能''尽量快'。")

    # 5. Out of Scope
    oos = section(text, "范围外")
    if not oos.strip():
        r.fail("5. 范围外（Out of Scope）", "找不到'范围外'章节。")
    else:
        items = [l for l in oos.splitlines()
                 if re.match(r"^\s*(\d+[.)、]|[-*])\s+\S", l) and "<!--" not in l]
        if len(items) >= 3:
            r.ok("5. 范围外（Out of Scope）", "共 %d 条" % len(items))
        else:
            r.fail("5. 范围外（Out of Scope）", "只有 %d 条，要求 ≥3 条明确列出本期不做的事。" % len(items))

    # 6. AC 用 GWT
    ac_heads = AC_PAT.findall(text)
    if not ac_heads:
        r.fail("6. 验收标准（AC）", "没有找到 AC-xx。")
    else:
        gw = len(GWT.findall(text))
        if gw >= len(ac_heads) * 2:
            r.ok("6. 验收标准（AC）", "共 %d 条，Given/When/Then 使用充分" % len(ac_heads))
        else:
            r.warn("6. 验收标准（AC）",
                   "共 %d 条 AC，但 Given/When/Then 只出现 %d 次；建议全部改成 GWT 句式。" % (len(ac_heads), gw))


def check_lite(text: str, r: Report):
    """L1 轻量规格（spec-lite.md）的检查项：只保留三样东西。"""
    # 1. 无技术方案
    hits = []
    for w in TECH_WORDS:
        for m in re.finditer(r"\b%s\b" % re.escape(w), text, re.IGNORECASE):
            line_no = text[:m.start()].count("\n") + 1
            hits.append("L%d: %s" % (line_no, w))
    if SQL_PAT.search(text):
        hits.append("出现 SQL DDL")
    if hits:
        r.fail("1. 无技术方案", "L1 规格同样不该写技术选型：\n" + "\n".join(hits[:10]))
    else:
        r.ok("1. 无技术方案")

    # 2. 做什么：功能点 ≥3
    func = section(text, "做什么")
    f_rows = [l for l in func.splitlines() if re.search(r"\bF\d+\b", l)]
    if len(f_rows) >= 3:
        r.ok("2. 做什么", "共 %d 条功能点" % len(f_rows))
    else:
        r.fail("2. 做什么", "功能点只有 %d 条，L1 建议 ≥3 条可测的功能点。" % len(f_rows))

    # 3. 什么算做完：验收 ≥2 条且每条有"怎么验证"
    acc = section(text, "什么算做完")
    a_rows = [l for l in acc.splitlines() if re.search(r"\bA\d+\b", l)]
    if len(a_rows) >= 2:
        r.ok("3. 什么算做完", "共 %d 条验收标准" % len(a_rows))
    else:
        r.fail("3. 什么算做完", "验收标准只有 %d 条，至少 2 条，且每条要有'怎么验证'。" % len(a_rows))

    # 4. 明确不做什么 ≥3
    oos = section(text, "不做什么")
    items = [l for l in oos.splitlines()
             if re.match(r"^\s*(\d+[.)、]|[-*])\s+\S", l) and "<!--" not in l]
    if len(items) >= 3:
        r.ok("4. 明确不做什么", "共 %d 条" % len(items))
    else:
        r.fail("4. 明确不做什么", "只有 %d 条，要求 ≥3 条。" % len(items))


def main(argv=None):
    ap = argparse.ArgumentParser(description="VC-SOP 规格自检（Gate 1 自动化部分）")
    ap.add_argument("spec", help="spec.md 或 spec-lite.md 路径")
    ap.add_argument("--strict", action="store_true", help="有 FAIL 时返回非零退出码")
    ap.add_argument("--lite", action="store_true", help="按 L1 轻量规格检查（文件名含 spec-lite 时自动启用）")
    args = ap.parse_args(argv)

    p = Path(args.spec)
    if not p.exists():
        print("[错误] 文件不存在: %s" % p)
        return 2

    text = read(p)
    is_lite = args.lite or "spec-lite" in p.name.lower()
    print("== 规格自检%s: %s\n" % ("（L1 轻量）" if is_lite else "", p))
    r = Report()
    if is_lite:
        check_lite(text, r)
    else:
        check(text, r)
    fails = r.print()

    print("\n提醒：本检查是启发式的，不能替代人工评审（Gate 1 第 5 问：业务方能否签字）。")
    if fails and args.strict:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
