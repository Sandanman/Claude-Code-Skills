# 预编排流程：AI Native 交付全链路（ai-native-delivery）

> 预编排流程是 orchestrator 内预先定义的多主 Skill 固定链路。命中后直接按 Durable Path 执行，不再逐个询问「选哪个 Skill」，各阶段之间的产物和上下文由本文件约定。
> 索引见 `.claude/skills/orchestrator/pipelines_register.md`。

## 1. 使用方式

用户这样说即可触发：

```text
按完整研发流程开发 {需求}
```

同义说法：走完整流程、需求到上线、端到端开发、AI Native 流程、从需求到合入、按工作流开发、完整交付流程。

**与 `frontend-page-development` 的区别**：本流程覆盖服务端与前端双轨、测试执行与修复闭环、代码 Review、PR 门禁和发布，直到上线；`frontend-page-development` 只到前端代码生成。

## 2. 总链路

```text
S1  需求拆分与验收标准        requirement-generator
        ↓ G1（AC 可执行）
     ┌──────────────┴──────────────┐
S2A 服务端数据与接口设计      S2B 页面交互设计（必选）
    code-generator(design)        page-layout-designer
     ↓ G2                          ↓ G2 + G2B（页面设计完整）
S3A 服务端代码生成            S3B 前端代码生成
    code-generator                code-generator
     └──────────────┬──────────────┘
        ↓ G3（编译/类型通过）
S4  测试生成与执行            test-generator
        ↓ G4（全绿）
S5  失败修复与回归            bug-solver      ←──┐
        ↓ G4 未通过时回到 S5 ───────────────────┘
S6  代码 Review                code-review
        ↓ G5（无 blocker）
S7  PR 与合入门禁              git-assistant（pr-creation）
        ↓ G6（Required Check 全绿）
S8  打包与上线                deploy-helper
        ↓
S9  线上反馈回流（可选）       bug-solver
```

**执行模式**：S2A 与 S2B 为两条可并行的计划轨道，其余阶段串行。计划层只表示可并行分组，不代表运行时已并发；运行环境不具备状态隔离与失败合并能力时，按 `serial_by_default` 顺序执行。

## 3. 输入识别与起点

先判定输入的 `input_kind`，再决定 S1 的执行方式。无法判断时用 `AskUserQuestion` 询问一次。

| `input_kind` | 判定依据 | S1 处理 |
|--------------|----------|---------|
| `prototype_url` | 原型页面 URL | 执行，走 requirement-generator 的「原型链接模式」 |
| `requirement_doc` | 已有 `requirements_*.json` / `.md` | 跳过并校验；须含 `test_cases` 的 `ac_id` 与 `assertion`，否则回 S1 补齐 |
| `other_doc_or_text` | 其他文档、图片、自然语言 | 执行，走通用模式 |

起点可由已有产物前移：已存在可运行的服务端设计时 S2A 可跳过。跳过阶段必须在摘要中显式标记原因，不得静默省略。

**S2B 不属于默认可跳过阶段**。只有以下情形允许跳过：

1. S1 产出的 `frontend_modules` 为空（纯服务端需求）；
2. 用户明确指定 `stop_after` 为 S1 或 S2A；
3. 已存在的 `page-layout.json` 通过 G2B 全部字段校验，且覆盖本次所有 `frontend_modules`。

以下做法一律不允许：

- 用需求文档中的布局描述、文字说明或原型截图代替 `page-layout.json`；
- 以「需求里已经写清楚页面怎么排」为理由跳过 S2B；
- 先写前端代码、事后再补页面设计。

未通过 G2B 就进入 S3B 视为流程违规：必须回到 S2B 补齐页面设计，再重新生成受影响页面的代码。

用户明确说「只做到某阶段」时，在该阶段结束后停止并标记 `stop_after`。

## 4. 阶段定义

### S1：需求拆分与验收标准（requirement-generator）

| 项 | 内容 |
|----|------|
| 输入 | `input_kind` 对应的文档、链接或文本 |
| 执行 | 按其 SKILL.md 执行；强制包含 `requirement-decomposition` 的分层拆分 |
| 关键要求 | 产出 server / frontend / shared 分层模块；服务端按数据模块拆分并给出 `data_entities` 与 `api_endpoints`；每条 AC 必须带可执行 `assertion` |
| 产出 | `docs/lijianxin/requirement-generator/requirements_{需求名称}.json` 与 `.md` |
| 完成标准 | 完成后校验 `passed` 或 `partial`，且 `ac_coverage` 完整 |

