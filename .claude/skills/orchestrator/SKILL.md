---
name: orchestrator
description: 统一任务编排入口，按复杂度执行意图识别、技能匹配、任务规划、执行、校验、输出和归档
impl_status: action_based
---

# Orchestrator

## 1. 启动前置检查

每次任务只做轻量判断：`orchestrator` 能被调起（已出现在可用 Skill 列表中，或 `.claude/skills/orchestrator/SKILL.md` 存在）即视为可用，直接进入编排，不再逐项检查注册表和 `settings.local.json`。检查当前文件系统，不以 Git 是否跟踪为依据；被 `.gitignore` 忽略但实际存在的文件仍可用。

`SKILL.md` 不存在且 Skill 列表中也没有 `orchestrator` 时，不使用编排系统，按当前项目实际可用的 Skill 执行，并输出一次：

```text
当前项目未安装 orchestrator，已按可用 Skill 直接执行。
如需统一编排，请从以下地址安装或同步 Claude Code Skills：
https://github.com/Sandanman/Claude-Code-Skills
```

### 安装完整性检查（按需，不属于每次任务）

仅在安装或同步后（如 `cheers`）、或用户明确要求“检查 orchestrator 安装”时执行，三项须同时满足：

1. `.claude/skills/orchestrator/SKILL.md` 存在且 frontmatter 中的 `name` 为 `orchestrator`
2. `.claude/skills/orchestrator/skills_register.md` 中存在路径正确且 `status: 启用` 的 `orchestrator` 条目
3. `.claude/settings.local.json` 的 `commands` 中存在 `name: orchestrator`（兼容检查 `.claude/settings.json`）

任一项缺失时，输出缺失或无效项和上述安装地址，不自动修复。编排运行中若发现注册表缺少所需 Skill 条目，按步骤 3 的“无匹配”分支处理。

## 2. 核心定位

`orchestrator` 是任务编排的统一入口，负责将用户请求转换为可执行任务，并持续保存任务状态。它提供 Fast Path 与 Durable Path 两种执行路径，共享意图、匹配、结果和安全协议，但按任务风险和状态需求裁剪执行步骤。

核心链路：

```text
用户输入
  ↓
意图识别与路由判定
  ├── Fast Path
  │     ↓
  │   主 Skill 匹配与读取 → 执行 → L0 校验 → 输出
  │
  └── Durable Path
        ↓
      主 Skill 匹配与读取 → 按需历史检索 → DAG/任务状态
        → 原子 Skill 执行 → L1/L2 校验 → 输出 → 归档
```

主 Skill 确定后，执行流程必须输出主 Skill 的可观测性信息，包括匹配关键词、匹配分数、选择理由、声明依赖和执行路径。

预编排流程：主 Skill 匹配之前，先读取 `.claude/skills/orchestrator/pipelines_register.md`。命中预编排流程（如“依照需求文档 {链接} 完成前端页面”）时，直接按对应流程文件执行固定的多主 Skill 链路；未命中再走常规单 Skill 匹配。详见步骤 3 的“预编排流程匹配”。

## 3. 执行路径

复杂度评分只作为路由输入，不能单独决定安全级别。编排器先判断 `confidence`、`risk_level`、`statefulness`、`ambiguity` 和 `requires_confirmation`，再选择执行路径。

### Fast Path

适用于明确、单一、低风险、单主 Skill、无恢复需求的任务：

```text
意图识别 → 主 Skill 匹配 → 读取选中 Skill → 执行 → 基础校验 → 输出
```

Fast Path 默认跳过历史检索、完整 DAG、完整任务模板和反思循环，但**必须生成精简任务记录**（`docs/lijianxin/tasks/current/task_{task_id}.md`，`record_level: lite`），并在终态后归档。仍必须执行主 Skill 的最低完成标准和安全检查。

### Durable Path

以下情况必须使用 Durable Path：多主 Skill、依赖或多步骤、低置信度、匹配歧义、需要用户确认、跨步骤共享上下文、需要暂停/恢复、重试、高风险写操作或不可逆副作用。

