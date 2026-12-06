# 示例走查：从一句话到可验收

> 用一个完整的小例子把六阶段跑一遍。**所有产物都是真实可用的**，可以直接当范本。
> 例子：一个"阅读进度同步"的小功能（前端 + 后端，涉及权限，属于 L2）。

---

## 0. 起点

用户说：

> "我想让用户在电脑上读到第三章，换手机登录后能接着读。"

这句话里已经藏了 5 个未决问题：账号体系？进度存哪？多久同步一次？多设备冲突怎么办？没登录能用吗？

**不要直接开写。** 先走阶段 1。

---

## 1. 阶段 1：意图对齐（AI 拷问）

### AI 的提问（节选，每轮带推荐答案）

| # | 问题 | AI 推荐 | 人的决策 | 理由 |
|---|---|---|---|---|
| 1 | 进度存哪？ | 仅存浏览器 localStorage | **账号 + 后端数据库** | "仅本地"不符合跨设备预期 |
| 2 | 没登录能用吗？ | 不能 | **能读，但不记进度** | 降低首次使用门槛 |
| 3 | 多久同步一次？ | 每次翻页 | **每 30 秒或离开页面时** | 每次翻页太频繁，浪费请求 |
| 4 | 多设备同时读同一本书？ | 以最后写入为准 | **以最后写入为准，冲突时提示** | MVP 先简单，冲突概率低 |
| 5 | 支持哪些格式？ | 只支持 EPUB | **只支持 EPUB** | 范围外 |
| 6 | 本版本明确不做什么？ | — | **不做书签、不做批注、不做多端实时同步** | 范围控制 |

**注意第 1、2、3、4 条**：AI 给了推荐，但只有人拍板才算数。这就是"决策（人拍板）"表的意义。

### 产物：intent.md

```markdown
# 意图：阅读进度同步
Status: draft  Version: V0.1

## 问题
用户在电脑上读到第三章中段，换手机后要自己找位置，体验割裂。

## 期望结果
登录后，任意设备打开同一本书，自动恢复到上次阅读位置。

## 受影响用户与系统
读者、账号系统、书架服务、阅读器前端。

## 约束
进度数据不含正文内容；只记录 章节ID + 段内偏移。

## 决策（人拍板）
| # | 问题 | AI 推荐 | 人的决策 | 理由 |
|---|---|---|---|---|
| D1 | 进度存哪 | 仅 localStorage | 账号 + 后端数据库 | 跨设备是核心诉求 |
| D2 | 未登录能否读 | 不能 | 能读，但不记进度 | 降低首次门槛 |
| D3 | 同步时机 | 每次翻页 | 每 30 秒或离开页面 | 减少请求 |
| D4 | 多设备冲突 | 以最后写入为准 | 以最后写入为准，冲突提示 | MVP 先简单 |

## 范围外
1. 不做书签
2. 不做批注
3. 不做多端实时同步（只做"打开时恢复"）
```

---

## 2. 阶段 2：规格（Gate 1）

### spec.md 的关键部分

