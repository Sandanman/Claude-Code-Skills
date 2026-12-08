# AI Native L3 验收 Checklist × orchestrator 系统 差距分析

> 比对对象：《AI Native L3 正式验收 Checklist》（A–I 九章 + 一票否决 + 现场验收方式）
> 系统对象：Claude-Code-Skills 编排系统（orchestrator + 22 个主 Skill + 原子 Skill 体系）
> 文档定位：**能力缺口清单 + 补齐建议**，不做验收判定

---

## 0. 结论摘要

### 0.1 一句话结论

现有系统覆盖了 L3 的 **「产出层」**（需求、设计、代码、测试代码、部署脚本都能生成），
但几乎完全没有覆盖 L3 的 **「执行层」与「门禁层」**（不能跑测试、不能读失败日志、不能自我闭环、不能建 PR、不能阻断合并）。

L3 的核心判据是「结果机器验、代码过门禁」，而当前 23 个主 Skill 中，**0 个具备"执行并阻断"的能力**——全部是"生成/建议/分析"型。

### 0.2 缺口的三种类型（必须先分清）

| 类型 | 含义 | 能否靠补 Skill 解决 |
|---|---|---|
| **T1 系统能力缺口** | 本系统应具备但没有的能力（跑测试、AI Review、PR 流程） | ✅ 可以，新增/增强 Skill |
| **T2 工程设施缺口** | CI 平台、分支保护、Required Check 属于代码托管平台能力 | ⚠️ 只能生成配置与脚本，实际生效需平台侧开启 |
| **T3 组织能力缺口** | I 章团队独立性、一票否决 V1/V6 属于流程与培训 | ❌ Skill 只能提供 SOP 与模板，不能替代 |

当前系统在 **T1 上缺口最大**，而这恰好是 L3 最重要的一章（D. AI 自验证闭环，Checklist 原话「这是 L3 最重要的验收项之一」）。

### 0.3 九章覆盖总览

| 章节 | 验收项 | 系统当前覆盖 | 判定 |
|---|---|---|---|
| A | AI First（8 项） | 5 项有对应 Skill，3 项缺失 | 部分覆盖 |
| B | 验证左移（5 项） | 2 项弱覆盖，3 项缺失 | **基本缺失** |
| C | 自动化测试体系（7 项） | 3 项能生成，4 项缺失 | 半覆盖 |
| D | AI 自验证闭环（7 步） | 只覆盖第 1 步 | **严重缺失** |
| E | PR 合并门禁（9 项） | 0 项 | **完全缺失** |
| F | AI Review 与人工 Review（5 项） | 0 项 | **完全缺失** |
| G | CI/CD 与发布验证（5 项） | 2 项能生成配置 | 半覆盖 |
| H | 反馈闭环（5 项） | 1 项（任务记录） | **基本缺失** |
| I | 团队独立能力（12 项） | 0 项（属 T3） | 不适用 |

---

## 1. 逐章差距详解

### A. AI First —— 部分覆盖（5/8）

| # | 验收项 | 现有对应 | 差距 |
|---|---|---|---|
| A1 | AI 参与真实需求澄清 | `requirement-generator`（多模态输入、需求澄清）、`product-designer`（需求澄清与范围确认） | ✅ 覆盖 |
| A2 | AI 参与方案分析 | `code-generator/atomic-skills/code-design`、`code-optimizer`、`page-layout-designer` | ✅ 覆盖 |
| A3 | AI 参与开发 Plan | `project-planner` 只做**项目排期**（迭代/每日工作），不是**任务级开发 Plan** | ⚠️ **概念错位**：缺少「本次任务怎么做」的 Plan 文档 |
| A4 | AI 参与编码或修改 | `code-generator`、`bug-solver`、`code-optimizer` | ✅ 覆盖 |
| A5 | AI 参与测试 | `test-generator` 只**生成**测试代码 | ⚠️ 只覆盖"写测试"，不覆盖"跑测试" |
| A6 | AI 根据测试失败继续修改 | 无 | ❌ **完全缺失** |
| A7 | AI 参与 Review | 注册表 23 个主 Skill 中**无 Review 类** | ❌ **完全缺失** |
| A8 | AI 参与反馈问题分析或修复 | `bug-solver`（7 原子：triage/root-cause/fix-verification） | ⚠️ 有分析修复能力，但**无反馈来源接入**（工单/用户反馈 → 任务的入口） |

**结论**：A 章的「编码段」很强，「验证段与 Review 段」是空的。

---

### B. 验证左移 —— 基本缺失（2/5）

