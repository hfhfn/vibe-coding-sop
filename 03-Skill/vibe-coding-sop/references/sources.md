# 来源映射与引用

> 本 SOP 不是凭空写的。每条核心做法都能追溯到来源。面试时被问"这套东西的依据是什么"，翻这张表。

## 一、来源清单

| 编号 | 来源 | 原始链接 | 提供了什么 |
|---|---|---|---|
| S1 | Anthropic《The AI-Native SDLC Playbook》 | https://academy.claude.com/courses/ai-native-sdlc-playbook ｜ 中文整理：https://github.com/yibie/ai-native-sdlc-playbook | 六阶段循环、产物驱动、intent.md、CLAUDE.md、skills、hooks、evals、指标闭环 |
| S2 | Anthropic《How the Claude Code team does code review》 | https://claude.dev/blog/solving-code-review-at-anthropic/ | 分层评审、风险分级审批、评审收敛、事故变 eval、AI 评审投票机制 |
| S3 | SDD 核心讲义（黑马程序员） | 课程配套讲义（本地保存） | Spec 七要素、异常矩阵、Given/When/Then、五问定位、任务粒度、两道 Gate |
| S4 | Spec Kit / OpenSpec 工具实操 | https://github.com/github/spec-kit ｜ https://github.com/Fission-AI/OpenSpec | 工具选型、delta spec、CI 规范漂移检查、tasks 状态脚本、最小骨架 |
| S5 | AI 编程全流程：从需求到验收（南哥 AGI） | https://www.bilibili.com/video/BV1vRykzrE84/ ｜ https://nangeai.top | 七 Skill 流程、领域词汇表、版本化产物、待核对项、原型走查 |
| S6 | AI-SDLC SOP（pzhcyh） | https://github.com/pzhcyh/AI_Coding_SOP | 执行等级裁剪、AI 工作包、上下文包、偏差分级、追踪链 |
| S7 | vibe-coding-sops（Siborne） | https://github.com/Siborne/vibe-coding-sops | 状态诚实四态、不确定标记、commit 记录 WHY、CLAUDE.md 结构 |
| S8 | vibe-coding-cn（2025Emma） | https://github.com/2025Emma/vibe-coding-cn | 提示词库、胶水编程、编程之道、开发经验 |
| S9 | Antigravity 十个技巧（飞书） | https://ai.feishu.cn/wiki/C5omwZWv7i7SkBkUt1HcKlkfnJt | Plan/Fast 模式、Browser Agent、Artifacts、Knowledge |
| S10 | AI 编程环境搭建指南（飞书） | 飞书文档（本地保存） | 工具链配置 |
| S11 | PRD-Manager 与 Harness Engineering | https://github.com/SteveAiPro/prd-manager | 8 文档边界设计、"环境比模型更重要"的论据 |
| S12 | **09 AI 编程与 Coding Agent 专题** | 本地保存（6 篇深度长文 + 159 张知识卡） | 四代演进、八层架构、上下文五入口、编辑四方式、验证金字塔、权限三平面、八类失效场景、SWE-bench/pass@k、六级接入阶梯、`C/S` 口径 |

> 原始资料（讲义、仓库克隆、飞书文档、PDF 存档，共 278M）因体积与第三方版权原因未包含在本仓库中。上表给出可公开访问的原始链接。

## 二、核心做法 → 来源对照

### 流程结构

| 本 SOP 的做法 | 来源 | 原始表述 |
|---|---|---|
| 六阶段（意图→规格→设计→实现→验收→闭环） | S1 | Plan / Design / Build / Test / Deploy / Maintain 六阶段循环 |
| 每阶段以产物结束，产物触发下一阶段 | S1 | "每个阶段结束都把一个产物写入版本控制，下一个阶段从读取它开始" |
| 四道门禁 | S3 + S1 | S3 的 Gate 1/Gate 2；S1 的"人的注意力集中在关卡处" |
| 两条回路（内回路分钟级 / 外回路周月级） | S1 | "会话被赋予在有人看到之前先自查工作的手段" + "用指标闭合回路" |
| 版本化产物（V0.x 目录） | S5 | "以版本管理"的产物体系 |

### 规格

| 本 SOP 的做法 | 来源 | 原始表述 |
|---|---|---|
| Spec 七要素 | S3 | 背景目标/用户故事/FR/接口契约/异常边界/NFR/AC |
| 异常矩阵用表格 | S3 | "这张表是前后端联调时最省事的东西" |
| AC 用 Given/When/Then | S3 | "可以直接翻译成测试代码，几乎零损耗" |
| Spec 禁止出现技术方案 | S3 | "全文搜不到框架名、表名、类名" |
| 范围外至少 3 条 | S3 | "'范围外'这一栏是性价比最高的一栏" |
| NFR 必须量化 | S3 | "NFR 全部量化（有数字，不是'高性能'）" |

### 设计与任务

| 本 SOP 的做法 | 来源 | 原始表述 |
|---|---|---|
| design 五块（含 ADR） | S3 | 架构/数据/接口/时序/技术决策 |
| 失败降级链路必画 | S3 | "只画了成功时序，没写'向量库挂了怎么办'" |
| 任务 2 小时 + 一条 verify | S3 | "一个任务能在 2 小时内完成，且能用一条命令验证结果" |
| tasks.yaml 带 status | S3 + S4 | S3 的 YAML 示例；S4 的 `check.sh` 状态推进 |
| 并行任务不共享写操作 | S3 | "只有不共享写操作的任务才能并行" |

### 实现