```markdown
## 3. 功能需求（FR）

### FR-01 记录阅读进度
- 输入：book_id（必填）、chapter_id（必填）、offset（整数，≥0，必填）
- 成功：返回 204，服务端保存该用户在该书的最新进度
- 失败：见异常矩阵
- 约束：同一用户同一本书只保留一条最新记录（覆盖式）

### FR-02 打开书籍时恢复进度
- 输入：book_id（必填）
- 成功：返回 {chapter_id, offset, updated_at}
- 失败：无记录时返回 204（不报错）
- 约束：未登录用户不调用此接口

### FR-03 未登录可读但不记进度
- 输入：无
- 成功：可正常阅读，不产生任何进度记录
- 失败：无
- 约束：不得在未登录状态写入任何进度数据

## 4. 异常与边界

| 场景 | 触发条件 | HTTP | 业务码 | 用户可见提示 |
|---|---|---|---|---|
| 参数缺失 | 缺 book_id/chapter_id/offset | 400 | PROGRESS_MISSING_PARAM | 数据异常，请重试 |
| 参数非法 | offset 为负 / chapter_id 不存在 | 400 | PROGRESS_INVALID_PARAM | 数据异常，请重试 |
| 无权限 | 用户无权访问该书 | 403 | PROGRESS_FORBIDDEN | 无权访问该书 |
| 资源不存在 | book_id 不存在 | 404 | PROGRESS_BOOK_NOT_FOUND | 书籍不存在 |
| 重复提交 | 30 秒内重复上报同一位置 | 204（幂等） | — | 无 |
| 频率超限 | 同用户 60s 内 >30 次 | 429 | PROGRESS_TOO_MANY_REQUESTS | 操作过于频繁 |
| 依赖故障 | 数据库不可用 | 503 | PROGRESS_SERVICE_UNAVAILABLE | 服务暂不可用 |
| 超时 | 下游超时 2s | 504 | PROGRESS_TIMEOUT | 请稍后重试 |

## 6. 非功能需求（NFR）

| 维度 | 指标 |
|---|---|
| 性能 | 上报接口 P95 < 100ms；恢复接口 P95 < 150ms |
| 并发 | 单实例 500 QPS |
| 数据 | 进度记录保留至用户删除账号 |
| 安全 | 只能读写自己的进度；日志不含正文与章节内容 |
| 可观测 | 每次上报记录 user_id、book_id、耗时、结果 |

## 7. 验收标准（AC）

### AC-01 跨设备恢复
- Given 用户 alice 已在电脑上报进度（第 3 章，offset 1200）
- When 用 alice 登录手机端并打开同一本书
- Then 打开位置为第 3 章 offset 1200
- And 接口耗时 < 150ms

### AC-02 未登录不写进度
- Given 用户未登录
- When 阅读并翻页 10 次
- Then 服务端无任何该设备的进度记录
- And 阅读功能正常

### AC-03 覆盖式更新
- Given 用户已有进度（第 2 章）
- When 上报新进度（第 5 章）
- Then 数据库中该书只有一条记录，且为第 5 章

## 8. 范围外（本版本不做）
1. 不做书签
2. 不做批注
3. 不做多端实时同步
```

### 跑自检

```bash
$ python scripts/spec_check.py specs/V0.1-progress/spec.md
[通过] 1. 无技术方案
[通过] 2. 功能需求（FR）   共 3 条，字段齐全
[通过] 3. 异常与边界        六类异常均有覆盖
[通过] 4. 非功能需求（NFR）  检测到量化指标
[通过] 5. 范围外（Out of Scope） 共 3 条
[通过] 6. 验收标准（AC）    共 3 条，Given/When/Then 使用充分

== 结果：6 通过 / 0 提醒 / 0 不通过
```

**但 Gate 1 还没过**：自检只覆盖前 5 问，第 6 问"业务方能否签字"必须人来做。

---

## 3. 阶段 3：设计与拆解（Gate 2）

### design.md 关键部分

```markdown
## 1. 架构视图
Client → ProgressController → ProgressService → ProgressRepository → DB
                                          ↘ AuthMiddleware（鉴权）

依赖方向单向：Controller 不得直接访问 Repository。

## 2. 数据模型
CREATE TABLE reading_progress (
  user_id    BIGINT NOT NULL,
  book_id    BIGINT NOT NULL,
  chapter_id VARCHAR(64) NOT NULL,
  offset     INT NOT NULL CHECK (offset >= 0),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, book_id)
);
-- 覆盖式：ON CONFLICT (user_id, book_id) DO UPDATE

## 4. 关键流程

### 4.1 正常链路
Client --POST /progress--> Controller --校验--> Service
  --upsert--> Repository --> DB
  --204--> Client

### 4.2 失败与降级链路
| 链路 | 触发条件 | 行为 | 日志标记 |
|---|---|---|---|
| 鉴权失败 | token 无效 | 401，不写库 | auth_fail |
| 限流 | 60s 内 >30 次 | 429，返回 Retry-After | rate_limited |
| 数据库不可用 | 连接池耗尽 | 503，前端静默重试 3 次 | degraded=true |
| 恢复时无记录 | 首次阅读 | 204，前端从头开始 | no_progress |

## 5. ADR-001 为什么用 upsert 而不是先查后写
- 选择：ON CONFLICT DO UPDATE
- 否决：先 SELECT 再 INSERT/UPDATE（两次往返，且有竞态）
- 代价：依赖 PostgreSQL 的 ON CONFLICT 语法，换库需改
- 影响：FR-01
```

### tasks.yaml