| # | 验收项 | 差距 |
|---|---|---|
| B1 | 开发之前存在明确验收标准 | `requirement-generator` 产出 `test_cases`、`product-designer` 产出验收条件，但**不是强制前置关卡**——orchestrator 的 DAG 里没有「无验收标准则禁止进入 code-generator」的硬约束 |
| B2 | 验收标准可以转化为可执行验证 | ❌ `requirements.json` 的 `test_cases` 是 `{type, description, steps, expected}` 自然语言结构，**无法直接转成断言**。缺 AC → 可执行用例的转换层 |
| B3 | Plan 中包含测试和验证方案 | ❌ 无任务级 Plan 模板，`code-generator` 直接从需求进编码 |
| B4 | 关键边界场景在开发之前识别 | ⚠️ `test-case-design` 确实设计边界条件，但它在**测试生成阶段**执行，发生在开发之后，违反"左移"定义 |
| B5 | 验收标准与最终测试结果能够对应 | ❌ 无 AC-ID ↔ 测试用例 ↔ 执行结果 的映射与追踪机制 |

**核心问题**：系统里"验收标准"和"测试"是两条不相连的线，没有 ID 贯穿。

---

### C. 自动化测试体系 —— 半覆盖（3/7）

| # | 验收项 | 现有能力 | 差距 |
|---|---|---|---|
| C1 | Unit Test | `test-generator` 可生成 | ⚠️ 只生成不执行 |
| C2 | Integration Test | `test-generator` 可生成 | ⚠️ 同上 |
| C3 | 核心 E2E Test | `test-generator` 支持 Playwright/Cypress | ⚠️ 同上 |
| C4 | 测试能够自动执行 | **无** | ❌ `test-verification/SKILL.md:17` 只做语法检查；`test-generator/SKILL.md:105` 明写"不自动执行完整测试套件"。主 Skill 完成标准第 6 条也写"未经用户要求不得执行完整测试套件" |
| C5 | 测试失败能返回明确日志 | 无 | ❌ 无日志采集/结构化/归因能力 |
| C6 | 开发人员本地可执行 | 依赖项目自身配置 | ⚠️ 系统层未提供统一运行入口 |
| C7 | AI 能够调用测试 | 无 | ❌ **这是 C 章最致命的一条**：AI 根本调用不了测试 |

**注意**：`test-generator` 的输入契约里有 `run_tests` 参数，但实现路径是"由用户或上层任务明确指定"，且注意事项直接写"不自动执行"。这是设计上的明确排除，不是遗漏。

---

### D. AI 自验证闭环 —— 严重缺失（1/7）

Checklist 定义了一个 7 步循环：

```
AI 修改代码 → AI 主动运行测试 → 测试失败 → AI 读取失败信息
     → AI 修改代码 → AI 重新测试 → 全部通过后才提交 PR
```

| 步骤 | 系统能力 |
|---|---|
| D1 AI 修改代码 | ✅ `code-generator` / `bug-solver` |
| D2 AI 主动运行测试 | ❌ 无 |
| D3 测试失败 | ⚠️ 无法主动触发 |
| D4 AI 读取失败信息 | ❌ 无日志解析器 |
| D5 AI 修改代码（基于失败） | ❌ 无回路 |
| D6 AI 重新测试 | ❌ 无重跑机制 |
| D7 验证通过后才提交 PR | ❌ 无 PR，也无"通过前置条件"约束 |

**这是全系统最大的单点缺口。**
现有 orchestrator 的重试机制（`每个原子 skill 失败后可重试 3 次`）是**流程重试**，不是**验证驱动的修复循环**——它不会去读真实测试输出。

---

### E. PR 合并门禁 —— 完全缺失（0/9）

| # | 验收项 | 差距 |
|---|---|---|
| E1 | 主干禁止直接 Push | ⚠️ `branch-management/SKILL.md:16` 把 main/master 列为 `PROTECTED_BRANCHES`，但用途只是"保护分支不得自动删除"，**不阻止在主干提交** |
| E2 | 所有正常代码通过 PR 合入 | ❌ `git-assistant` 无 PR 创建原子（无 `pr-creation`） |
| E3 | PR 自动触发 CI | ❌ |
| E4 | Unit Test 为 Required Check | ❌ |
| E5 | Integration Test 为 Required Check | ❌ |
| E6 | 核心 E2E 为 Required Check | ❌ |
| E7 | 必要 Build / Compile 为 Required Check | ❌ |
| E8 | Required Check 失败时禁止 Merge | ❌ |
| E9 | 所有 Required Check 通过才允许 Merge | ❌ |

**注意**：E 章是 Checklist 的一票否决区（"测试失败仍然可以正常 Merge → 直接判定不符合 L3"）。
系统层能做的：生成 PR、生成 branch protection 配置、读取 CI 状态并**拒绝**继续。但 Required Check 的**实际阻断**发生在 GitHub/GitLab 侧（T2）。

---

### F. AI Review 与人工 Review —— 完全缺失（0/5）

| # | 验收项 | 差距 |
|---|---|---|
| F1 | PR 自动或主动执行 AI Review | ❌ 无 review 类 Skill |
| F2 | AI Review 结果可追溯 | ❌ |
| F3 | AI Review 问题有处理记录 | ❌ |
| F4 | 关键代码仍由人最终 Review | ❌ orchestrator 有 `user_interaction.md` 的确认机制，但那是"操作授权"，不是"代码 Review 交付物" |
| F5 | Review 与 CI 都完成才 Merge | ❌ |

