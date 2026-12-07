# 预编排流程：后端交付链路（backend-delivery）

> 服务端单轨预编排流程：需求拆分 → 数据与接口设计 → 服务端代码 → 接口测试闭环 → Review → PR 门禁 → 契约交付。
> 索引见 `.claude/skills/orchestrator/pipelines_register.md`。

## 1. 使用方式

```text
按后端流程开发 {需求}
```

同义说法：后端完整流程、服务端需求到合入、接口开发并验证、开发后端功能并提 PR、后端交付、服务端交付。

**与其他流程的边界**：

| 流程 | 范围 |
|------|------|
| `backend-delivery`（本流程） | 服务端从需求到合入，终态产出接口契约 |
| `frontend-delivery` | 消费本流程产出的 `api_contract` |
| `ai-native-delivery` | 前后端双轨 + 发布上线 |

## 2. 总链路

```text
S1 需求拆分（server 层）        requirement-generator
        ↓ G1（AC 可执行 / 数据实体明确）
S2 数据与接口设计              code-generator（design 阶段）
        ↓ G2（表结构 / 契约完整）
S3 服务端代码生成              code-generator
        ↓ G3（编译 / 类型通过）
S4 接口测试生成与执行          test-generator
        ↓ G4（全绿）
S5 失败修复与回归              bug-solver     ←─┐
        ↓ G4 未通过时回到 S5 ─────────────────┘
S6 代码 Review                 code-review
        ↓ G5（无 blocker）
S7 PR 与合入门禁               git-assistant（pr-creation）
        ↓ G6（Check 全绿）
S8 接口契约交付                requirement-generator（导出 api_contract）
```

## 3. 输入识别与起点

| `input_kind` | 判定依据 | S1 处理 |
|--------------|----------|---------|
| `requirement_doc` | 已有 `requirements_*.json` | 校验含 server 模块、`data_entities`、`api_endpoints` |
| `api_spec` | 接口文档 | 走通用模式，重点抽取实体与接口 |
| `other_doc_or_text` | 文档 / 自然语言 | 走通用模式 |

**服务端拆分规则**（S1 强制）：按**数据模块纵切**，一个主实体一个模块；不得按 controller / service / dao 横切。

## 4. 阶段定义

### S1：需求拆分（requirement-generator）

| 项 | 内容 |
|----|------|
| 执行 | 分层拆分，**聚焦 server 层**；识别主实体与从属实体，产出 `data_entities` 与 `api_endpoints` |
| 产出 | `requirements_{需求名称}.json + .md` |
| 完成标准 | 每个 server 模块有且只有一个主实体；每条 AC 有 `assertion` |

**G1 关卡**：服务端模块已按数据模块拆分；每条 AC 可执行；无未命名实体（`entity_pending` 为 0）。

### S2：数据与接口设计（code-generator · design 阶段）

| 项 | 内容 |
|----|------|
| 输入 | S1 的 `data_entities`、`api_endpoints`、状态与业务规则 |
| 执行 | `tech-stack-detection`（含服务端栈）→ `code-design`，**不生成代码** |
| 产出 | 表结构（字段/类型/索引/外键/关系）、迁移方案、接口契约（method/path/请求/响应/错误码/鉴权） |
| 完成标准 | 每个主实体都有完整表结构；每个接口都有请求响应与错误码定义 |

> 向量库 / AI 能力：必须在共享上下文中显式记录切片策略、embedding 模型、检索参数（topK、阈值），并给出召回评估方案。

**G2 关卡**：表结构与接口契约完整；跨模块共享实体已提升为 `shared`，无双向依赖。

### S3：服务端代码生成（code-generator）

| 项 | 内容 |
|----|------|
| 输入 | S2 的设计产物；S1 的 `test_cases` |
| 执行 | 按数据模块生成服务层、数据访问、接口层、鉴权中间件、迁移脚本；不横切分层 |
| 产出 | 服务端代码与迁移文件 |
| 完成标准 | `code-validation` 完成语法/类型/规范检查，并实际执行测试 |

**G3 关卡**：编译与类型检查退出码为 0。

### S4：接口测试生成与执行（test-generator）

| 项 | 内容 |
|----|------|
| 输入 | 接口实现、`test_cases`（含 api / db 类）、契约 |
| 执行 | 生成接口级与集成级用例，默认 `run_tests: true`、`test_scope: changed` |
| 产出 | 测试代码 + `{ status, passed, failed[], raw_log_path }` |
| 完成标准 | P1 全通过，错误码与状态码与契约一致 |

