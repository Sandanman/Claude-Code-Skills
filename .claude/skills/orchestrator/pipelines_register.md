# 预编排流程注册表

> 预编排流程是预先定义的多主 Skill 固定链路。orchestrator 在主 Skill 匹配之前先读取本文件：命中则按对应流程文件执行，未命中再走常规单 Skill 匹配（`skills_register.md`）。
> 流程引用的每个主 Skill 必须在 `skills_register.md` 中 `status: 启用`，否则不得执行该流程，并明确报告缺失项。

version: 1.1

```yaml
- name: ai-native-delivery
  desc: AI Native 交付全链路：需求拆分与验收标准 → 服务端/页面双轨设计 → 代码生成 → 测试执行与修复闭环 → 代码 Review → PR 门禁 → 打包上线
  path: .claude/skills/orchestrator/pipelines/ai-native-delivery.md
  stages:
    - id: S1
      skill: requirement-generator
      output: docs/lijianxin/requirement-generator/requirements_{需求名称}.json + .md
    - id: S2A
      skill: code-generator
      output: 服务端数据表结构、迁移方案、接口契约
    - id: S2B
      skill: page-layout-designer
      output: docs/lijianxin/page-layout-designer/{页面名}_{timestamp}/page-layout.json + .md
    - id: S3A/S3B
      skill: code-generator
      output: 服务端与前端代码
    - id: S4
      skill: test-generator
      output: 测试代码 + 结构化执行结果
    - id: S5
      skill: bug-solver
      output: 修复 diff + 回归测试结果
    - id: S6
      skill: code-review
      output: docs/lijianxin/code-review/code-review_{范围}_{时间戳}.md + .json
    - id: S7
      skill: git-assistant
      output: PR 链接、Required Check 状态、merge_decision
    - id: S8
      skill: deploy-helper
      output: 制品、部署记录、健康检查结果
  match_keywords: 走完整流程, 完整研发流程, 需求到上线, 端到端开发, AI Native 流程, 从需求到合入, 按工作流开发, 完整交付流程
  input_patterns: [原型页面 URL, 需求文档路径或链接, 自然语言需求]
  route: durable
  execution_mode: serial_by_default
  parallel_lanes: [S2A, S2B]
  status: 启用

- name: frontend-delivery
  desc: 前端单轨交付：需求拆分 → 页面交互设计 → 前端代码 → 联调验证 → 测试闭环 → Review → PR 门禁
  path: .claude/skills/orchestrator/pipelines/frontend-delivery.md
  stages:
    - id: S1
      skill: requirement-generator
      output: requirements_{需求名称}.json + .md（frontend 层聚焦）
    - id: S2
      skill: page-layout-designer
      output: page-layout.json + .md
    - id: S3
      skill: code-generator
      output: 前端代码
    - id: S4
      skill: test-generator
      output: 契约一致性报告（由 E2E 用例校验接口契约，无独立契约 Skill）
    - id: S5
      skill: test-generator
      output: 测试代码 + 执行结果
    - id: S6
      skill: bug-solver
      output: 修复 diff + 回归结果
    - id: S7
      skill: code-review
      output: code-review_{范围}_{时间戳}.md + .json
    - id: S8
      skill: git-assistant
      output: PR + merge_decision
  match_keywords: 前端完整流程, 前端需求到合入, 前端页面并验证, 开发前端功能并提PR, 前端交付
  input_patterns: [原型页面 URL, 需求文档路径或链接, 自然语言需求]
  route: durable
  execution_mode: serial
  status: 启用

- name: backend-delivery
  desc: 后端单轨交付：需求拆分 → 数据与接口设计 → 服务端代码 → 接口测试闭环 → Review → PR 门禁 → 契约交付
  path: .claude/skills/orchestrator/pipelines/backend-delivery.md
  stages:
    - id: S1
      skill: requirement-generator
      output: requirements_{需求名称}.json + .md（server 层聚焦）
    - id: S2
      skill: code-generator
      output: 表结构、迁移方案、接口契约
    - id: S3
      skill: code-generator
      output: 服务端代码
    - id: S4
      skill: test-generator
      output: 接口测试 + 执行结果
    - id: S5
      skill: bug-solver
      output: 修复 diff + 回归结果
    - id: S6
      skill: code-review
      output: code-review_{范围}_{时间戳}.md + .json
    - id: S7
      skill: git-assistant
      output: PR + merge_decision
    - id: S8
      skill: requirement-generator
      output: api-contract_{需求名称}.json（供 frontend-delivery 消费）
  match_keywords: 后端完整流程, 服务端需求到合入, 接口开发并验证, 开发后端功能并提PR, 后端交付, 服务端交付
  input_patterns: [需求文档路径或链接, 接口文档, 自然语言需求]
  route: durable
  execution_mode: serial
  status: 启用

- name: bug-fix-loop
  desc: 缺陷修复闭环：问题分类 → 根因定位 → 修复 → 测试执行 → 回归验证 → Review → PR 门禁
  path: .claude/skills/orchestrator/pipelines/bug-fix-loop.md
  stages:
    - id: S1
      skill: bug-solver
      output: 结构化问题报告
    - id: S2
      skill: bug-solver
      output: 根因与证据链
    - id: S3
      skill: bug-solver
      output: 修复 diff
    - id: S4
      skill: test-generator
      output: 回归用例 + 执行结果
    - id: S5
      skill: bug-solver
      output: 验证报告 + modification_validation
    - id: S6
      skill: code-review
      output: code-review 报告（可选）
    - id: S7
      skill: git-assistant
      output: PR + merge_decision
  match_keywords: bug修复流程, 缺陷修复闭环, 修复并验证, 修复后提PR, 线上问题修复, 故障修复流程
  input_patterns: [问题描述, 错误日志/堆栈, CI 失败链接, 已知根因]
  route: durable
  execution_mode: serial
  status: 启用

- name: frontend-page-development
  desc: 前端页面开发：需求分析 → 页面交互设计 → 代码生成。依照需求文档（原型链接、需求文档或自然语言）一次完成前端页面
  path: .claude/skills/orchestrator/pipelines/frontend-page-development.md
  stages:
    - id: S1
      skill: requirement-generator
      output: docs/lijianxin/requirement-generator/requirements_{需求名称}.json + .md
    - id: S2
      skill: page-layout-designer
      output: docs/lijianxin/page-layout-designer/{页面名}_{timestamp}/page-layout.json + .md
    - id: S3
      skill: code-generator
      output: 前端代码（用户指定目录，或 docs/lijianxin/code-generator/{页面名}/）
  match_keywords: 完成前端页面, 前端页面开发, 依照需求文档完成页面, 按需求文档开发页面, 从需求到页面代码, 需求文档到前端页面
  input_patterns: [原型页面 URL, 需求文档路径或链接, 自然语言需求]
  route: durable
  execution_mode: serial
  status: 启用
```