**注**：Claude Code 本身有 `/code-review`、`/security-review`，但那不在本项目 Skill 注册表内，不受 orchestrator 调度，也不会产出归档产物。

---

### G. CI/CD 与发布验证 —— 半覆盖（2/5）

| # | 验收项 | 现有 | 差距 |
|---|---|---|---|
| G1 | Merge 后自动构建 | `deploy-helper/atomic-skills/cicd-pipeline-generation` 可生成 workflow | ⚠️ 只生成 YAML，不保证落地运行 |
| G2 | 形成可追溯制品 | 无 | ❌ 无制品命名/校验/追溯规范 |
| G3 | 存在明确发布或部署流程 | `dockerfile-generation`、`env-config-generation`、部署脚本 | ⚠️ 有零件，无**发布编排**（无 release pipeline） |
| G4 | 存在发布后的验证 | `deployment-verification` | ⚠️ 需确认是否真跑（大概率是生成验证方案） |
| G5 | CI/CD 日志可追溯到对应 Commit / PR | 无 | ❌ 无 commit ↔ run ↔ artifact 关联 |

---

### H. 反馈闭环 —— 基本缺失（1/5）

Checklist 要求的链路：`用户/测试反馈 → 任务 → AI 分析 → 修复 → 自动测试 → PR → CI → 发布 → 重新验证`

| # | 验收项 | 差距 |
|---|---|---|
| H1 | 反馈有记录 | ❌ 无 feedback intake 入口 |
| H2 | 修复任务有记录 | ✅ `docs/lijianxin/tasks/` 任务文件 + 归档 |
| H3 | 修复存在自动测试 | ❌ 依赖 C4/D2 |
| H4 | 修复经过同样 PR 门禁 | ❌ 依赖 E |
| H5 | 最终验证结果可追溯 | ⚠️ 归档保留执行摘要，但**不关联测试结果** |

---

### I. 团队独立能力 —— 不适用（T3）

12 项全部是**人的能力**，不是工具能力。
系统层能提供的只有：标准化 SOP、可复用的 Playbook、模板、演练脚本、`cheers` 式初始化引导。
现有 `cheers` 覆盖了"项目初始化"，但没有覆盖"团队按 L3 流程作业"的引导。

---

## 2. 一票否决项对照

| 编号 | 否决项 | 系统层能否支撑 |
|---|---|---|
| V1 | 主干存在跳过 PR 的合入方式 | 部分（T2，需分支保护 + 系统拒绝直推） |
| V2 | 测试失败仍可 Merge | ✅ 可支撑（需 C4 + E8） |
| V3 | 没有可运行的 Unit/Integration/E2E 体系 | ✅ 可支撑（需新增 runner） |
| V4 | AI 只用于编码，未进入需求/Plan/验证 | 部分（需求 ✅、Plan ⚠️、验证 ❌） |
| V5 | 只能提供演示 Demo | 部分（任务归档有价值，但缺证据链） |
| V6 | 脱离顾问无法独立 | ❌（T3） |

**触发的根因高度集中在 V2/V3/V4**，即「跑不了测试、过不了门禁」。

---

## 3. 缺失能力清单（T1，可补齐）

### 3.1 必须新增的 Skill

| 优先级 | 建议名称 | 解决的问题 | 关键能力 | 对应章节 |
|---|---|---|---|---|
| **P0** | `test-runner` | AI 调用不了测试 | 检测并执行 `npm test`/`vitest run`/`jest`/`playwright test`；捕获 stdout/stderr；**结构化失败日志**（失败用例名、断言 diff、文件:行号） | C4/C5/C7、D2 |
| **P0** | `auto-fix-loop` | 无自验证闭环 | 读失败摘要 → 定位代码 → 修改 → 重跑 → 最多 N 轮 → 输出收敛报告；全部通过才放行 | D3–D7、V2 |
| **P0** | `acceptance-criteria` | 验收标准不可执行 | 把需求转成带 **AC-ID** 的结构化验收标准；建立 AC-ID ↔ 测试用例 ↔ 执行结果 的三向映射 | B1/B2/B5 |
| **P1** | `dev-plan-generator` | 无任务级 Plan | 产出 Plan 文档：目标 / AC 清单 / 测试方案 / 边界场景 / 实施步骤 / 风险；**作为编码前置关卡** | A3、B3/B4 |
| **P1** | `pr-workflow` | 无 PR 与门禁 | 建分支 → 建 PR（自动写描述）→ 查询 Required Check 状态 → 未通过则**拒绝 merge** → 生成 branch protection 配置 | E1–E9 |
| **P1** | `code-reviewer` | 无 AI Review | 按 checklist 维度出结构化 findings（严重度/文件/行/建议）；产出可归档的 Review 报告；记录问题处置状态 | A7、F1–F5 |
| **P2** | `release-verifier` | 无发布验证与追溯 | 发布后冒烟/健康检查；生成 `commit ↔ PR ↔ CI run ↔ artifact ↔ 发布记录` 追溯清单 | G2/G4/G5 |
| **P2** | `evidence-exporter` | 无证据包 | 汇总 task 归档 + 会话日志 + PR + CI + Review 为一份验收证据包 | H5、V5 |