```yaml
feature: progress-V0.1
tasks:
  - id: T01
    title: 建 reading_progress 表 + 迁移
    depends_on: []
    parallel: true
    inputs: [FR-01, "design.md#2-数据模型"]
    done_when:
      - 迁移可正向执行、可回滚
      - 主键 (user_id, book_id) 存在
    verify: pytest tests/test_migration.py -k progress
    status: done

  - id: T02
    title: 实现 POST /progress（upsert + 鉴权）
    depends_on: [T01]
    parallel: false
    inputs: [FR-01, "design.md#3-接口契约"]
    done_when:
      - 正常上报返回 204
      - 同一用户同一书只保留一条
      - 未登录返回 401
    verify: pytest tests/test_progress.py -k "post and not invalid"
    status: todo

  - id: T03
    title: 实现 GET /progress（恢复，无记录返回 204）
    depends_on: [T01]
    parallel: true
    inputs: [FR-02]
    done_when:
      - 有记录返回 chapter_id + offset + updated_at
      - 无记录返回 204 而不是 404
    verify: pytest tests/test_progress.py -k get
    status: todo

  - id: T04
    title: 参数校验与异常矩阵（400/403/404/429/503/504）
    depends_on: [T02]
    parallel: false
    inputs: [FR-01, "spec.md#4-异常与边界"]
    done_when:
      - 8 类异常各有对应用例
      - 业务码与 spec 完全一致
    verify: pytest tests/test_progress.py -k "invalid or forbidden or not_found"
    status: todo

  - id: T05
    title: 前端：30 秒节流上报 + 离开页面时上报
    depends_on: [T02]
    parallel: false
    inputs: [FR-01, "intent.md#决策"]
    done_when:
      - 30 秒内多次翻页只上报一次
      - 页面卸载时触发一次上报（用 sendBeacon）
    verify: npm test -- --grep "progress throttle"
    status: todo
```

**Gate 2 检查**：

```text
[✓] 每条 FR 都有落点：FR-01→T02/T04/T05，FR-02→T03，FR-03→T05
[✓] 没有超出 spec 的功能
[✓] 失败降级链路画了（4 条）
[✓] 技术选型有 ADR（为什么用 upsert）
```

---

## 4. 阶段 4：实现（Gate 3）

### 注入示例（T02）

```text
【固定上下文】
（附 docs/constitution.md 全文）

【当前任务】
T02 实现 POST /progress（upsert + 鉴权）
- 关联：FR-01、design.md#3-接口契约
- 完成标准：
  1. 正常上报返回 204
  2. 同一用户同一书只保留一条
  3. 未登录返回 401
- verify: pytest tests/test_progress.py -k "post and not invalid"

【硬约束】
只实现本任务范围内的代码；不得修改 spec.md / design.md / tests/ 下已有测试；
不得改动 T03 的接口签名；完成后运行 verify 命令并贴出原始输出。
```

### AI 的回复（带状态块）

```
实现完成。新增 ProgressController.post_progress 与 ProgressService.upsert。

---
Status: DONE
Done: 新增 api/progress.py 的 POST 处理、services/progress.py 的 upsert、
      新增 tests/test_progress.py 的 3 个用例
Not done: 无
Verification:
[x] pytest tests/test_progress.py -k "post and not invalid" → 3 passed in 0.42s
[x] git diff --stat → api/progress.py | 38 +, services/progress.py | 21 +, tests/test_progress.py | 45 +
Uncertain: 无
Next: T04 参数校验与异常矩阵
```

### Gate 3：脚本改状态

```bash
$ python scripts/task.py done T02 --specs specs/V0.1-progress
== 运行 verify: pytest tests/test_progress.py -k "post and not invalid"
3 passed in 0.41s

[通过] T02 → done
```

**如果 verify 失败**：

```bash
$ python scripts/task.py done T04 --specs specs/V0.1-progress
== 运行 verify: pytest tests/test_progress.py -k "invalid or forbidden or not_found"
1 failed, 2 passed

[失败] verify 退出码 1，状态未修改。
修代码，不要改 verify 命令、测试或阈值。
```

---

## 5. 阶段 5：验收（Gate 4）

### 验收时发现的问题

测试发现：**同一用户 30 秒内重复上报同一位置，返回了 429 而不是 204（幂等）**。

### 五问定位

```text
Q1 Spec 写错？   → spec 异常矩阵里明确写了"重复提交 → 204（幂等）" → 没写错
Q2 设计偏了？    → design 的失败链路表里没有"重复提交"这一行 → 偏了！
Q3 任务漏了？    → T04 只覆盖了 invalid/forbidden/not_found，没覆盖重复 → 漏了
Q4 代码问题？    → 不是根因（代码按设计实现，设计里就没这条）
Q5 测试缺口？    → 有缺口（没有幂等用例）
```