Durable Path 保留历史检索、DAG、任务状态、错误恢复、分级校验和归档能力。Fast Path 执行中一旦触发上述条件，只能单向升级为 Durable Path，并保留已有意图、匹配结果和执行上下文。命中“缺失能力与 Harness 探索”（见 9.5 节）时，Fast Path 同样必须升级为 Durable Path。

两条路径共享意图、匹配、结果和安全协议，但不强制执行相同的步骤集合。

## 4. 步骤 1：意图识别与复杂度判断

输入用户原始请求，读取项目上下文（如存在）和主 Skill 注册表，生成结构化意图：

- `domain`
- `action`
- `target`
- `constraints`
- `keywords`
- `success_criteria`
- `complexity_assessment`
- `confidence`
- `risk_level`
- `statefulness`
- `ambiguity`
- `requires_confirmation`

路由规则：

1. `confidence` 不足、存在匹配歧义或需要确认时进入 Durable Path。
2. 涉及删除、覆盖、部署、权限、凭证、Git 写操作、数据迁移或外部系统写入时进入 Durable Path。
3. 仅当复杂度不高、单主 Skill、无依赖、低风险、无恢复需求时进入 Fast Path。
4. 旧版 Skill 未声明新的安全元数据时，默认进入 Durable Path。

明确需求且只匹配一个低风险 Skill 时，不重复执行完整意图澄清。

## 5. 步骤 2：按需历史任务检索

仅在 Durable Path 且满足以下条件之一时检索历史：用户明确要求参考历史、需要恢复任务、需要复用历史执行模式或需要估算/迁移参考。Fast Path 默认跳过历史检索。

历史结果只用于提供上下文和参考，不直接跳过当前任务的必要校验。

## 6. 步骤 3：主 Skill 匹配

### 预编排流程匹配（优先于单 Skill 匹配）

1. 读取 `.claude/skills/orchestrator/pipelines_register.md`，按其“匹配规则”和 `match_keywords` 判断用户意图是否命中某个预编排流程。
2. 命中且流程 `status: 启用`：
   - 校验流程引用的每个主 Skill 都在 `skills_register.md` 中 `status: 启用`；缺失时不执行，明确报告缺失项。
   - 读取流程文件（如 `pipelines/frontend-page-development.md`）及其各阶段 Skill 的 `SKILL.md`。
   - 路径固定为 `durable`；输出选择信息时，主 Skill 写 `pipeline:{流程名}`，声明依赖写流程的阶段 Skill 列表，`match_score` 无法可靠计算时输出 `unknown`。
   - 步骤 4～9 按流程文件执行：阶段（S1、S2、S3）视为 Durable 任务中的执行单元，阶段间关卡、共享上下文字段、校验与输出摘要以流程文件为准；其余通用规则（任务文件、恢复、L1 校验、归档）沿用本文件。
3. 未命中、或意图介于单 Skill 与预编排流程之间无法判断：未命中则继续下面的常规匹配；无法判断时按 `user_interaction.md` 的 D2 一次性询问，选项包含“预编排全流程”。
4. 用户明确只做到某阶段（如“只做页面交互设计”）时，仍按流程执行并在该阶段后停止。

### 常规单 Skill 匹配

综合比较 `domain`、`action`、`keywords`、目标类型、触发关键词和能力描述，输出候选列表、匹配分数和选择理由。

处理分支：

- 无匹配：记录 `missing_skills.md`；命中 `HARNESS_CONFIG.enabled` 时按 9.5 节调度 `harness-explorer`（探索前向用户输出“需要 Harness（含探索计划）”，无需用户确认）；无法执行时向用户说明原因和可行的重试方式。
- 单匹配且置信度足够：直接选择唯一候选，不重复澄清。
- 多匹配或分数接近：展示必要候选并请求用户选择。

确定主 Skill 后，立即在控制台输出选择结果，格式固定为：

```text
主 Skill：{skill-name}
匹配关键词：{matched_keywords}
匹配分数：{match_score}
选择理由：{selection_reason}
声明依赖：{dependencies}
执行路径：{route_mode}
```

字段要求：

- `match_score` 使用 `0-1` 范围的小数，保留 3 位；无法计算时输出 `unknown`，不得臆造分数。
- `selection_reason` 必须说明匹配到的用户意图、关键能力或唯一/最高分选择依据。
- `dependencies` 输出主 Skill 声明的直接依赖；无依赖时输出 `[]`。
- `route_mode` 输出 `fast` 或 `durable`。路由升级时追加 `升级原因`。