**G4 关卡（fact_gate）**：退出码 0 且无失败用例；未全绿进入 S5。

### S5：失败修复与回归（bug-solver）

未全绿回到 `fix-generation`，最多 5 轮；每轮重跑受影响测试；禁止改断言、`skip` / `only`、禁用规则。

### S6：代码 Review（code-review）

R1 需求符合性 / R2 框架规范 / R3 语法编译 / R4 自主修复复验；产出 md + json。

**G5 关卡（semantic_gate）**：无 `open` / `unresolved` 的 blocker 与 major。

### S7：PR 与合入门禁（git-assistant · pr-creation）

前置校验 → PR 描述（含 AC、测试结果、Review 结论）→ 创建 PR → 读取 Required Check → 合入判定。

**G6 关卡（fact_gate）**：Required Check 全部 `success`。

### S8：接口契约交付

| 项 | 内容 |
|----|------|
| 输入 | S2 的 `api_contract`；S7 的合入结果 |
| 执行 | 导出最终契约（method / path / 请求 / 响应 / 错误码 / 分页 / 鉴权），写入共享上下文与文件 |
| 产出 | `docs/lijianxin/requirement-generator/api-contract_{需求名称}.json` |
| 完成标准 | 契约与实际实现一致；供 `frontend-delivery` 的 S2 / S3 / S4 直接消费 |

## 5. 阶段间交接契约

| 字段 | 来源 | 使用 | 说明 |
|------|------|------|------|
| `requirement_path` | S1 | 全部 | `requirements_*.json` |
| `server_modules` | S1 | S2 / S3 | 模块、`data_entities`、`api_endpoints` |
| `schema` | S2 | S3 | 表结构、索引、关系、迁移 |
| `api_contract` | S2 / S8 | S3 / S4 / 跨流程 | 接口契约，唯一依据 |
| `test_result` | S3 / S4 | S5 / S6 / S7 | 执行结果 |
| `review_verdict` | S6 | S7 | `pass` / `pass_with_notes` / `block` |

## 6. 任务状态与恢复

创建 `docs/lijianxin/tasks/current/task_{任务ID}.md`，阶段表 S1–S8；中断从第一个未完成阶段继续；终态后归档。

## 7. 校验（L1）

1. S1–S8 产物路径存在且与共享上下文一致。
2. 每个服务端模块只有唯一主实体，未按技术层横切。
3. 所有接口实现与 `api_contract` 一致，错误码可枚举。
4. G4 → G5 → G6 结论一致：测试全绿 → 无 blocker → Check 全绿。
5. 跳过、`partial`、`unresolved` 已如实列出。

## 8. 输出摘要

```text
主 Skill：pipeline:backend-delivery
匹配关键词：{matched_keywords}
匹配分数：{match_score}
选择理由：{selection_reason}
声明依赖：[requirement-generator, code-generator, test-generator, bug-solver, code-review, git-assistant]
执行路径：durable
是否持久化：是
校验级别：L1
任务 ID：{task_id}
状态：{status}

阶段状态：
- S1 需求拆分：{状态}
- S2 数据与接口设计：{状态}
- S3 服务端代码生成：{状态}
- S4 接口测试执行：{状态}，{passed}/{total}
- S5 修复回归：{状态}，轮次 {N}
- S6 代码 Review：{状态}，{decision}
- S7 PR 与合入：{状态}，{allow/block}
- S8 契约交付：{状态}，{契约路径}
遗留项：{unresolved、entity_pending、未执行校验}
```

## 9. 完成标准

- 已读取本文件及各阶段 SKILL.md。
- S1–S8 均已执行或有「已提供 / 已跳过 / stop_after」记录。
- G1–G6 关卡结果已记录，未通过即阻断。
- 需求、设计、代码、测试结果、Review、PR、契约七类产物齐全可追溯。

## 10. 已知缺口

| 环节 | 现状 | 影响 |
|------|------|------|
| 数据 / 向量库设计 | 无独立 Skill，由 `code-generator` 的 `code-design` 承担 | 向量库参数需人工补全 |
| CI 平台 | `deploy-helper` 只生成配置 | Required Check 需平台侧开启，`enforce_admins: true` 必须人工确认 |
