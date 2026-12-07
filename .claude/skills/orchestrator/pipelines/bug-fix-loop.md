# 预编排流程：缺陷修复闭环（bug-fix-loop）

> 缺陷单轨预编排流程：问题接收 → 定位根因 → 修复 → 测试执行 → 回归验证 → Review → PR 门禁。
> 索引见 `.claude/skills/orchestrator/pipelines_register.md`。

## 1. 使用方式

```text
按缺陷修复流程处理 {问题描述}
```

同义说法：bug 修复流程、缺陷修复闭环、修复并验证、修复后提 PR、线上问题修复、故障修复流程。

**与其他流程的边界**：

| 流程 | 范围 |
|------|------|
| `bug-solver` 单 Skill | 只做分类 / 分析 / 定位，不强制测试与合入 |
| `bug-fix-loop`（本流程） | 从问题到 PR 门禁的完整闭环 |
| `ai-native-delivery` 的 S9 | 仅指「线上反馈回流」这一步，具体修复仍走本流程 |

用户只说「看看这个报错」「判断下优先级」时走 `bug-solver` 单 Skill；说「修好并合入」「修复流程」时走本流程。

## 2. 总链路

```text
S1 问题接收与分类            bug-solver（bug-triage + bug-identification）
        ↓ G1（可复现 / 已定性）
S2 代码分析与根因定位        bug-solver（code-analysis + root-cause-analysis）
        ↓ G2（根因有证据链）
S3 修复生成                  bug-solver（fix-generation）
        ↓ G3（diff 已应用）
S4 测试生成与执行            test-generator
        ↓ G4（全绿）
S5 回归验证                  bug-solver（fix-verification） ←─┐
        ↓ G4 未通过回到 S3 ──────────────────────────────────┘
S6 代码 Review（可选）        code-review
        ↓ G5（无 blocker）
S7 PR 与合入门禁             git-assistant（pr-creation）
```

## 3. 输入识别

| `input_kind` | 判定依据 | 处理 |
|--------------|----------|------|
| `issue_text` | 用户描述的报错、现象 | 走 S1 完整流程 |
| `log_or_stack` | 错误日志、堆栈、截图 | S1 直接进入定位 |
| `failed_ci` | CI / 测试失败链接 | S1 跳过复现，直接 S2 |
| `known_root_cause` | 已给出根因 | S2 标「已提供」，校验证据后进入 S3 |

已提供可信前置产物时，对应阶段标「已提供」，但**不得跳过 S4 与 S5**——修复必须有测试证据。

## 4. 阶段定义

### S1：问题接收与分类（bug-solver · bug-triage / bug-identification）

| 项 | 内容 |
|----|------|
| 输出 | 类型、优先级、影响范围、复现步骤、期望行为、实际行为 |
| 完成标准 | 结构化问题报告；无法复现时明确记录尝试过的方式与环境 |

**G1 关卡**：问题已定性且可验证（有复现步骤，或有可定位的日志/堆栈）。无法定性时暂停并请求补充信息，不得猜测根因。

### S2：代码分析与根因定位（bug-solver · code-analysis / root-cause-analysis）

| 项 | 内容 |
|----|------|
| 输入 | S1 的问题报告 |
| 输出 | 相关文件、可疑代码、根因结论、证据链（调用链 / 状态变化 / 数据异常） |
| 完成标准 | 根因指向具体文件:行号与逻辑缺陷，不是「可能是这里」 |

**G2 关卡**：根因有证据链。仅有猜测时回到 S1 补信息，不得进入 S3。

### S3：修复生成（bug-solver · fix-generation）

| 项 | 内容 |
|----|------|
| 输入 | S2 的根因 |
| 执行 | 生成最小修复方案并应用；不顺手重构、不扩大范围 |
| 输出 | 修复 diff、推荐方案与备选方案、影响面说明 |
| 完成标准 | diff 已实际应用；需要变更需求语义时停止并上报 |

**G3 关卡**：修改已落地（`modification_validation` 不为 `not_applied`）。

### S4：测试生成与执行（test-generator）

| 项 | 内容 |
|----|------|
| 输入 | 修复后的代码；与缺陷相关的场景 |
| 执行 | 优先为缺陷补回归用例（覆盖原失败路径），再执行受影响测试；默认 `run_tests: true` |
| 输出 | 新增回归用例 + `{ status, passed, failed[], raw_log_path }` |
| 完成标准 | 原缺陷路径有对应用例；P1 全通过 |