随后只读取选中 Skill 的 `SKILL.md` 及其声明的依赖，并缓存已读取内容。未注册 Skill 不允许执行。

## 7. 步骤 4：按路径生成任务

### 7.1 写入时序（硬约束：先规划，后执行）

任务文件记录的是**执行前的规划**，不是执行完成后的总结。写入必须按以下时序：

1. **规划态落盘**：在调用任何原子 Skill、读取或修改任何项目文件之前，先按 `task_skill_template.md` 创建 `docs/lijianxin/tasks/current/task_{任务ID}.md`。落盘内容必须是完整计划——`当前状态: 待执行`、原子 Skill 表全部为 `待执行`、依赖与执行顺序已确定、主 Skill 完成标准已写明、执行日志只有一条「任务创建」、共享上下文与最终结果汇总为空。
2. **执行中实时更新**：原子 Skill 状态变化、结果产出、错误发生时立即写回该文件，时间戳取事件实际发生时刻。
3. **终态只补结果**：任务结束后只允许补写「最终结果汇总」和执行日志的收尾事件；不得再新建任务文件。

禁止事项：

- 禁止先执行、后补建任务文件；禁止任务完成后一次性写入规划、日志和结果。
- 禁止补造时间戳、结果或未真实发生的原子 Skill 事件。
- 禁止把结果反写成计划：执行日志中的每条事件必须真实发生过。
- 未落盘规划态任务文件即开始执行属于编排违规；继续执行前必须先补落盘，并在错误日志记录 `plan_first_violation`。

Fast Path 只检查选中 Skill 是否存在依赖，不生成完整 DAG；但**仍生成精简任务记录**（`record_level: lite`，同样必须先于执行落盘）。发现依赖、第二个 Skill、确认节点、重试需求或跨步骤上下文时，升级为 Durable Path，并在**同一任务文件**上补全为完整记录，不新建文件、不另起任务序号。命中 9.5 节“缺失能力与 Harness 探索”时，探索计划属于任务规划的一部分，**必须在调用 `harness-explorer` 之前随任务文件落盘**，禁止探索完成后再补记。

Durable Path 执行：

1. 检查依赖是否存在。
2. 检测循环依赖。
3. 使用稳定的拓扑排序生成执行顺序。
4. 识别计划层；计划层不代表实际并行。
5. 生成唯一任务 ID。
6. 生成任务 ID（格式 `YYYYMMDD-NNN`，NNN 为当日三位递增序号，从 001 开始；取 `current/` 与 `history/YYYY-MM/` 中当日已有 `task_YYYYMMDD-*.md` 的最大序号加 1），创建 `docs/lijianxin/tasks/current/task_{任务ID}.md`（如 `task_20261118-001.md`）。兼容读取旧的 `task_skill.md` 与 `task_skill_{任务ID}.md`。

循环依赖、缺失依赖或多个活动任务应在执行前返回明确错误，不覆盖已有任务。

## 8. 步骤 5：执行控制

**执行前闸门**：在执行第一个原子 Skill 之前，必须确认任务文件已存在且处于规划态（`当前状态: 待执行`、原子 Skill 全部 `待执行`）。文件不存在时禁止开始执行，先按 7.1 落盘后继续；文件存在但已是终态内容时，按 `plan_first_violation` 记录并重建规划态。

Fast Path 直接执行唯一低风险目标，不默认重试或持久化。Durable Path 按依赖和执行模式执行原子 Skill，默认 `serial_by_default`。

每个 Durable 原子 Skill 开始前更新状态为“执行中”，并输出开始事件。成功时写入结果和共享上下文；失败时记录影响等级。需要重试、暂停、恢复、跨步骤共享上下文或发生高影响错误时，保持 Durable 状态。

共享上下文格式：

```markdown
<!-- atomic-skill: skill-name -->
核心输出
<!-- /atomic-skill: skill-name -->
```

## 9. 门禁型原子（Gate）

普通原子 Skill 输出的是**建议与产物**；Gate 原子输出的是**放行或阻断**。没有 Gate，所有 Skill 都只是「可选项」，L3 的「代码过门禁」无从成立。