### 3.2 必须增强的现有 Skill

| Skill | 增强点 |
|---|---|
| `test-generator` | 删掉"不自动执行完整测试套件"的硬限制，或改为"生成后交由 `test-runner` 执行"；`test-verification` 从"语法检查"升级为"实跑" |
| `git-assistant` | 新增 `pr-creation` 原子；`branch-management` 的 `PROTECTED_BRANCHES` 从"不删除"升级为"禁止直推/必须走 PR" |
| `bug-solver` | 末位接 `auto-fix-loop`，`fix-verification` 必须实跑测试而非静态检查 |
| `code-generator` | `code-validation` 第 260 行"测试用例验证检查功能是否满足需求，不实际运行测试"需改为可执行验证；DAG 前插 Plan 关卡 |
| `deploy-helper` | `cicd-pipeline-generation` 增加 Required Check 配置段；`deployment-verification` 明确实际执行 |
| `orchestrator` | 引入**门禁型原子（gate）**：DAG 节点可声明"必须 passed 才可继续"，否则中断并报告 |
| `requirement-generator` | 接 `acceptance-criteria`，`test_cases` 增加 `ac_id` 与 `assertion` 字段 |

### 3.3 必须新增的编排层

当前只有一条预编排流程：`pipelines/frontend-page-development.md`（且只覆盖 页面设计 → 代码）。
L3 需要一条**端到端交付流程**：

```
pipelines/l3-delivery.md
S1 需求澄清        → requirement-generator / product-designer
S2 验收标准(AC)    → acceptance-criteria        [gate: 无 AC 不得进入 S3]
S3 开发 Plan       → dev-plan-generator         [gate: 无 Plan/测试方案不得进入 S4]
S4 编码            → code-generator
S5 测试生成        → test-generator
S6 执行 + 闭环      → test-runner → auto-fix-loop  [gate: 全绿才进入 S7]
S7 AI Review       → code-reviewer              [gate: 高危未处理不得进入 S8]
S8 PR + CI 门禁    → pr-workflow                [gate: Required Check 全绿才允许 merge]
S9 发布 + 验证      → deploy-helper / release-verifier
S10 证据归档       → evidence-exporter
```

这条 pipeline 本身就是 Checklist 第四部分"独立能力"考题的标准答案
（"理解目标 → 澄清需求 → 定义验收标准 → 形成 Plan → 测试设计 → AI 开发 → 自动验证 → PR → CI → Review → Merge → 发布验证"）。

---

## 4. 关键设计原则缺口

现有 Skill 体系有一个共同的隐性假设，恰好与 L3 冲突：

> **"AI 生成 → 人验收"**（`test-generator`、`code-validation`、`deployment-verification` 都遵循这个模式）

而 L3 要求的是：

> **"AI 生成 → 机器验收 → AI 依据机器结果自我修正 → 机器门禁放行"**

**人退到门禁外侧做最终 Review，而不是夹在每一步做手工确认。**

这不是加几个 Skill 就能自动获得的，需要在 orchestrator 的执行模型里引入一个新概念：
**可执行断言（executable assertion）**——每个阶段产出的不是"报告"，而是"能被下一条命令验证的布尔值"。

当前系统的 L0/L1/L2 校验是**语义校验**（检查输出存在、非空、满足完成标准），
L3 的 Machine Gate 需要的是**事实校验**（退出码、断言结果、CI 状态）。

---

## 5. 补齐路线建议

| 阶段 | 目标 | 交付物 | 验收标志 |
|---|---|---|---|
| **P0**（1–2 周） | 让 AI 能跑测试 | `test-runner` + `auto-fix-loop` | 给定一个失败测试，AI 能自动跑到通过 |
| **P1**（2–3 周） | 让验收可执行 | `acceptance-criteria` + `dev-plan-generator` | 任意需求可产出 AC-ID 与可执行用例 |
| **P2**（2–3 周） | 建立门禁 | `pr-workflow` + `code-reviewer` + branch protection 配置 | 失败 PR 无法 merge（E8 现场测试通过） |
| **P3**（1–2 周） | 串成闭环 | `pipelines/l3-delivery.md` + `release-verifier` + `evidence-exporter` | 一个真实 Feature 走完全链路并产出证据包 |
| **P4**（持续） | 团队独立（T3） | 作业手册 / 演练脚本 / onboarding | 两名成员脱离顾问独立完成 |

---

## 6. 与 Checklist 最终判据的映射

| Checklist 五件事 | 现有系统 | 补齐后 |
|---|---|---|
| ① AI First | 编码强、验证弱 | ✅ |
| ② Validation First | ❌ 无 AC 前置 | ✅ P1 |
| ③ Closed Loop | ❌ 断在"读失败日志" | ✅ P0 |
| ④ Machine Gate | ❌ 完全无门禁 | ✅ P2 |
| ⑤ Evidence & Independence | 部分（任务归档） | ✅ P3 + P4 |