**G4 关卡（fact_gate）**：退出码 0 且无失败用例；失败进入 S5。

### S5：回归验证（bug-solver · fix-verification）

| 项 | 内容 |
|----|------|
| 输入 | 修复 diff、S4 的执行结果 |
| 执行 | 必须**实际执行测试**（不得只看代码）；核对原复现步骤是否不再触发；检查是否引入新问题 |
| 循环 | 未通过回到 S3，最多 5 轮；每轮重跑受影响测试 |
| 禁止 | 改断言、`skip` / `only`、禁用规则、加 `@ts-ignore` 让结果变绿 |
| 输出 | 验证报告 + `modification_validation`（`passed` / `failed` / `not_applied`） |

达到 5 轮仍未闭环时标记 `unresolved`，输出阻塞原因与手工修复建议，**不得声称已修复**。

### S6：代码 Review（code-review，可选）

P0 / P1 缺陷或改动面较大时执行；R3 语法编译与 R1 需求符合性为必检项。

**G5 关卡（semantic_gate）**：无 `open` / `unresolved` 的 blocker。未执行时在摘要中标记「未执行」，不得视为通过。

### S7：PR 与合入门禁（git-assistant · pr-creation）

PR 描述必须包含：缺陷现象、根因、修复方案、回归用例、测试结果、Review 结论。

**G6 关卡（fact_gate）**：Required Check 全部 `success`。

## 5. 阶段间交接契约

| 字段 | 来源 | 使用 | 说明 |
|------|------|------|------|
| `bug_report` | S1 | S2 / S7 | 现象、复现步骤、影响范围 |
| `root_cause` | S2 | S3 / S7 | 根因与证据链 |
| `fix_plan` | S3 | S4 / S7 | diff 与影响面 |
| `test_result` | S4 | S5 / S7 | 执行结果 |
| `modification_validation` | S5 | S6 / S7 | `passed` / `failed` / `not_applied` |
| `review_verdict` | S6 | S7 | `pass` / `pass_with_notes` / `block` |

## 6. 任务状态与恢复

创建 `docs/lijianxin/tasks/current/task_{任务ID}.md`，阶段表 S1–S7；S3–S5 的循环轮次写入执行日记；中断从第一个未完成阶段继续；终态后归档。

## 7. 校验（L1）

1. S1–S7 产物路径存在且与共享上下文一致。
2. 根因指向具体位置，不是推测。
3. 原缺陷路径有对应回归用例，且有用例执行结果。
4. G4 → G5 → G6 结论一致：测试全绿 → 无 blocker → Check 全绿。
5. `unresolved`、未执行的 Review、跳过的阶段已如实列出。

## 8. 输出摘要

```text
主 Skill：pipeline:bug-fix-loop
匹配关键词：{matched_keywords}
匹配分数：{match_score}
选择理由：{selection_reason}
声明依赖：[bug-solver, test-generator, code-review, git-assistant]
执行路径：durable
是否持久化：是
校验级别：L1
任务 ID：{task_id}
状态：{status}

阶段状态：
- S1 问题接收与分类：{状态}
- S2 根因定位：{状态}
- S3 修复生成：{状态}
- S4 测试执行：{状态}，{passed}/{total}
- S5 回归验证：{状态}，轮次 {N}
- S6 代码 Review：{状态}，{decision 或「未执行」}
- S7 PR 与合入：{状态}，{allow/block}
遗留项：{unresolved、未执行 Review、其他偏差}
```

## 9. 完成标准

- 已读取本文件及各阶段 SKILL.md。
- S1–S7 均已执行或有「已提供 / 已跳过 / stop_after」记录，S4 与 S5 不得跳过。
- G1–G6 关卡结果已记录，未通过即阻断。
- 问题报告、根因、修复 diff、测试结果、验证报告、Review、PR 七类产物齐全可追溯。

## 10. 已知缺口

| 环节 | 现状 | 影响 |
|------|------|------|
| 线上监控接入 | 无 Skill 拉取监控/告警 | 反馈来源需人工提供日志或链接 |
| CI 平台 | `deploy-helper` 只生成配置 | Required Check 需平台侧开启 |