**G1 关卡**：每条 AC 都有 `ac_id` 与 `assertion`，且 `contract_gap` 为空或有明确说明；否则回到 S1 补齐，不进入 S2。

### S2A：服务端数据与接口设计（code-generator · design 阶段）

| 项 | 内容 |
|----|------|
| 输入 | S1 的 `data_entities`、`api_endpoints`、状态与业务规则 |
| 执行 | 执行 `tech-stack-detection`（含服务端栈与数据层）与 `code-design`，**不生成代码** |
| 产出 | 数据表结构（字段/类型/索引/关系）、迁移方案、接口契约（method/path/请求/响应/错误码） |
| 完成标准 | 每个 server 模块的主实体都有完整表结构；每个 `api_endpoints` 都有请求响应定义 |

> 说明：当前无独立的 `data-schema-designer` Skill，本阶段由 `code-generator` 的设计能力承担；向量库与 AI 能力设计需在共享上下文中显式记录切片策略、embedding 模型与检索参数。

### S2B：页面交互设计（page-layout-designer）

| 项 | 内容 |
|----|------|
| 输入 | S1 的 `frontend_modules` 与交互规则；S2A 的接口契约 |
| 执行 | 场景固定 `from_requirement`；逐页补全，不得用需求文档中的现成描述代替本阶段的产出 |
| 必做项 | 页面清单与路由、布局栅格与断点、组件树与 props、交互事件与状态流转、方法规格（入参/出参/调用接口/错误处理）、页面状态（loading/empty/error/success）、响应式行为、视觉规范（间距/字号/圆角/颜色 token） |
| 产出 | `docs/lijianxin/page-layout-designer/{页面名}_{timestamp}/page-layout.json` 与 `.md` |
| 完成标准 | final 校验通过；每个 `frontend_modules` 模块至少映射一个页面；`open_questions` 已按规则处置 |

**G2 关卡**：S2A 的接口契约与 S2B 的 `methods` 中调用的接口一致；晚到的接口变更必须回写，不得只改一侧。

**G2B 关卡（fact_gate）**：`page-layout.json` 是 S3B 的硬前置，必须同时满足以下条件：

1. 文件存在、可解析、非空；
2. 含 `pages`、`components`、`interactions`、`methods`、`states`、`responsive`、`visual` 七类字段且均非空；
3. 每个 `frontend_modules` 模块都能匹配到页面，覆盖率 100%；
4. 每个页面的 `methods` 都标注了所调用的 `api_contract` 接口，无未定义接口。

任一条件不满足返回 `failed`，阻断 S3B 并回到 S2B 补齐。不得以「需求文档已包含布局信息」为由放行。

### S3A / S3B：代码生成（code-generator）

| 项 | 内容 |
|----|------|
| 输入 | S2A 的设计产物；S2B 的 `page-layout.json`（S3B 硬前置）；S1 的 `test_cases` |
| 前置校验 | 开始 S3B 前必须确认 G2B 已通过并读取 `page-layout.json`；文件缺失或校验未通过时禁止生成前端代码，回 S2B |
| 执行 | 按场景1（标准化输入）执行；服务端按数据模块纵切，不按 controller/service/dao 横切；前端严格按 page-layout 的页面、组件树、交互与方法规格实现，需求文档只提供业务规则，不作为 UI 依据 |
| 产出 | 服务端与前端代码文件；终稿说明含文件清单、实现摘要、偏差、验证结果 |
| 完成标准 | `code-validation` 完成语法、类型、规范检查，并**实际执行测试**，按 `ac_id` 输出 AC—用例判定表 |

**G3 关卡**：编译与类型检查通过（退出码为 0）；测试结果为 `not_run` 时不得进入 S4 之后，需先补齐测试脚本。

### S4：测试生成与执行（test-generator）