> 一句内部标准对照：**需求有标准（缺）、开发有 Plan（缺）、AI 能闭环（缺）、结果机器验（缺）、代码过门禁（缺）、过程可追溯（半有）、团队能独立（T3）**
> —— 七项里五项要靠 P0–P3 补齐。

---

## 7. 三类补齐后仍无法达到 L3 的部分（残余缺口）

> **前提假设**：T1 系统能力（8 个新 Skill + 6 处增强 + `l3-delivery` pipeline）、T2 工程设施（CI 平台、分支保护、Required Check）、T3 组织能力（SOP、演练脚本、onboarding、双种子成员）**全部补齐**。
> **结论**：**仍不能保证通过 L3 现场验收。**

### 7.1 判定依据变了

L3 的验收方式不是查文档，是 45–60 分钟现场验工程事实：

| 环节 | 时长 | 验的是什么 |
|---|---|---|
| 第一部分 团队说明 | 10 分钟 | 一个真实 Feature 的完整链路能否讲清 |
| 第二部分 随机抽查 | 20 分钟 | **随机**选一个近期真实需求、一个真实 PR、一次 CI、一次测试失败记录 |
| 第三部分 现场门禁测试 | 15 分钟 | **现场提交一个测试失败的 PR，看系统能不能真拦住**（"整个验收中最重要的一项"） |
| 第四部分 独立能力 | 15 分钟 | 随机让种子成员说明"给你一个新需求会怎么做" |

三类补齐解决的是「系统有没有这个能力」；现场验收验的是「**这个能力是不是一直在被真实使用**」。

> 前者是工程能力，后者是组织事实。**工具能造出前者，造不出后者。**

### 7.2 T1 残余：工具无法保证的「真实性」

| 残余缺口 | 为什么补 Skill 也解决不了 |
|---|---|
| **证据可以为验收而伪造** | 系统产出的 task 文件、Plan、Review 报告、CI 记录全部是可补录的。Checklist 第二部分明写「不能只展示提前准备好的样板任务」，随机抽查就是为了破这个。`evidence-exporter` 最多做交叉时间戳校验（Plan 创建时间 vs commit 时间 vs PR 时间），能发现"事后补录"，挡不住认真造假 |
| **AI Session 游离在系统外** | A 章证据要求「AI Session / Task Log / Plan / PR / Review 记录」。后四项系统能导出，**AI Session 在原始终端历史里**，且可能是本地未提交的。`evidence-exporter` 拿不到它 |
| **Plan 漂移** | B3 要求 Plan 含测试方案。系统能生成 Plan，保证不了开发时按它走——Plan 极易退化成一次性文档。现场抽查会拿 Plan 与最终实现对 |

**7.2.1 现场追问会暴露什么**

- 「这个需求当时是怎么澄清的？」——回答不出澄清过程，A1 即被质疑为补录。
- 「Plan 里写了要测这三个边界，为什么代码里没有？」——Plan 漂移直接暴露。
- 「这次 CI 是哪个 commit 触发的？」——追溯链断一环，G5 判否。

### 7.3 T3 残余：工具无法替代的「人的判断」

| # | 残余缺口 | 说明 |
|---|---|---|
| 1 | **验收标准「是否完整」，机器不知道** | `acceptance-criteria` 能把 AC 转成可执行用例，且全绿。但若把「登录要安全」写成「密码错误提示统一」，用例会通过——而真实安全要求（防爆破、防枚举）被漏掉了。B 章形式通过，实质是"验证了一个错误的验收标准" |
| 2 | **「关键行为」的识别是人定的** | C 章原话：「测试重点不是追求形式上的 Coverage 数字，而是关键行为是否可以通过机器判断」。系统能统计覆盖率，判断不了哪个是核心支付逻辑。90% 覆盖率但漏了资金链路，照样不过 |
| 3 | **E2E flaky 会让门禁名存实亡** | 这是 V2 的变形。E2E 天然不稳，团队最终只有两条路：retry 掩盖，或标 skip 忽略——**两条路都让 Machine Gate 变成摆设**。Skill 能检测 flaky（多次运行比对），消除不了。而现场第三部分就是要提交失败 PR 看能不能真拦住 |
| 4 | **AI Review 有天花板** | F 章要求「关键代码仍由人最终 Review」。`code-reviewer` 能覆盖模式化问题（注入、空指针、复杂度），覆盖不了架构级与跨模块业务语义。且 Checklist 明说「AI Review 不能替代 CI」——反过来也成立，**CI 也不能替代人的 Review** |
| 5 | **Review 质量不可验证** | 系统能记录「有人 approve」，记录不了「真的看了」。现场会追问「你为什么 approve 这段」，rubber-stamp 立刻暴露 |
| 6 | **I 章有「人数门槛」** | 12 项全是人的操作能力，且明确要求「**至少两名**种子成员」。Skill 能写 SOP、写演练脚本、做 onboarding，**创造不出第二个人** |

### 7.4 T2 残余：平台与架构边界