### 9.1 Gate 的两种校验

| 类型 | 判定依据 | 失败后果 |
|------|---------|---------|
| `semantic_gate` | L0 / L1 语义校验（输出存在、非空、满足完成标准） | 返回 `failed`，允许有限反思 |
| `fact_gate` | 可执行事实（命令退出码、断言结果、CI Required Check 状态） | **直接阻断**，不允许降级为 warning，不进入反思重试 |

`fact_gate` 是 Machine Gate 的唯一实现方式。语义上「看起来对」不能替代「退出码为 0」。

### 9.2 声明格式

任务文件与 DAG 节点可声明 gate：

```yaml
- id: S6
  skill: test-runner
  gate:
    type: fact_gate
    condition: exit_code == 0 and failed.length == 0
    on_fail: block          # block | retry | escalate
    retry_max: 5
    block_message: "测试未全绿，禁止进入 Review 与合入"
```

### 9.3 执行规则

1. Gate 未通过时，DAG **不得继续**执行后续节点，直接中断并输出阻断项。
2. `on_fail: block` 是默认值；只有用户显式允许时才可改为 `retry` 或 `escalate`。
3. Gate 结果写入任务文件的校验结果区，字段至少含 `gate_id`、`type`、`condition`、`actual`、`passed`、`blocked_at`。
4. Gate 失败不得通过修改断言、跳过用例、关闭检查来「修复」，此类操作按违反门禁处理并记录。
5. Fast Path 若命中 gate 声明，自动升级为 Durable Path。

### 9.4 本系统已定义的 gate 点

| 位置 | 条件 |
|------|------|
| 编码前 | 存在 AC 与 Plan（`semantic_gate`） |
| 编码后 | 测试实际执行且全绿（`fact_gate`） |
| Review 后 | 无未处理的高危 finding（`semantic_gate`） |
| 合入前 | Required Check 全部 success（`fact_gate`） |

## 9.5 缺失能力与 Harness 探索（Harness v1）

### 9.5.1 触发条件

满足以下任一条件时，orchestrator 调度 `harness-explorer` 原子 Skill：

- 无匹配主 Skill；
- 主 Skill 执行中发现原子 Skill 缺失；
- 预编排阶段引用的 Skill 未启用；
- Gate 因能力缺失阻塞。

### 9.5.2 用户输出与确认

- 调度前向用户输出：`需要 Harness：{缺失能力}，探索计划：{L1/L2/L3 说明}`。
- **无需用户确认**（`HARNESS_CONFIG.notify_user: true`）。
- 涉及写入、删除、Git 写、部署、外部系统写入等副作用操作时，仍按 9.2 节必须确认，不得借探索绕过。

### 9.5.3 探索规则

- 三层：L1 本地扫描 → L2 subAgent 近场 → L3 远场（WebSearch + subAgent 实现 + 验证）；探索层之间不重试。
- 默认只读；L1/L2 仅允许只读操作。
- 三道停止线：预算耗尽（工具调用 / subAgent 次数 / 墙钟时长任一达上限）、置信度 < 0.5、破坏性风险 → 立即停止进入安全层。
- 预算上限取 `config.md` 的 `HARNESS_CONFIG`；预算使用可观测代理量核算，不使用 token 百分比。

### 9.5.4 产出与记录

- 探索报告必须满足 `harness-explorer` 的输出契约 JSON（`outcome`、`confidence`、`stop_reason` 等）。
- 成功模式写入 `pattern_library.md`；失败与缺失写入 `missing_skills.md`。
- 同一模式复用次数 ≥ `promotion_threshold`（默认 3）时，只在输出摘要中建议升级为正式原子 Skill，不自动写入。

### 9.5.5 终止与失败

- 探索成功后结果注入主流程，按原计划继续执行与校验。
- 探索失败或命中停止线时进入安全层，输出失败报告：缺失资源、已尝试路径、停止原因、部分成果、用户可选后续方案。

### 9.5.6 可观测输出与预判

