# Harness v1 验收 Checklist

> 适用版本：Harness v1 协议（`design/harness-landing-plan.md` Phase 0–5 落地）
> 关联文件：`.claude/skills/orchestrator/SKILL.md` 9.5 节、`atomic-skills/harness-explorer/SKILL.md`、`config.md`、`missing_skills.md`、`pattern_library.md`、任务模板

## 1. 触发条件

- [ ] 无匹配主 Skill 时调度 `harness-explorer`
- [ ] 主 Skill 执行中发现原子 Skill 缺失时调度
- [ ] 预编排阶段引用的 Skill 未启用时调度（或阻断报告）
- [ ] Gate 因能力缺失阻塞时调度

## 2. 用户输出与确认策略

- [ ] 调度前向用户输出“需要 Harness（含探索计划）”
- [ ] 不需要用户确认即可继续探索
- [ ] 涉及写入 / 删除 / Git 写 / 部署 / 外部系统写入时仍按安全边界要求确认
- [ ] 未通过探索绕过 Gate 或确认协议

## 3. 三层探索

- [ ] L1 本地扫描：注册表、`.claude/skills/` 相近能力、可组合替代、pattern 库
- [ ] L2 subAgent 近场：只读 subAgent，返回结果 + 置信度
- [ ] L3 远场：WebSearch + subAgent 实现 + 验证，执行前输出提示、不等待确认
- [ ] 探索层之间不重试，同层失败直接降层/停止

## 4. 三道停止线

- [ ] 预算耗尽（工具调用 / subAgent 次数 / 墙钟时长任一达上限）→ 停止
- [ ] 置信度 < 0.5 → 停止
- [ ] 破坏性风险（删除 / Git 写 / 生产部署等）→ 立即停止，不探索
- [ ] 停止时输出 `stop_reason` 与安全层报告

## 5. 路由与任务时序

- [ ] 触发探索时 Fast Path 升级为 Durable Path（同一任务文件，不新建）
- [ ] 探索计划在调用 `harness-explorer` 之前随任务文件落盘（plan-first）
- [ ] 任务文件包含“Harness 探索”区块并实时更新预算、当前层、置信度、停止原因

## 6. 输出契约与校验

- [ ] 探索报告满足输出契约 JSON（`missing_skill`、`type`、`layers_tried`、`outcome`、`confidence`、`stop_reason`、`budget_used`、`partial_result`、`suggestion`）
- [ ] `result-validator` L1 校验检查探索报告契约与可追溯性
- [ ] 未带契约或缺少必填字段视为不通过

## 7. 沉淀记录

- [ ] 成功模式写入 `pattern_library.md`
- [ ] 失败/缺失写入 `missing_skills.md`（结构化字段完整）
- [ ] 复用次数 ≥ 3 时仅输出“建议升级为正式原子 Skill”，未自动写入
- [ ] 归档反哺仅输出“建议加入 `pipelines_register.md`”，未自动写入

## 8. 安全与禁止项

- [ ] 探索默认只读（L1/L2）
- [ ] 未自动写 `.claude/skills/`、注册表或 `pipelines_register.md`
- [ ] 未使用 token 百分比作为预算上限
- [ ] 未虚构探索消耗、置信度或未发生事件