| 残余缺口 | 说明 |
|---|---|
| **门禁技术上是可绕过的** | branch protection 对 admin 无效。GitHub 有 bypass list，GitLab 管理员可直推 protected branch。T2 只能做到「生成配置 + 检测违规并报告」，做不到「物理上不可能」。现场门禁测试若验收人用管理员账号直接推，任何配置都挡不住 |
| **单机 / 单仓库定位** | 当前是 CLI 工具集，L3 验收是**团队级**（多仓库、多成员、多终端）。补 T3 能加 SOP，改变不了这个架构定位 |
| **没有真实环境就无从发布验证** | G4「存在发布后的验证」前提是真有环境。内部工具、demo 项目，这一步天然缺失 |

### 7.5 Checklist 自身的定位边界（不算缺口，但必须说清）

- **L3 ≠ 自主 Agent 开发**。文档自述：L3 代表「AI Native 研发所需要的**工程基础**已经建立」。三类补齐后证明的是"地基在了"，证明不了"研发效率提升"。
- **Checklist 只定义「达到」，没定义「维持」**。门禁被临时关闭后如何恢复、覆盖率衰减如何预警、flaky 治理如何持续——全部未定义。补齐后系统能"达到 L3"，但没有"不退回 L2"的机制。

### 7.6 残余缺口汇总

| 类别 | 补齐后仍达不到的 | 性质 |
|---|---|---|
| 真实性 | 证据可伪造、AI Session 游离在系统外、Plan 漂移 | 组织动机 |
| 人的判断 | AC 完整性、关键行为识别、flaky、Review 质量、独立能力人数 | 不可自动化 |
| 平台边界 | 门禁可被 admin 绕过、单机定位、无真实环境 | 架构 |
| Checklist 边界 | L3 ≠ 自主开发、无维持机制 | 定义范围 |

> **一句话**：三类补齐能把「团队能不能做到 L3」变成「能」；但现场验收问的是「你们是不是一直在这么做」。
> 前者是工程能力，后者是组织事实——后者只能靠真跑一段时间，任何 Skill 都造不出来。

---

## 8. 需求 → 代码合入 段落：技能补齐方案

> 本章是第 3 章的**收敛版**：只覆盖「需求接收 → 代码合入主干」这一段，给出可直接排期的 Skill 清单。
> 第 3.1 / 3.2 节是全链路视角（含合入之后的打包、发布、证据归档）；本章是其中可独立落地、且与 L3 一票否决直接相关的一段。

### 8.1 范围界定

| 项 | 内容 |
|---|---|
| 起点 | 接收业务需求 |
| 终点 | 通过 `pr-workflow` 门禁，代码合入主干 |
| 不含 | 打包、上线、发布后验证、线上反馈回流（归属第 3 章 P2 与第 7 章） |
| 对应 Checklist | A（部分）、B（全部）、C（全部）、D（全部）、E（全部）、F（全部） |

### 8.2 现状盘点：11 个环节，现有 Skill 覆盖 4 个

| # | 环节 | 现有 | 状态 |
|---|---|---|---|
| 1 | 需求接收与拆分 | `requirement-generator` | ✅ 前端导向 |
| 2 | 验收标准（可执行） | — | ❌ |
| 3 | 开发 Plan | — | ❌ |
| 4 | 接口契约 | `requirement-generator/api-spec-designer` | ⚠️ 弱，非独立能力 |
| 5 | 数据 / 向量库设计 | — | ❌ |
| 6 | 服务端编码 | `code-generator` | ❌ **不支持后端栈** |
| 7 | 前端编码 | `code-generator` | ✅ |
| 8 | 测试执行 | `test-generator` | ❌ 只生成不执行 |
| 9 | 失败修复闭环 | `bug-solver` | ⚠️ 无机器回路 |
| 10 | 前后端联调 | — | ❌ |
| 11 | Review + 合入门禁 | `git-assistant` | ❌ 无 PR |

> **底层事实**：`code-generator/atomic-skills/tech-stack-detection` 只识别 Vue / React / Angular + JS / TS，**不含任何服务端技术栈**。
> work.md 的服务端链路（数据库 → 接口文档 → 服务端代码）在系统里没有支撑——这比"缺测试执行"更底层，因为它决定了服务端那半条线根本走不通。

### 8.3 必须新增的 8 个 Skill

#### P0 —— 卡一票否决，缺一不可

##### 8.3.1 `test-runner`（测试执行器）

- **定位**：AI 唯一的「调用测试」入口。
- **输入**：测试文件、运行命令、超时、过滤条件（unit / integration / e2e）。
- **输出**：`{ status, passed, failed[], duration, logs[] }`；每个失败项必须含 **用例名 + 断言 diff + 文件:行号 + 堆栈**。
- **硬约束**：分层执行；**禁止把非零退出码当成功**；日志必须落盘可追溯。
- **解决**：C4 / C5 / C7 / D2。

##### 8.3.2 `auto-fix-loop`（验证驱动修复闭环）

