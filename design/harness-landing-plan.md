# Harness 思想落地计划（结合 orchestrator 当前实现）

> 依据文档：`design/talk.md`、`design/design-spec.md`、`design/design.md`、`design/skill-design.md`、`design/orchestrator-system-design.md`；以及 `.claude/skills/orchestrator/` 下现有文件。

结论先行：harness 思想在本项目里**不能做成运行时**，只能做成「协议 + 任务文件字段 + 一个原子 Skill + 一个支撑文档」。因为整个 orchestrator 是 Markdown 协议驱动、由 Claude 按规范执行，没有独立调度器。设计文档里探索、预算、pattern 目前被 `orchestrator-system-design.md` 第 10、14 节标为“未来规划/待确认”，所以落地第一步是把它们改成“当前协议”，并收敛成可验证的最小版本。

---

## 一、design 里 harness 的核心思想

| # | 思想 | 出处 | 当前 orchestrator 状态 |
|---|------|------|------------------------|
| 1 | 缺失 skill 时由**辅助 harness 自主探索**，必须可控，给用户输出需要 Harness 即可，不再需要用户确认 | talk.md 三/四 | SKILL.md 只有“记录 missing_skills.md，尝试自主执行”，无协议 |
| 2 | **三层探索**：本地扫描 → subAgent 近场 → WebSearch 远场 | design-spec.md 3.6 | 未实现，文档标为未来 |
| 3 | **三道停止线**：探索预算耗尽、置信度 < 0.5、破坏性风险立即停 | design-spec.md 3.7 | 未实现 |
| 4 | **预判 + 后台预探索**，减少工作流等待 | design-spec.md 3.8 | 未实现（且 Claude subagent 同步执行，做不了真后台） |
| 5 | **探索沉淀**：成功模式进 pattern 库，失败进 missing_skills.md，复用 ≥3 次升级为正式原子 skill | design-spec.md 3.8/3.9 | missing_skills.md 仍是手工表格，无 pattern 库 |
| 6 | **预算/重试/超时** 与 **归档反哺预编排** | talk.md 重点注意 | Gate 有 retry_max，其余没有 |

当前实现里已有、可直接挂 harness 的钩子：Fast/Durable 路由、`missing_skills.md`、Gate 的 `fact_gate/semantic_gate`、任务文件 plan-first 时序、`task-archiver`、`pipelines_register.md` 预编排。**这些就是落地的接点，不需要新建体系。**

---

## 二、落地原则（先定 4 条）

1. **探索默认只读**：第一、二层只允许 `Read / Grep / Glob / Bash(只读) / Agent(只读)`；任何写入、删除、Git 写、部署、外部写必须先给用户确认，且不能借探索绕过 Gate/确认协议（沿用 SKILL.md 第 9 节和安全边界）。
2. **探索是独立 subAgent 的上下文**：主流程只接收结构化探索报告，不让探索过程污染主上下文——这是“省 token”的真正抓手，比“换小模型编排”更现实。
3. **预算用可观测代理量**：Claude 拿不到精确 token 数，预算不能写百分比，要改写成**可计数指标**：探索工具调用次数 / subAgent 启动次数 / 墙钟时间，默认上限写进配置。
4. **不自动进化**：pattern 升级为正式 skill、归档反哺预编排，都只能“提出建议 + 用户确认”，不能自动写 `.claude/skills/`。

---

## 三、分阶段计划

### Phase 0：设计决议与口径统一（0.5 天，纯文档）

**目标**：把 harness 从“未来规划”改成“v1 当前协议”，先对齐范围。

- 更新 `design/orchestrator-system-design.md` 第 10、14.3 节：把“自主探索”从“未来规划”移出，写入 v1 范围（仅只读探索 + 向用户输出需要 Harness + 三层 + 三道停止线），明确**不做**：后台并行预探索、自动 Pattern→Skill。
- 新增设计决议记录（可写在 `design/talk.md` 末尾或新建 `design/harness-decision.md`），列出待确认项：
  - 预探索是否允许异步（建议 v1 不做，Claude subagent 同步执行）；
  - 探索预算默认值（建议：探索工具调用 ≤ 20 次、subAgent ≤ 1 次、单次探索墙钟 ≤ 5 分钟）；
  - 第三层 WebSearch 是否只需向用户输出提示（建议仅输出提示、不等待确认）。

**验收**：设计文档中 harness 相关条目标注了“当前协议 / v1 范围”而非“未来规划”。

