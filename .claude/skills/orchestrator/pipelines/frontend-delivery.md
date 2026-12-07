# 预编排流程：前端交付链路（frontend-delivery）

> 前端单轨预编排流程：需求拆分 → 页面交互设计 → 前端代码 → 联调验证 → 测试闭环 → Review → PR 门禁。
> 索引见 `.claude/skills/orchestrator/pipelines_register.md`。

## 1. 使用方式

```text
按前端流程开发 {需求}
```

同义说法：前端完整流程、前端需求到合入、前端页面并验证、开发前端功能并提 PR、前端交付。

**与其他流程的边界**：

| 流程 | 范围 |
|------|------|
| `frontend-page-development` | 只到「前端代码生成」，不含测试闭环与合入 |
| `frontend-delivery`（本流程） | 到「PR 门禁」，含测试、修复、Review |
| `ai-native-delivery` | 前后端双轨 + 发布上线 |

用户只说「完成前端页面」时走 `frontend-page-development`；说「前端完整流程 / 要合入」时走本流程。

## 2. 总链路

```text
S1 需求拆分（frontend 层）      requirement-generator
        ↓ G1（AC 可执行 / 接口契约已就绪）
S2 页面交互设计                page-layout-designer
        ↓ G2（布局校验通过）
S3 前端代码生成                code-generator
        ↓ G3（编译 / 类型通过）
S4 接口对接与联调验证          contract-check（无独立 Skill，见第 10 节）
        ↓ G4（契约一致）
S5 测试生成与执行              test-generator
        ↓ G5（全绿）
S6 失败修复与回归              bug-solver     ←─┐
        ↓ G5 未通过时回到 S6 ─────────────────┘
S7 代码 Review                 code-review
        ↓ G6（无 blocker）
S8 PR 与合入门禁               git-assistant（pr-creation）
```

## 3. 输入识别与起点

| `input_kind` | 判定依据 | S1 处理 |
|--------------|----------|---------|
| `prototype_url` | 原型页面 URL | 走 requirement-generator「原型链接模式」 |
| `requirement_doc` | 已有 `requirements_*.json` | 校验含 frontend 模块、`ac_id`、`assertion` |
| `other_doc_or_text` | 文档 / 图片 / 自然语言 | 走通用模式 |

**跨流程输入**：若服务端已由 `backend-delivery` 产出接口契约（`api_contract`），S2 与 S3 直接消费，不重新设计接口；契约缺失时在 S1 标记 `contract_missing`，S4 必然失败并回退。

## 4. 阶段定义

### S1：需求拆分（requirement-generator）

| 项 | 内容 |
|----|------|
| 执行 | 分层拆分，**聚焦 frontend 层**；server 层只提取接口契约依赖，不展开实现 |
| 产出 | `requirements_{需求名称}.json + .md`，`modules` 含 `layer: frontend` 条目 |
| 完成标准 | 每条 AC 有 `ac_id` 与 `assertion` |

**G1 关卡**：AC 可执行；`contract_gap` 中方向为 `frontend_missing_server` 的项必须已说明或已取得契约。

### S2：页面交互设计（page-layout-designer）

| 项 | 内容 |
|----|------|
| 输入 | S1 的 frontend 模块；`api_contract`（存在时） |
| 执行 | 场景固定 `from_requirement`，补全布局、组件、交互、方法、状态、响应式、视觉规范 |
| 产出 | `page-layout.json` 与 `.md` |
| 完成标准 | final 校验通过，`open_questions` 已处置 |

**G2 关卡**：`methods` 中调用的接口全部能在 `api_contract` 中找到；找不到的标记为 `pending_contract`，不得臆造接口。

### S3：前端代码生成（code-generator）

| 项 | 内容 |
|----|------|
| 输入 | `page-layout.json`；`requirements_*.json`；`api_contract` |
| 执行 | 场景1（标准化输入）；只实现 page-layout 已定义的行为 |
| 产出 | 前端代码与样式文件 |
| 完成标准 | `code-validation` 完成语法/类型/规范检查，并实际执行测试 |

**G3 关卡**：编译与类型检查退出码为 0。

### S4：接口对接与联调验证

| 项 | 内容 |
|----|------|
| 输入 | 前端实际请求；`api_contract`；服务端实现（存在时） |
| 执行 | 逐项比对字段名 / 类型 / 必填 / 状态码 / 错误码 / 分页结构；无服务端时用 mock 按契约验证 |
| 产出 | 契约一致性报告 |
| 完成标准 | 无 `contract_mismatch` 项；有则回到 S2 或 S3 修正 |