| 项 | 内容 |
|----|------|
| 输入 | 改动代码、S1 的 `test_cases`、技术栈 |
| 执行 | 生成缺失用例（含服务端 api / db 类），默认 `run_tests: true`、`test_scope: changed` |
| 产出 | 测试代码 + 结构化执行结果 `{ status, command, duration_ms, passed, failed[], raw_log_path }` |
| 完成标准 | P1 用例全通过；任一失败时返回失败清单与日志路径 |

**G4 关卡（fact_gate）**：退出码为 0 且 `failed.length == 0`。未全绿进入 S5，不得直接进入 S6。

### S5：失败修复与回归（bug-solver）

| 项 | 内容 |
|----|------|
| 触发 | S4 存在失败用例，或 S3 的 AC 判定存在未通过项 |
| 执行 | 按 `bug-triage → code-analysis → root-cause-analysis → fix-generation → fix-verification` 执行；`fix-verification` 必须实跑测试 |
| 循环 | 未全绿回到 `fix-generation`，最多 5 轮；每轮重跑受影响测试 |
| 禁止 | 改断言、`skip` / `only`、禁用规则、加 `@ts-ignore` 让结果变绿 |
| 完成标准 | 全绿，或标记 `unresolved` 并输出阻塞原因与手工修复建议 |

### S6：代码 Review（code-review）

| 项 | 内容 |
|----|------|
| 输入 | 改动 diff、S1 需求与 AC、S2B 页面设计、技术栈与 `CODE_STYLE.md` |
| 执行 | R1 需求符合性、R2 框架规范、R3 语法/类型/编译、R4 自主修复复验 |
| 产出 | `code-review_{范围}_{时间戳}.md` 与 `.json` |
| 完成标准 | `verdict.decision` 为 `pass` 或 `pass_with_notes` |

**G5 关卡（semantic_gate）**：不存在 `open` 或 `unresolved` 的 blocker / major。`block` 时回到 S3 或 S5，不得进入 S7。

### S7：PR 与合入门禁（git-assistant · pr-creation）

| 项 | 内容 |
|----|------|
| 输入 | 分支、base、关联的 AC-ID 与 task ID、测试执行结果路径、Review 报告 |
| 执行 | 前置校验（非主干、工作区干净、已推送）→ 生成 PR 描述 → 创建 PR → 读取 Required Check → 合入判定 |
| 产出 | PR 链接、check 状态、`merge_decision`、直推违规报告 |
| 完成标准 | `merge_decision.allow` 为 `true`，且 `requires_confirmation` 为 `true` |

**G6 关卡（fact_gate）**：Required Check 全部 `success`。未全绿时禁止合并，不得使用 `--admin`、`--force` 或临时关闭 branch protection。

### S8：打包与上线（deploy-helper）

| 项 | 内容 |
|----|------|
| 输入 | 已合入的 commit、部署目标、环境配置 |
| 执行 | 生成或复用 Dockerfile / CI 流水线 / 环境配置；执行部署验证 |
| 产出 | 制品、部署记录、健康检查结果 |
| 完成标准 | 部署验证通过；制品与 commit 可追溯 |

### S9：线上反馈回流（可选）

| 项 | 内容 |
|----|------|
| 触发 | 用户提供线上反馈或缺陷 |
| 执行 | 回到 `bug-solver` 的修复闭环，修复后重新走 S4 → S5 → S6 → S7 → S8 |
| 完成标准 | 反馈有记录，修复经过同样的测试与门禁 |

## 5. 阶段间交接契约

各阶段产出写入任务文件「共享上下文」，使用 `<!-- atomic-skill: {阶段 Skill} -->` 标记，后续阶段只读取不重复询问：

| 字段 | 来源阶段 | 使用阶段 | 说明 |
|------|----------|----------|------|
| `input_kind` | 入口 | S1 | 见第 3 节 |
| `requirement_path` | S1 | 全部 | `requirements_*.json` 路径 |
| `ac_list` | S1 | S3、S4、S6、S7 | AC-ID、验收标准、assertion |
| `server_modules` | S1 | S2A、S3A | 服务端模块、`data_entities`、`api_endpoints` |
| `frontend_modules` | S1 | S2B、S3B | 前端页面模块 |
| `api_contract` | S2A | S2B、S3A、S3B | 接口契约，跨轨唯一依据 |
| `page_layout_path` | S2B | S3B、S6 | `page-layout.json` 路径；G2B 通过后才可作为 S3B 输入 |
| `test_result` | S3A/S3B/S4 | S5、S6、S7 | `{ status, passed, failed[], raw_log_path }` |
| `review_verdict` | S6 | S7 | `pass` / `pass_with_notes` / `block` |
| `merge_decision` | S7 | S8 | `allow`、`blocking_checks` |

