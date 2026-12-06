# vibe-coding-sop

> 生产级 Vibe Coding 标准作业流程（VC-SOP）的 Claude Code Skill。
> 把「跟 AI 聊天写代码」变成「用可评审、可验证、可追溯的产物驱动交付」。

## 它解决什么问题

AI 让写代码变便宜了，但**说清楚**和**验收**变贵了。
不把这两头管住，生成速度提升 10 倍，交付速度只提升 1 倍，剩下 9 倍全变成返工。

这个 Skill 提供：

- 六阶段 × 四门禁的流程骨架
- 10 份可直接用的产物模板
- 3 个可执行脚本（脚手架 / 任务状态机 / 规格自检）
- 1 个护栏 hook + 1 个 CI 检查
- 12 条可直接粘贴的提示词
- 反模式库与完整示例走查

## 目录

```text
vibe-coding-sop/
├── SKILL.md                          # 主文件：流程、门禁、纪律（Claude 加载这个）
├── README.md                         # 本文件：给人看的说明
├── references/
│   ├── stages.md                     # 六阶段操作详解（进阶段时读对应小节）
│   ├── anti-patterns.md              # 反模式库与救场（含八类环境失效）
│   ├── agent-internals.md            # Coding Agent 内部机制速查
│   ├── prompt-pack.md                # 12 条可粘贴提示词
│   ├── example-walkthrough.md        # 完整示例：从一句话到可验收
│   └── sources.md                    # 每条做法的来源映射
├── assets/templates/                 # 10 份产物模板
│   ├── constitution.md               # 项目宪法
│   ├── CLAUDE.md                     # 项目说明书
│   ├── REVIEW.md                     # 评审策略
│   ├── glossary.md                   # 领域词汇表
│   ├── intent.md                     # 意图（阶段 1）
│   ├── spec.md                       # 规格（阶段 2，L2/L3）
│   ├── spec-lite.md                  # 轻量规格（L1）
│   ├── design.md                     # 设计（阶段 3）
│   ├── tasks.yaml                    # 任务清单
│   ├── acceptance.md                 # 验收报告（阶段 5）
│   └── retro.md                      # 复盘（阶段 6）
└── scripts/
    ├── scaffold.py                   # 初始化目录结构（只建缺失，不覆盖）
    ├── task.py                       # 任务状态机（状态唯一入口）
    ├── spec_check.py                 # 规格自检（Gate 1 自动化部分）
    ├── hooks/
    │   ├── protect-tests.sh          # 修复期间禁止改测试
    │   └── settings.example.json     # hooks 配置示例
    └── ci/
        └── spec-drift.sh             # 规范漂移检查
```

## 安装

把整个目录放到项目的 `.claude/skills/vibe-coding-sop/`，或在 `~/.claude/skills/` 下全局安装。

验证：新开一个会话，问「列出可用技能」，能看到 `vibe-coding-sop` 即安装成功。

## 快速开始

```bash
# 1. 初始化（L2 标准档）
python .claude/skills/vibe-coding-sop/scripts/scaffold.py \
  --project . --version V0.1 --slug auth --level L2

# 2. 填 docs/constitution.md 与 CLAUDE.md，然后开始阶段 1

# 3. 写完 spec 后自检
python scripts/spec_check.py specs/V0.1-auth/spec.md

# 4. 任务状态（唯一入口）
python scripts/task.py next   --specs specs/V0.1-auth
python scripts/task.py done T03 --specs specs/V0.1-auth
python scripts/task.py status --specs specs/V0.1-auth
```

依赖：Python 3.8+，零第三方依赖（装了 PyYAML 会更好，没装也能跑）。

## 三档裁剪

| 档 | 适用 | 产物 |
|---|---|---|
| L1 | 原型、小工具、个人项目 | intent + spec-lite + tasks + acceptance |
| L2 | 要上线的业务功能 | 全部 10 份 |
| L3 | 生产系统、多 AI、强合规 | L2 + 基线管理 + 追踪矩阵 + 强制 hooks + 评测门禁 |

判断标准：**这次改动的返工代价有多大**。

## 什么时候不要用

- 一次性脚本、数据清洗
- 换配色、调间距、加动效
- 技术选型探针

这些直接 Vibe，跑完就扔。

## 三条铁律

1. 实现者不能批准自己——AI 的 approve 不算人的 approve。
2. 状态只能由证据改——`task.py done` 先跑 verify，通过才改状态。
3. 提出改动的人对结果负责。

## 脚本说明

### scaffold.py

只创建缺失文件，**绝不覆盖**已有内容。支持 `--dry-run`。

### task.py

`tasks.yaml` 状态的**唯一**修改入口：

- `next`：打印下一个 todo 任务及其 verify 命令
- `done <id>`：**先跑 verify**，失败则不改状态并非零退出
- `block <id>`：标记阻塞
- `status` / `list`：查看进度

优先用 PyYAML 解析；未安装时退回内置解析器（适配本 Skill 的模板格式）。

### spec_check.py

启发式检查 Gate 1 的前 5 问：

1. 无技术方案（框架名 / 表名 / SQL DDL）
2. FR 字段完整性
3. 异常矩阵覆盖 6 类
4. NFR 带单位数字
5. 范围外 ≥3 条
6. AC 使用 Given/When/Then

文件名含 `spec-lite` 或加 `--lite` 时，自动切换到 L1 的四项检查（无技术方案 / 功能点 ≥3 / 验收 ≥2 / 不做什么 ≥3）。

`--strict` 时有 FAIL 返回非零退出码，可用于 CI。

**注意**：它不能替代人工评审（第 6 问"业务方能否签字"必须人做）。

### hooks/protect-tests.sh

修复期间（`VC_FIXING=1`）拦截对 `tests/` 与 `eval/` 的写入。
**用权限强制，不靠提示词。**

### ci/spec-drift.sh

改了 `src/` 却没改 `specs/` 就拦下来。能拦住 80% 的文档漂移。

## 文件大小

- `SKILL.md` 约 400 行（Claude 每次加载）
- `references/` 按需读取，不占常驻上下文

## 版本

v1.0 —— 基于 Anthropic AI-Native SDLC Playbook、SDD 方法论、Claude Code 团队评审实践整合。
来源映射见 `references/sources.md`。