**结论**：根因在 Q2（设计漏了失败链路）和 Q3（任务漏了用例）。补 design 的一行 + 补 T04b，不是改代码。

**这正是五问定位的价值**：如果直接改代码，下次换个接口还会漏。

### acceptance.md

```markdown
# 验收报告：progress V0.1

## 结论
已通过 3 / 待验证 0 / 暂缓 0 / 不通过 0 —— 可发布

## 逐条对账
| AC | 结论 | 证据 | 备注 |
|---|---|---|---|
| AC-01 跨设备恢复 | 通过 | test_progress.py::test_cross_device → passed；耗时 87ms | |
| AC-02 未登录不写 | 通过 | test_progress.py::test_anonymous_no_write → passed | |
| AC-03 覆盖式更新 | 通过 | test_progress.py::test_upsert_overwrite → passed | |

## 偏差记录
| 偏差 | 根因层级 | 处理 | 状态 |
|---|---|---|---|
| 重复上报返回 429 而非 204 | Q2 设计漏了失败链路 + Q3 任务漏了用例 | 补 design 失败链路一行 + 补 T04b | 已关闭 |

## 未覆盖项与风险
| 风险 | 影响 | 上线前必须做什么 | 负责人 |
|---|---|---|---|
| 未做多设备并发压测 | 极端情况下可能丢进度 | staging 跑 100 并发 10 分钟 | 张三 |
```

---

## 6. 阶段 6：交付与闭环

### PR 描述

```markdown
## 做了什么
实现阅读进度跨设备同步（V0.1）。

## 为什么
用户在电脑上读到第三章，换手机后要自己找位置。

## 怎么验证
- pytest tests/test_progress.py → 12 passed
- 手动：电脑上报进度 → 手机登录 → 打开同书 → 位置一致（附截图）

## 风险与回滚
- 新增表 reading_progress，迁移可回滚
- 功能开关 `progress_sync`，关闭后前端退回本地存储

## 评审要点
- design.md#5 ADR-001：为什么用 upsert 而不是先查后写
```

### 指标记录

| 指标 | 上一轮 | 本轮 |
|---|---|---|
| 一次通过率 | 62% | 75% |
| 平均返工轮数 | 1.9 | 1.4 |
| 需求到验收周期 | 6 天 | 4 天 |
| 回滚 / 事故 | 0 | 0 |

### retro.md

```markdown
## 1. 哪条验收标准没提前写清楚？
"重复提交要幂等"写进了 spec，但没进 design 的失败链路表。
→ 改 design 模板：失败链路表增加"幂等/重复提交"一行。

## 2. 哪个门禁本该拦住却没拦住？
Gate 2 的"失败链路想清楚了吗"只检查了"有没有画"，没检查"是否覆盖 spec 的异常矩阵"。
→ 在 Gate 2 检查项里加一句："design 的失败链路表必须逐行对应 spec 异常矩阵"。

## 3. 哪类返工出现了两次以上？
参数校验类返工出现了 2 次。
→ 写进 CLAUDE.md："新增接口必须一次性实现 spec 异常矩阵的全部行，不得分批"。

## 4. 下次同类项目能省掉哪一步？
进度类功能不需要单独画时序图（链路太简单），可以合并到接口契约里。
→ 更新裁剪指南：简单 CRUD 的 design 可省略时序图，但失败链路表不能省。
```

---

## 7. 这个例子示范了什么

| 阶段 | 关键动作 | 如果没有会怎样 |
|---|---|---|
| 意图对齐 | 6 个问题 + 4 个人拍板决策 | AI 自己决定存本地，做完发现不对 |
| 规格 | 3 条 FR + 8 类异常 + 3 条 AC | 只写"能同步"，上线后到处是边界 bug |
| 设计 | 失败链路 4 条 + 1 个 ADR | 数据库挂了直接 500，换库时不知道为什么用 upsert |
| 实现 | 三段式注入 + 状态块 | 上下文腐烂，AI 忘了约束 |
| 验收 | 五问定位 | 改代码治标，下次换个接口还漏 |
| 闭环 | 4 个复盘问题 | 同样的问题下个项目再犯 |

**最重要的一行**：那个"重复上报返回 429"的 bug，根因不在代码，在设计和任务拆解。**这就是为什么五问定位把代码排在第四位。**
