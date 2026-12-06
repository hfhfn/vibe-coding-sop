# 评审指令（REVIEW.md）

> 由 code owner 维护，告诉评审者「在这部分代码里，什么才算问题」。
> 好用的 REVIEW.md 都很短：说清失败的形态、限制 nit 数量、列出跳过的路径、要求给出文件与行号。

## Passes

跑三遍，每条 finding 标注属于哪一遍：

- **Bugs**：逻辑错误、边界破坏、隐蔽回归
- **Security**：注入风险、鉴权缺口、日志里的 PII
- **Compliance**：是否与 `spec.md` / `design.md` / `docs/constitution.md` 一致

## What "Important" means here

Important 只留给会**破坏行为、泄露数据或违反策略**的问题。
风格、命名、格式一律算 nit。

## Cap the nits

每次最多报 5 条 nit，其余汇总成一个计数，不逐条列。

## Do not report

- `src/gen/` 下的生成文件
- CI 已经强制检查的内容（lint、类型、格式化）
- 纯重命名或纯移动导致的 diff

## Evidence required

每条 finding 必须给出 **文件路径 + 行号**，以及「什么输入会触发什么错误结果」。
不接受"这段可能有问题"这种猜测。

## Output format

先给一行计数（`Important: N, Nit: M`），再按严重度列 finding；没有问题就明确写"无需修改"。
