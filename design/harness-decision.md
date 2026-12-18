# Harness v1 设计决议记录

> 决议日期：2026-12-17
> 关联文档：`design/harness-landing-plan.md`、`design/orchestrator-system-design.md` 第 10、14.3 节

## 1. 范围决议

| 项 | 决议 |
|---|---|
| Harness 形态 | Orchestrator 下属原子 Skill `harness-explorer`，不是独立运行时，不与 orchestrator 平级 |
| 触发条件 | 无匹配主 Skill / 主 Skill 发现原子 Skill 缺失 / 预编排阶段引用的 Skill 未启用 / Gate 因能力缺失阻塞 |
| 确认策略 | **不需要用户确认**；调度前向用户输出“需要 Harness（含探索计划）”即可 |
| 探索权限 | 默认只读（L1/L2）；写入、删除、Git 写、部署、外部系统写入仍按安全边界必须确认 |
| 探索层级 | 三层：L1 本地扫描 → L2 subAgent 近场 → L3 远场（WebSearch + subAgent） |
| 停止线 | 预算耗尽、置信度 < 0.5、破坏性风险（删除 / Git 写 / 生产部署等）→ 立即停止进入安全层 |
| 预算口径 | 可观测代理量：工具调用次数、subAgent 次数、墙钟时长 |
| 路由 | 触发探索时 Fast Path 必须升级为 Durable Path |
| 时序 | 探索计划属于任务规划，必须在调用 `harness-explorer` 之前随任务文件落盘 |
| 沉淀 | 成功模式记入 `pattern_library.md`；缺失与失败记入 `missing_skills.md` |
| 升级为正式 Skill | 复用次数 ≥ 3 时只输出建议，须用户确认后由 `skill-creator-orchestrator` 流程创建 |

## 2. 待确认项（保留观察）

1. 预探索是否允许异步 —— v1 不做（Claude subAgent 同步执行，后台并行预探索属未来规划）。
2. 预算默认值 —— v1 默认：工具调用 ≤ 20 次、subAgent ≤ 1 次、单次探索墙钟 ≤ 5 分钟（见 `config.md` 的 `HARNESS_CONFIG`，可按实际调优）。
3. 第三层 WebSearch —— v1：执行前向用户输出需要 Harness 提示，不等待确认。

## 3. 明确不做

- 不新建独立运行时/调度器；
- 不做后台并行预探索；
- 不自动写 `.claude/skills/` 或自动改 `pipelines_register.md`；
- 不使用 token 百分比作为预算上限。