| 本 SOP 的做法 | 来源 | 原始表述 |
|---|---|---|
| 三段式注入 | S3 | "固定上下文 + 当前任务 + 硬约束" |
| 一个任务一个会话 | S4 | "上下文腐烂（Context Rot）是长会话的必然结果" |
| 状态只能由脚本改 | S4 | "状态只能由脚本改，不能由 AI 凭感觉改" |
| 反馈回路优先 | S1 + S2 | S1 "永远给 Claude 一条验证自己工作的途径"；S2 "给 Claude 一个可以跑的东西，要求它展示输出而不是说完成了" |
| 修 bug 先写失败测试 | S1 | "一个在修复之前就存在、而 agent 无法改写的测试，就是 bug 已经消失的证据" |
| 四条红线 | S3 | "不得修改评测集 / 不得调低阈值 / 不得删断言" |
| 状态诚实四态 | S7 | DONE / PENDING VERIFICATION / BLOCKED / PARTIAL |
| 不确定标记 | S7 | `[NEEDS VERIFICATION]` / `[ASSUMPTION: ...]` |
| verifier subagent 用新上下文 | S1 | "用一个全新的上下文窗口再跑一遍，结论不会被当初生成代码的假设所左右" |

### 验收

| 本 SOP 的做法 | 来源 | 原始表述 |
|---|---|---|
| 五问定位（代码排第四） | S3 | "大多数团队一发现问题就去改代码（Q4），于是同样的坑反复踩" |
| 验收三类结论 | S5 | "已通过 / 尚未验证 / 暂缓项及原因" |
| 与原型截图对比 | S5 | "把原型截图和当前实现截图一起丢给 AI，要求按原型 1:1 还原" |
| 待核对项必须处理 | S5 | "待核对项不是噪音，是流程在提醒你'这里还没定'" |

### 交付与闭环

| 本 SOP 的做法 | 来源 | 原始表述 |
|---|---|---|
| 分层评审七层 | S2 | 自验证 / CI / AI 评审 / 安全评审 / 风险分级 / 合并队列 / 可回滚 |
| 风险分级 0/1/2 人 | S2 | "低=0 人，中=1 人，高=2 人" |
| 评审收敛四规则 | S2 | 3 轮上限 / 只审 diff / 按类修 / 不重复 |
| 事故变 eval | S2 | "Any incidents are now an eval" |
| 指标成对看（护栏） | S2 | "只降人工评审时间不看回滚率，等于把时间从评审挪到修 bug" |
| CLAUDE.md 一页以内 | S1 | "让它控制在一页以内，因为 Claude 在会话开始时会把整份文件读完" |
| 同一错误犯两次写进 CLAUDE.md | S1 | "当 Claude 犯同一个错误两次，就把纠正写进 CLAUDE.md" |
| skill 让违规罕见，hook 让违规几乎不可能 | S1 | "skill 让违规变得罕见，hook 让违规几乎不可能发生" |

### 裁剪与治理

| 本 SOP 的做法 | 来源 | 原始表述 |
|---|---|---|
| 三档 L1/L2/L3 | S6 | Level 1 Light / Level 2 Standard / Level 3 Strict |
| 偏差分级 D1-D4 | S6 | "D1 轻微 / D2 中等 / D3 严重 / D4 阻断" |
| 追踪链 FR→AC→任务→代码→用例 | S6 | "PRD Feature → Requirement → Acceptance Criteria → Work Package → Code Change → Test Case → Test Result" |
| AI 上下文包 | S6 | `AI_CONTEXT_PACK.md` 模板 |
| CI 规范漂移检查 | S4 | "改了代码但没改规格就拦下来" |

## 三、本 SOP 相对来源的增量

不是照抄，有三处是整合后的改动：

| 增量 | 来自哪里 | 为什么改 |
|---|---|---|
| **六阶段压成三档可裁剪** | S1 的六阶段 + S6 的四等级 | 社区版本大多太重，小项目直接放弃。三档让人"先用起来" |
| **门禁从"人工签字"改成"脚本 + 风险分级"** | S3 的两道 Gate + S2 的风险分级 | 纯人工门禁在 AI 时代必然成为瓶颈 |
| **"事故变 eval"做成固定动作** | S2 的 eval 实践 | 大多数团队做复盘但不沉淀，流程变成一次性仪式 |
| **把机制层（S12）单独拆出来** | S12 全文 | 流程文档讲"该怎么做"，机制文档讲"为什么这样做有效"。混在一起会让读者分不清"规范要求"和"原理约束" |

## 四、两层的分工

本仓库现在有两层文档，**不要混读**：

| 层 | 文件 | 回答什么 | 读者 |
|---|---|---|---|
| **流程层** | `01-SOP/VC-SOP-v1.0.md`、本 Skill 的 SKILL.md | 该做什么、产物是什么、门禁怎么过 | 项目经理、团队 |
| **机制层** | `05-CodingAgent技术栈/CodingAgent技术栈拆解.md`、`references/agent-internals.md` | 工具内部怎么运作、为什么会失效 | 架构师、面试者、自建 Agent 的人 |

**两层的交叉点只有三处**：验证（金字塔 + 最小验证集）、权限（三平面 + 危险命令）、指标（`C/S` + 定位准确率）。这三处两边都写了，但角度不同——流程层给动作，机制层给理由。

## 五、怎么用这张表

**面试时**：

> "这套东西的结构主要来自三处：Anthropic 的 AI-Native SDLC Playbook、规范驱动开发的 SDD 方法论、以及 Claude Code 团队公开的评审实践。我做的增量是三件：把六阶段压成可裁剪的三档、把门禁从人工签字改成脚本加风险分级、把事故变 eval 做成固定动作。"

**被追问细节时**：翻 §2 的对照表，直接说"这一条来自 X，原始表述是 Y"。

**自己用时**：不确定某条规则为什么存在，回这张表查来源——知道来源才知道它适用的边界。
