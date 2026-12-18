---
name: harness-explorer
description: 缺失能力时的兜底探索原子 Skill；按三层探索（本地扫描 → subAgent 近场 → WebSearch 远场）产出契约报告，受三道停止线与可观测预算约束
impl_status: action_based
---

# Harness Explorer 原子 Skill

## 1. 核心定位

`harness-explorer` 是 `orchestrator` 下属的“缺失能力兜底”原子 Skill。仅在 orchestrator 命中缺失能力触发条件时被调度，**不允许业务主 Skill 直接调用**。它只负责把缺失能力尽可能补齐并产出结构化探索报告；不负责全局路由、任务规划或归档。

## 2. 触发条件

满足以下任一条件时由 orchestrator 调度：

- 无匹配主 Skill；
- 主 Skill 执行中发现原子 Skill 缺失；
- 预编排阶段引用的 Skill 未启用；
- Gate 因能力缺失阻塞。

触发时 orchestrator 必须先向用户输出“需要 Harness（含探索计划）”，**无需用户确认**；涉及写入、删除、Git 写、部署、外部系统写入等副作用操作仍按安全边界另行确认。

## 3. 输入

- 缺失能力描述（主 / 原子 skill 名称、所在 DAG 节点）
- 用户意图与成功标准
- 预算上限（来自 `config.md` 的 `HARNESS_CONFIG`）
- 风险级别

## 4. 三层探索流程

严格由近及远，每层产出结构化结果后判定是否进入下一层：

| 层级 | 做法 | 允许操作 |
|------|------|---------|
| L1 本地扫描 | 查 `skills_register.md`、`.claude/skills/` 相近能力、可组合替代、`pattern_library.md` | 只读（Read / Grep / Glob） |
| L2 subAgent 近场 | 启动只读 subAgent 用基础工具尝试实现，返回结果 + 置信度 | Agent(只读) |
| L3 远场 | WebSearch 找方案 + subAgent 实现 + 验证；执行前向用户输出“需要 Harness”提示，不等待确认 | WebSearch + Agent(只读) |

- 任一层成功：置信度满足要求即输出结果并注入主流程。
- 某层失败：记录结果，降入下一层；探索层之间不重试。
- 全部失败：进入安全层，输出失败报告。

## 5. 三道停止线

命中任一立即停止并输出安全层报告：

1. **预算耗尽**：工具调用次数、subAgent 次数、墙钟时长任一达 `HARNESS_CONFIG` 上限；
2. **置信度不足**：置信度 < `confidence_min`（默认 0.5）；
3. **破坏性风险**：涉及删除、覆盖、Git 写、生产部署、权限/凭证、数据迁移等 → 立即停止，不探索。

## 6. 输出契约

```json
{
  "missing_skill": "...",
  "type": "main|atomic",
  "dag_node": "...",
  "layers_tried": [{"layer": 1, "result": "...", "confidence": 0.0}],
  "outcome": "success|failed|blocked",
  "confidence": 0.0,
  "stop_reason": "none|budget_exhausted|low_confidence|destructive_risk|layers_exhausted",
  "budget_used": {"tool_calls": 0, "subagents": 0, "duration_minutes": 0},
  "partial_result": "...",
  "suggestion": "..."
}
```

## 7. 记录与沉淀

- 失败与缺失：追加写入 `.claude/skills/orchestrator/missing_skills.md`（结构化字段：缺失类型 / 缺失位置 / 已探索路径 / 置信度 / 停止原因 / 临时替代方案 / 建议补充方式 / 处理状态）。
- 探索成功模式：写入 `.claude/skills/orchestrator/pattern_library.md`，供 L1 优先复用。
- 同一模式复用次数 ≥ `promotion_threshold`（默认 3）时，在报告中给出“建议升级为正式原子 Skill”，**不自动写入** `.claude/skills/` 或注册表；须用户确认后走 `skill-creator-orchestrator` 流程。

## 8. 边界与禁止

- 探索默认只读；不得借探索绕过 Gate、确认协议或安全边界。
- 不得自动写入 `.claude/skills/`、注册表或 `pipelines_register.md`。
- 不得将未达到置信度要求的结果冒充成功。
- 不得虚构探索消耗、置信度或未发生的事件。

## 9. 完成标准

- 探索报告满足输出契约 JSON 全部必填字段；
- 预算消耗记录可核对；
- 未发生任何未确认写入；
- 命中停止线时正确输出安全层报告与 `stop_reason`。