- **定位**：L3「最重要的验收项之一」——把「流程重试」换成「测试驱动的修复循环」。
- **输入**：`test-runner` 的失败报告。
- **输出**：修改后的代码 + 每轮重跑结果 + 收敛报告（第 N 轮全绿 / 未收敛原因）。
- **硬约束**：最多 **5 轮**；**禁止通过 skip / only / 改断言 / 删用例来"通过"**；每轮必须重跑全部受影响的测试；未全绿不得放行。
- **解决**：D3–D7 / A6 / V2。

##### 8.3.3 `pr-workflow`（PR 与合入门禁）

- **定位**：把「代码可合入标准」从人的判断变成机器的判断。
- **输入**：分支、提交、关联的 AC-ID 与 task ID。
- **输出**：PR（标题 / 描述 / 关联项）+ Required Check 实时状态 + merge 判定。
- **硬约束**：Required Check（unit / integration / e2e / build）未全绿时**拒绝 merge**；检测到主干直推时输出**违规报告**；生成 branch protection 配置模板。
- **解决**：E1–E9 / V1 / V2。

##### 8.3.4 `acceptance-criteria`（验收标准结构化）

- **定位**：把「一句话需求」变成「可被机器判定的断言」。
- **输入**：需求拆分文档。
- **输出**：AC 列表（**AC-ID** + 描述 + 判定方式 + 断言表达式）+ AC ↔ 测试用例映射表。
- **硬约束**：每条 AC 必须有可执行判定方式；**无法转成断言的 AC 不得进入编码**。
- **解决**：B1 / B2 / B5。

#### P1 —— 卡 B 章与 F 章

##### 8.3.5 `dev-plan-generator`（任务级开发 Plan）

- **定位**：补齐 A3 / B3 / B4——现在完全没有。
- **输入**：需求 + AC 列表。
- **输出**：Plan 文档：目标 / 前后端拆分与并行分工 / **边界场景清单** / 测试方案 / 实施步骤 / 风险与回退。
- **硬约束**：无 Plan 或无测试方案时，**作为 gate 阻断编码**。
- **解决**：A3 / B3 / B4。

##### 8.3.6 `code-reviewer`（AI Review）

- **定位**：F 章唯一解法——注册表 23 个主 Skill 里一个 Review 类都没有。
- **输入**：diff + AC 列表 + Plan。
- **输出**：结构化 findings（严重度 / 文件 / 行 / 问题 / 建议）+ 处置状态（未处理 / 已修 / 已驳回+理由）+ 准入结论（pass / block）。
- **硬约束**：高危 finding 未处理不得进入 PR；产出物必须归档；明确标注「**AI Review 不替代 CI，也不替代人工 Review**」。
- **解决**：A7 / F1–F5。

#### P1 —— work.md 明确要求，L3 未强制（业务必需）

##### 8.3.7 `data-schema-designer`（数据与向量库设计）

- **定位**：work.md 有「数据库（数据流关系）」，现有系统 0 覆盖。
- **输入**：业务模块拆分。
- **输出**：关系型——表结构 / 字段类型 / 索引 / 外键 / 数据流关系图；向量库——切片策略 / embedding 模型 / 元数据 schema / 检索参数（topK、阈值）。
- **硬约束**：涉及向量库时必须同时产出**召回评估方案**，否则「召回」无法验证。
- **解决**：work.md 服务端链路第 1 环。

##### 8.3.8 `contract-verifier`（前后端契约验证）

- **定位**：work.md 的「前后端联调」是独立环节，现在没有 Skill 承接。
- **输入**：接口契约（服务端产出）+ 前端实际调用 + 后端实现。
- **输出**：契约一致性报告——字段名 / 类型 / 必填 / 状态码 / 错误码 / 分页结构，逐项 diff。
- **硬约束**：契约不一致时阻断合入；作为 E2E 的前置（契约层比 E2E 更早、更快、更稳）。
- **解决**：work.md 合流节点。

### 8.4 必须增强的 6 处

| Skill | 改什么 | 为什么必须改 |
|---|---|---|
| `code-generator` | `tech-stack-detection` **增加服务端栈**（Node / Java / Go / Python + 框架 + 数据库）；`code-validation` 第 260 行「不实际运行测试」改为调用 `test-runner` | 现在只支持前端，**服务端链路完全跑不通** |
| `test-generator` | 删除 `SKILL.md:105`「不自动执行完整测试套件」及完成标准第 6 条限制；`test-verification` 从「语法检查」升级为「调用 `test-runner` 实跑」 | 否则 AI 永远调用不了测试 |
| `bug-solver` | 在 `test-suggestion` 之后接 `auto-fix-loop`；`fix-verification` 必须实跑测试 | 现在的修复验证是静态的，不构成 D 章闭环 |
| `git-assistant` | 新增 `pr-creation` 原子；`branch-management` 的 `PROTECTED_BRANCHES` 从「不自动删除」升级为「**禁止直推，必须走 PR**」 | E1 / E2 的唯一入口 |
| `requirement-generator` | `test_cases` 增加 `ac_id` / `assertion` 字段 | 打通 B5 的 AC ↔ 用例映射 |
| `orchestrator` | 引入**门禁型原子（gate）**：DAG 节点可声明「必须 passed 才可继续」，否则中断并报告 | 没有 gate，上述 Skill 全部只是"可选项" |