---

### Phase 1：Harness 核心协议落地（1–2 天）

**目标**：把“缺失 → 探索”写成可执行协议，而不是一句“自主执行”。

改动文件：

1. **新增原子 Skill**：`.claude/skills/orchestrator/atomic-skills/harness-explorer/SKILL.md`
   - 定位：编排器下属的“缺失能力兜底”原子 Skill，只在触发条件下由 orchestrator 调度，不允许业务主 Skill 直接调用。
   - 输入：缺失能力描述（主/原子 skill 名、所在 DAG 节点、意图、成功标准）、预算上限、风险级别。
   - 流程：严格按三层，每层产出结构化结果后判定是否进入下一层：
     - L1 本地扫描：查 `skills_register.md` / `.claude/skills/` 相近 skill、可组合替代、pattern 库；
     - L2 subAgent 近场：启动 read-only subAgent 用基础工具尝试实现，返回“结果 + 置信度”；
     - L3 远场：WebSearch 找方案 + subAgent 实现 + 验证（执行前向用户输出需要 Harness，不等待确认）。
   - 停止线：三道写死在流程里，命中即输出失败报告进安全层：
     - 预算耗尽（工具调用 / 子 Agent 次数 / 时长任一达上限）；
     - 置信度 < 0.5；
     - 破坏性风险（删除、Git 写、生产部署等）→ 立即停止，不探索。
   - 输出契约 JSON：
     ```json
     {
       "missing_skill": "...", "type": "main|atomic",
       "layers_tried": [{"layer": 1, "result": "...", "confidence": 0.0}],
       "outcome": "success|failed|blocked",
       "confidence": 0.0,
       "stop_reason": "none|budget_exhausted|low_confidence|destructive_risk|layers_exhausted",
       "partial_result": "...",
       "suggestion": "..."
     }
     ```
   - 完成标准：探索报告结构完整、消耗记录可核对、未发生任何未确认写入。
2. **注册**：在 `.claude/skills/orchestrator/atomic_skills_register.md` 增加 `harness-explorer` 条目，所属 `orchestrator`，依赖 `intent-recognition` / `skill-matcher` 输出。
3. **配置**：在 `.claude/skills/orchestrator/config.md` 新增：
   ```python
   HARNESS_CONFIG = {
       "enabled": True,
       "exploration_levels": [1, 2, 3],
       "max_tool_calls": 20,
       "max_subagents": 1,
       "max_duration_minutes": 5,
       "confidence_min": 0.5,
       "destructive_risk_stop": True,
       "notify_user": True,
       "cache_results": True,
       "promotion_threshold": 3,
   }
   ```
4. **missing_skills.md 升级**：从手工 5 列表格扩成结构化记录（缺失类型 / 缺失位置 / 已探索路径 / 置信度 / 停止原因 / 临时替代方案 / 建议补充方式 / 处理状态），并新增 `.claude/skills/orchestrator/pattern_library.md`（或 `patterns/` 目录），记录探索成功模式。

**验收**：用一个只读场景演练（例如“分析某目录 X 但无匹配 skill”），能产出符合输出契约的探索报告，并正确写入 missing_skills.md。

---

### Phase 2：接入 orchestrator 主流程与任务文件（1 天）

**目标**：让 harness 成为 orchestrator 的一个强制分支，有状态、有时序、可归档。

改动文件：

1. `.claude/skills/orchestrator/SKILL.md`：
   - 第 6 节“无匹配”分支：`记录 missing_skills.md，尝试自主执行` → 改为“命中 `HARNESS_CONFIG.enabled` 时调度 `harness-explorer`；探索前向用户输出需要 Harness（含探索计划），无需用户确认”。
   - 新增一节“缺失能力与 Harness 探索”：触发条件（无匹配主 skill / 主 skill 发现原子 skill 缺失 / 预编排阶段引用的 skill 未启用 / Gate 因能力缺失阻塞）、用户输出提示（需要 Harness）、终止条件、输出摘要字段。
   - 第 3 节路由：一旦触发 harness 探索，Fast Path **必须**升级 Durable Path（与现有 Gate 升级规则一致）。
   - 第 8 节执行控制 / plan-first：探索计划属于任务规划的一部分，**必须在调用 `harness-explorer` 之前落盘**，写进任务文件；禁止探索完再补记。
   - 第 12 节输出摘要追加：`harness: {是否触发 / 层数 / 结果 / 停止原因}`。
