# {{PROJECT_NAME}}

> 给 AI 的项目说明书：新人入职第一天需要的信息。**控制在 1 页以内**——AI 每次会话都会读完整份，过时内容只会白白占用上下文。
> 小规则：AI 同一个错误犯第二次，就把纠正写进这里。

## Commands

- Build: `make build`（必须以 `Build succeeded` 结束）
- Test: `make test`（全绿；绝不跳过或删除失败的测试）
- Lint: `make lint`（零警告）
- Dev: `make dev`（本地启动，端口见 README）

## Conventions

- <语言/版本>，<禁止引入的依赖>
- <金额/时间/ID 等关键数据类型的约定>
- 每个接口必须有集成测试，放在 `<目录>`

## Architecture

- `api/` 放控制器，`core/` 放领域逻辑，`adapters/` 对接外部系统
- 依赖方向单向：api → core → adapters，禁止反向依赖
- <生成代码/冻结包的位置与规则>

## Things Claude gets wrong

- 不要升级依赖版本，平台组统一管理
- `<已冻结的包>` 已冻结，改动一律进 `<新包>`
- <其他历史踩坑>

## 验证你的工作

报告任何任务完成之前，先运行 build / test / lint 三项，并把**原始输出**贴出来。
如果测试失败，修代码，而不是修测试。

## 当前版本

- 版本：{{VERSION}}
- 规格目录：`specs/{{VERSION}}-{{SLUG}}/`
- 先读：`docs/constitution.md` → `specs/{{VERSION}}-{{SLUG}}/spec.md` → `design.md` → `tasks.yaml`