### 8.5 这一段的 gate 链

```
需求
 └─[S1] 需求拆分          requirement-generator
 └─[S2] AC 结构化          acceptance-criteria     ── gate: 无断言不得进 S3
 └─[S3] 开发 Plan          dev-plan-generator      ── gate: 无测试方案 / 边界清单不得进 S4
 └─[S4a] 服务端            data-schema-designer → 接口契约 → code-generator
 └─[S4b] 前端              交互文档 → 消费契约 → code-generator
        （S4a 的接口契约 → S4b 的跨分支依赖）
 └─[S5] 测试生成           test-generator
 └─[S6] 执行 + 闭环        test-runner → auto-fix-loop ── gate: 未全绿不得进 S7
 └─[S7] 契约验证          contract-verifier       ── gate: 契约不一致不得进 S8
 └─[S8] AI Review         code-reviewer           ── gate: 高危未处理不得进 S9
 └─[S9] PR + CI           pr-workflow             ── gate: Required Check 未全绿不得 merge
 └─ 合入主干
```

**与第 3.3 节单线 pipeline 的差异**：本链是**双链路 + 契约合流**，不是串行步骤。
服务端与前端是两个可并行的执行域，S4a 产出的接口契约是 S4b 的**跨分支依赖**——这是 work.md 明确的设计（「接口文档 = 前端代码先行的依据」），第 3.3 节的单线版本没有表达出来。

### 8.6 最小可行集（只能先做 4 个时的顺序）

| 顺序 | Skill | 理由 |
|---|---|---|
| 1 | `test-runner` | 没有它，C4 / C7 / D2 全是空的，后面所有环节无从谈起 |
| 2 | `auto-fix-loop` | L3 原话「最重要的验收项之一」 |
| 3 | `pr-workflow` | 一票否决 V1 / V2 的唯一出口 |
| 4 | `acceptance-criteria` | B 章不解决，测试没有判定依据 |

> 这 4 个 + `code-generator` 服务端栈增强，可把「需求 → 合入」从 0 分拉到**能过现场门禁测试**的水准。
> 剩下 4 个（Plan / Review / 数据设计 / 契约验证）决定的是随机抽查时能不能答得上来。

### 8.7 与第 3 章的关系

| 第 3 章条目 | 本章处理 |
|---|---|
| `test-runner` / `auto-fix-loop` / `acceptance-criteria` / `dev-plan-generator` / `pr-workflow` / `code-reviewer` | 展开为 8.3 的 P0 / P1 细化版 |
| `release-verifier` / `evidence-exporter` | 属合入之后，本章不涉及，仍按第 3 章 P2 执行 |
| 3.2 的 `deploy-helper` 增强 | 属合入之后，本章不涉及 |
| 3.3 的单线 `l3-delivery` pipeline | 由 8.5 的双链路版本替代；发布段仍接 3.3 |

---

## 附录：现有 23 个主 Skill 与 L3 章节对照速查

| Skill | 对应 L3 章节 | 类型 |
|---|---|---|
| orchestrator | 全流程（调度） | 编排 |
| requirement-generator | A1、B1（弱） | 生成 |
| product-designer | A1、B1（弱） | 生成 |
| page-layout-designer | A2 | 生成 |
| code-generator | A2、A4 | 生成 |
| code-optimizer | A2、A4 | 生成 |
| bug-solver | A4、A8（弱） | 生成 |
| test-generator | A5、C1–C3 | 生成 |
| security-scanner | F（部分，非 Review 交付物） | 分析 |
| deploy-helper | G1、G3、G4（弱） | 生成 |
| git-assistant | E（仅分支/提交，无 PR） | 操作 |
| doc-generator | 无直接对应 | 生成 |
| code-structure-analyzer | 无直接对应 | 分析 |
| project-cloud-map | 无直接对应 | 分析 |
| project-planner | A3（错位：项目排期≠开发 Plan） | 生成 |
| scan-object-info | 无直接对应 | 分析 |
| code-style-generator | 无直接对应 | 生成 |
| personal-code-habits-generator | 无直接对应 | 生成 |
| cheers | 无直接对应（初始化） | 编排 |
| skill-analyzer | 无直接对应 | 分析 |
| skill-creator-orchestrator | 无直接对应（元能力） | 编排 |
| claude-code-skills-release-manager | 无直接对应（元能力） | 编排 |
| daily-report | 无直接对应 | 生成 |
| css-config-generator | 无直接对应 | 生成 |

**统计**：直接支撑 L3 章节的 11 个，且其中 **7 个只到"生成"为止**，无一具备"执行 + 阻断"能力。

---

*文档版本：v1.2（新增第 8 章：需求 → 代码合入 段落的技能补齐方案）*
*比对基准：L3 Checklist（A–I 九章）*
*系统快照：skills_register.md v2.0（23 主技能，2026-11-24）*