## 匹配规则

多个流程关键词可能重叠，按以下顺序判定，命中即停止，不继续向下比较：

| 顺序 | 判定 | 结论 |
| --- | --- | --- |
| 1 | 明确提到「缺陷 / bug / 线上问题 / 故障」且要求修复 | `bug-fix-loop` |
| 2 | 明确提到「后端 / 服务端 / 接口」且要求完整流程或合入 | `backend-delivery` |
| 3 | 明确提到「前端」且要求完整流程、验证或合入 | `frontend-delivery` |
| 4 | 同时提到前端与服务端，或说「完整流程 / 端到端 / 需求到上线」 | `ai-native-delivery` |
| 5 | 只要求「完成前端页面 / 按需求文档开发页面」，不涉及测试与合入 | `frontend-page-development` |
| 6 | 只要求「设计页面 / 页面交互设计」 | 不命中，走 `page-layout-designer` 单 Skill |
| 7 | 只要求「生成代码」且已有 `page-layout.json` | 不命中，走 `code-generator` 单 Skill |
| 8 | 只要求「分类 / 判断优先级 / 分析原因」，不要求修复 | 不命中，走 `bug-solver` 单 Skill |

补充规则：

- **顺序 2 与 3 冲突**（如「前后端都按完整流程」）→ 按顺序 4 走 `ai-native-delivery`。
- **意图介于单 Skill 与预编排流程之间、无法判断** → 按 `user_interaction.md` 的 D2 一次性询问，选项列出候选流程。
- **用户明确说「只做到某阶段」** → 仍命中对应流程，在该阶段结束后停止并标记 `stop_after`。
- 命中预编排后，若流程引用的 Skill 未启用，不执行并报告缺失项。

## 维护说明

- 新增预编排流程：在 `pipelines/` 下新建流程文件，并在本文件追加索引条目；流程引用的主 Skill 必须已注册。
- 修改阶段、产物路径或关卡时，同步更新流程文件与本索引。
- 阶段引用的主 Skill 未启用时：流程不得执行并报告缺失项；若命中 `HARNESS_CONFIG.enabled`，可按 `SKILL.md` 9.5 节调度 `harness-explorer`（输出“需要 Harness”提示，无需用户确认），探索失败或未启用时阻断并报告。