2. 任务模板 `.claude/skills/tasks/templates/task_skill_template.md`：增加“Harness 探索”区块，字段：触发原因、缺失能力、当前层、预算消耗（工具调用 / 子 Agent / 分钟）、置信度、停止原因、探索结果引用。
3. `pipelines/<流程>.md`：阶段 skill 未启用时，从“直接报缺失”补充为“可选走 harness 探索（输出需要 Harness 提示）；否则阻断并报告”。
4. `result-validator` 原子 Skill：L1 校验时检查探索报告是否满足输出契约、探索产物是否可追溯；未带契约的视为不通过。

**验收**：三个演练场景通过——
- 场景 A：无匹配主 skill → 输出需要 Harness 提示 → L1/L2 探索 → 契约报告 → 任务文件全程可追溯；
- 场景 B：探索触发后 Fast Path 自动升级 Durable；
- 场景 C：探索中命中破坏性风险 → 立即停止并输出安全层报告。

---

### Phase 3：预算、重试与可观测性（1 天，P2）

- 任务文件增加“预算表”：记录主流程与探索部分的工具调用数、子 Agent 数、耗时；探索部分设独立上限，超限即停，输出用户可选项（补充 skill / 收窄需求 / 人工接手）。
- 统一重试规则：原子 skill 执行失败最多重试 3 次（对齐 `design/skill-design.md`）；探索层之间不重试，同层失败直接降层/停止；失败结论缓存，避免重复探索（`cache_results`）。
- 探索过程流式输出给用户（沿用 design-spec.md 9.3）：`[Harness L1] 本地扫描… 置信度 0.3 → 进入 L2`。
- 不新建后台执行器；“预判”只做规划阶段的标记：DAG 生成时标注高风险缺失节点，串行预探索并缓存，同时向用户输出需要 Harness 提示。真正的后台并行预探索明确写进“暂不支持”。

**验收**：预算超限和重复缺失两个场景能停住并给出正确报告，不重复消耗。

---

### Phase 4：沉淀与反哺（1–2 天，P3）

- **Pattern 复用**：L1 本地扫描第一步先查 pattern 库；命中则直接复用上次探索方案，不再启动 subAgent。
- **升级建议**：同一探索模式复用次数 ≥ `promotion_threshold(3)` 时，在输出摘要里**建议**创建正式原子 skill（走 `skill-creator-orchestrator` 流程，需用户确认），不自动写入。
- **归档反哺预编排**：`task-archiver` 归档后统计高频任务链路，输出“可固化为预编排流程”的建议，用户确认后再写入 `.claude/skills/orchestrator/pipelines_register.md`。

**验收**：pattern 命中能跳过 L2；升级/预编排只产生建议，用户未确认时零写入。

---

### Phase 5：验收与文档收口（0.5 天）

- 新建一份验收 Checklist（放 `docs/lijianxin/`），至少覆盖：触发条件完整性、用户提示点（需要 Harness）、三道停止线、预算上限、Fast→Durable 升级、任务文件 plan-first、契约校验、进入 missing_skills / pattern 库、零未确认写入。
- 同步更新 `.claude/skills/orchestrator/README.md`、`VERSION.md`、`skills_register.md` 统计，以及设计文档的“当前协议”状态。
- 如果项目发布习惯要求，最后按版本归档流程出一个 zip（需用户明确指令才做）。

---

## 四、落地顺序一句话总结

**先 Phase 0 把 harness 从“未来规划”改成“v1 协议”并敲定预算口径，再 Phase 1 建 `harness-explorer` 原子 Skill + `HARNESS_CONFIG` + missing_skills/pattern 库，Phase 2 接进 SKILL.md 的无匹配分支和任务文件时序，Phase 3 补预算/重试/可观测，Phase 4 做沉淀反哺，最后 Phase 5 验收。**

## 五、明确不建议做的事

- **不要新建独立运行时/调度器**：项目没有代码执行器，做成 Markdown 协议 + 原子 Skill 才与现有体系一致（orchestrator-system-design.md 1.3 节已定调）。
- **不要做后台并行预探索**：Claude subagent 是同步的，写出来也是“假并行”，反而破坏 plan-first 时序。
- **不要让探索自动写 `.claude/skills/` 或自动改 pipelines_register**：必须停在“建议 + 用户确认”。
- **不要把探索预算写成 token 百分比**：无法观测，改用工具调用数 / 子 Agent 数 / 时长。