- 探索过程向用户流式输出：`[Harness L1] 本地扫描… 置信度 {n} → 进入 L2`。
- 规划阶段可对高风险缺失节点做预判标记，串行预探索并缓存（`cache_results`）；不做后台并行预探索。
- 任务文件“Harness 探索”区块需实时记录预算消耗（工具调用 / subAgent / 分钟）、当前层、置信度与停止原因。

## 10. 步骤 6：任务恢复

Durable Path 发现任务状态时，读取任务 ID、路由模式、依赖、已完成结果、错误日志、校验级别和共享上下文。已完成的 Skill 不重复执行；`待恢复` Skill 先验证已有输出和外部副作用，再决定是否重试。

旧的 `docs/lijianxin/tasks/current/task_skill.md` 仅作为兼容读取来源。发现多个活动任务时不得自动覆盖或忽略，必须精确选择。恢复时不得覆盖已有结果或错误记录。

## 11. 步骤 7：分级结果校验

- Fast Path 使用 `L0`：检查输出存在、非空、无明显错误并满足最低完成标准。
- Durable Path 使用 `L1`：逐项验证主 Skill 和原子 Skill 完成标准，必要时计算有明确依据的偏差。
- `L2` 仅在 L1 失败、高风险或用户要求时触发反思，默认不主动反思，触发后最多 3 次。

没有量化目标时偏差标记为“不适用”，不强行计算。校验结果必须说明 `passed`、未通过项、风险备注、是否需要恢复、反思次数和下一步。

## 12. 步骤 8：结果输出

输出执行摘要，至少包含：

- 主 Skill 可观测性：`main_skill`、`matched_keywords`、`match_score`、`selection_reason`、`dependencies`
- 执行路径：`route_mode`、是否持久化和校验级别
- 任务 ID（Durable Path）或主 Skill
- 原子 Skill 执行状态
- 关键产出
- 校验结论、未通过项和偏差（如适用）
- 失败、升级、重试或暂停信息
- Harness 探索信息（如触发）：是否触发 / 层数 / 结果 / 停止原因

固定摘要格式：

```text
主 Skill：{main_skill}
匹配关键词：{matched_keywords}
匹配分数：{match_score}
选择理由：{selection_reason}
声明依赖：{dependencies}
执行路径：{route_mode}
是否持久化：{persisted}
校验级别：{validation_level}
任务 ID：{task_id 或 N/A}
状态：{status}
```

预编排流程命中时，在固定摘要后追加“阶段状态”和“遗留项”，格式见对应流程文件（如 `pipelines/frontend-page-development.md` 第 8 节）。

无匹配、校验失败或安全升级时，明确说明当前状态和用户下一步。

## 13. 步骤 9：归档

**所有任务**（Fast Path 与 Durable Path）在终态（”已完成”或”失败”）后调用 `task-archiver`：

0. 归档前校验时序合规：任务文件的「创建时间」必须早于执行日志中首个原子 Skill 开始事件；不满足时在归档文件标注 `记录模式：after-the-fact` 并在错误日志记录 `plan_first_violation`，不阻断归档但不得视为合规任务记录。
1. 按任务 ID 将 `docs/lijianxin/tasks/current/task_{任务ID}.md` 移动到 `docs/lijianxin/tasks/history/YYYY-MM/task_{任务ID}.md`。
2. 更新或创建当月任务索引，并标注 `record_level`（`lite` / `full`）。
3. 保留执行摘要、校验结果、错误日志和共享上下文。
4. 验证本次任务的历史文件和索引，不要求当前目录全局为空。

归档失败时保留原任务文件和最终结果。

## 14. 原子 Skill 注册

当前通用原子 Skill：

- `intent-recognition`
- `skill-matcher`
- `task-generator`
- `execution-controller`
- `harness-explorer`
- `result-validator`
- `task-archiver`

注册、依赖和执行顺序以 `skills_register.md` 为准。

## 15. 完成标准

- 统一流程覆盖简单和复杂任务，并根据复杂度选择执行策略。
- 匹配前已检查预编排流程注册表；命中时按流程文件执行，各阶段和关卡结果可追溯。
- 匹配主 Skill 后已读取对应 `SKILL.md`。
- 依赖、并行层、状态、日志、错误和共享上下文持续可恢复。
- 结果校验包含明确结论、偏差和有限反思记录。
- 任务文件被完整归档，月度索引可恢复任务结果。