## 6. 任务状态与恢复

- 创建 `docs/lijianxin/tasks/current/task_{任务ID}.md`，阶段表使用 S1、S2A、S2B、S3A、S3B、S4–S9，各阶段内部原子 Skill 的进展写入执行日记。
- 阶段状态：待执行 / 执行中 / 已完成 / 已提供 / 已跳过 / 失败 / 待恢复 / 阻断；`partial` 作为结果标注附在「已完成」后。
- 中断恢复：从第一个未完成阶段继续；已有产物先校验再复用；覆盖已有产物前必须确认。
- 终态后调用 `task-archiver` 归档并更新月度索引。

## 7. 校验（L1）

除各阶段自身完成标准外，流程级检查：

1. S1–S8 的产物路径都存在，且与共享上下文一致。
2. 所有 AC 都能追溯到用例，且用例有实际执行结果。
3. 服务端与前端按 `api_contract` 对齐，不存在只改一侧的接口变更。
4. 测试、Review、PR 三段的门禁结论一致：测试全绿 → 无 blocker → Required Check 全绿，任一不成立不得报告 `passed`。
5. 所有跳过、`partial`、`unresolved`、未执行的校验都已在摘要中如实列出。
6. S2B 已产出并通过 G2B：每个 `frontend_modules` 模块都有对应页面定义，不存在「有前端代码但无页面设计」的阶段组合。

任一项失败不得报告 `passed`。

## 8. 输出摘要

沿用 orchestrator 固定摘要格式，并追加阶段信息：

```text
主 Skill：pipeline:ai-native-delivery
匹配关键词：{matched_keywords}
匹配分数：{match_score}
选择理由：{selection_reason}
声明依赖：[requirement-generator, page-layout-designer, code-generator, test-generator, bug-solver, code-review, git-assistant, deploy-helper]
执行路径：durable
是否持久化：是
校验级别：L1
任务 ID：{task_id}
状态：{status}

阶段状态：
- S1  需求拆分与验收标准：{状态}
- S2A 服务端数据与接口设计：{状态}
- S2B 页面交互设计：{状态}
- S3A/S3B 代码生成：{状态}
- S4  测试生成与执行：{状态}，{passed}/{total}
- S5  失败修复与回归：{状态}，轮次 {N}
- S6  代码 Review：{状态}，{decision}
- S7  PR 与合入：{状态}，{allow/block}
- S8  打包与上线：{状态}
- S9  反馈回流：{已执行/未触发}
遗留项：{unresolved、accepted_pending、未执行校验、其他偏差}
```

## 9. 完成标准

- 命中预编排流程时已读取本文件及各阶段 Skill 的 SKILL.md。
- 所有阶段已执行，或有明确的「已提供 / 已跳过 / stop_after」记录。
- G1–G6 与 G2B 关卡结果已记录，未通过的关卡已阻断后续阶段。
- S2B 已执行并通过 G2B，前端代码由 `page-layout.json` 驱动生成，未用需求文档描述替代页面设计。
- 需求文档、设计产物、代码、测试结果、Review 报告、PR 记录、部署验证七类产物齐全且路径可追溯。
- L1 校验结论、遗留项、任务归档与月度索引完整。

## 10. 已知缺口

| 环节 | 现状 | 影响 |
|------|------|------|
| 数据 / 向量库设计 | 无独立 Skill，由 `code-generator` 的 `code-design` 承担 | 向量库切片、embedding、检索参数需人工在共享上下文中补全 |
| 前后端契约验证 | 无独立 Skill，依赖 S2A 契约与 E2E 用例 | 契约漂移可能要到 S4 才暴露 |
| CI 平台配置 | `deploy-helper` 只生成配置 | Required Check 实际生效需平台侧开启分支保护，`enforce_admins: true` 必须人工确认 |

上述缺口不阻塞流程执行，但需在输出摘要的「遗留项」中如实列出。