**G4 关卡（fact_gate）**：契约不一致数为 0，或全部标记为已确认的差异。

### S5：测试生成与执行（test-generator）

| 项 | 内容 |
|----|------|
| 输入 | 改动代码、`test_cases` |
| 执行 | 生成缺失用例（组件 / 集成 / E2E），默认 `run_tests: true`、`test_scope: changed` |
| 产出 | 测试代码 + `{ status, passed, failed[], raw_log_path }` |
| 完成标准 | P1 全通过 |

**G5 关卡（fact_gate）**：退出码 0 且无失败用例；失败进入 S6。

### S6：失败修复与回归（bug-solver）

未全绿回到 `fix-generation`，最多 5 轮；每轮重跑受影响测试；禁止改断言、`skip` / `only`、禁用规则。

### S7：代码 Review（code-review）

R1 需求符合性 / R2 框架规范 / R3 语法编译 / R4 自主修复复验；产出 md + json。

**G6 关卡（semantic_gate）**：无 `open` / `unresolved` 的 blocker 与 major。

### S8：PR 与合入门禁（git-assistant · pr-creation）

前置校验 → PR 描述（含 AC、测试结果、Review 结论）→ 创建 PR → 读取 Required Check → 合入判定。

**G7 关卡（fact_gate）**：Required Check 全部 `success`；否则禁止合并。

## 5. 阶段间交接契约

| 字段 | 来源 | 使用 | 说明 |
|------|------|------|------|
| `requirement_path` | S1 | 全部 | `requirements_*.json` |
| `ac_list` | S1 | S3 / S5 / S7 | AC-ID 与 assertion |
| `api_contract` | 跨流程 / S1 | S2 / S3 / S4 | 接口契约，唯一依据 |
| `page_layout_path` | S2 | S3 / S7 | `page-layout.json` |
| `test_result` | S3 / S5 | S6 / S7 / S8 | 执行结果 |
| `review_verdict` | S7 | S8 | `pass` / `pass_with_notes` / `block` |

## 6. 任务状态与恢复

创建 `docs/lijianxin/tasks/current/task_{任务ID}.md`，阶段表 S1–S8；中断从第一个未完成阶段继续；终态后归档。

## 7. 校验（L1）

1. S1–S8 产物路径存在且与共享上下文一致。
2. 所有 AC 可追溯到用例且有用例执行结果。
3. 前端调用与服务端契约一致，无只改一侧。
4. G5 → G6 → G7 结论一致：测试全绿 → 无 blocker → Check 全绿。
5. 跳过、`partial`、`unresolved` 已如实列出。

## 8. 输出摘要

```text
主 Skill：pipeline:frontend-delivery
匹配关键词：{matched_keywords}
匹配分数：{match_score}
选择理由：{selection_reason}
声明依赖：[requirement-generator, page-layout-designer, code-generator, test-generator, bug-solver, code-review, git-assistant]
执行路径：durable
是否持久化：是
校验级别：L1
任务 ID：{task_id}
状态：{status}

阶段状态：
- S1 需求拆分：{状态}
- S2 页面交互设计：{状态}
- S3 前端代码生成：{状态}
- S4 联调验证：{状态}
- S5 测试执行：{状态}，{passed}/{total}
- S6 修复回归：{状态}，轮次 {N}
- S7 代码 Review：{状态}，{decision}
- S8 PR 与合入：{状态}，{allow/block}
遗留项：{unresolved、accepted_pending、未执行校验}
```

## 9. 完成标准

- 已读取本文件及各阶段 SKILL.md。
- S1–S8 均已执行或有「已提供 / 已跳过 / stop_after」记录。
- G1–G7 关卡结果已记录，未通过即阻断。
- 需求、页面设计、代码、测试结果、Review、PR 六类产物齐全可追溯。

## 10. 已知缺口

| 环节 | 现状 | 影响 |
|------|------|------|
| 前后端契约验证 | 无独立 Skill（S4） | 靠人工比对或 E2E 用例兜底，契约漂移可能晚发现 |
| CI 平台 | `deploy-helper` 只生成配置 | Required Check 需平台侧开启，`enforce_admins: true` 必须人工确认 |
