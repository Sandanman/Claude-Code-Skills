---
name: code-review
description: 对代码改动做结构化 AI Review：校验是否符合需求与功能、是否符合项目语言框架规范、是否存在语法/编译/类型错误，并在发现问题后自主检验、修复、复验，输出可归档的 Review 报告与准入结论。当用户要求代码 Review、审查改动、检查 PR 或判断能否合入时触发。
---

# Code Review 主 Skill

## 核心定位

`code-review` 是 AI Review 的唯一入口，回答一个问题：**这批改动能不能进主干。**

它不只给意见，还要能自己验证——发现问题后进入「修复 → 复验」循环，直到问题闭环或确认无法自动修复并如实上报。

**边界**：
- AI Review **不替代 CI**：Review 判断「代码可能有没有问题」，CI 判断「代码实际是否满足可执行条件」。
- AI Review **不替代人工 Review**：架构取舍、业务语义、跨模块影响仍由人做最终判断。
- 本 Skill 输出的是**准入意见**，不是合并许可；合并由 `pr-workflow` 按 Required Check 决定。

## 四项必检

| 编号 | 检查项 | 判定依据 | 失败级别 |
|------|--------|---------|---------|
| R1 | **符合需求与功能** | 对照 `requirements.json` / AC 清单 / Plan，逐条核对改动是否实现、是否多实现、是否走偏 | blocker |
| R2 | **符合项目语言框架要求** | 对照 `CODE_STYLE.md`、项目技术栈、目录约定、命名与分层规则 | major |
| R3 | **无语法 / 编译 / 类型错误** | ESLint / tsc / 构建命令 / 语言编译器，**以实际执行结果为准** | blocker |
| R4 | **发现问题的自主修复验证** | 修复后必须重跑 R1–R3 与相关测试，未复验通过的修复不算修复 | blocker |

## 问题分级

| 级别 | 含义 | 对合入的影响 |
|------|------|-------------|
| `blocker` | 功能不符、编译失败、类型错误、安全漏洞、数据破坏风险 | **阻断合入** |
| `major` | 规范违背、错误处理缺失、边界未覆盖、性能明显退化 | 需修复或书面说明后才可合入 |
| `minor` | 命名、注释、可读性、可简化处 | 不阻断，记录待办 |
| `info` | 观察与建议，不改也不影响 | 仅记录 |

## 执行流程

```text
S1 code-collection（收集改动范围）
  ↓
S2 并行：requirement-conformance + stack-conformance + static-check
  ↓
S3 汇总与分级（去重、定级、给文件:行号）
  ↓
S4 self-fix-loop（blocker / major 自动修复并复验，最多 5 轮）
  ↓
S5 输出 Review 报告与准入结论
```

### S1 收集改动

- 默认范围：`git diff`（工作区）、`git diff --staged`、或指定 PR / commit range。
- 记录改动文件清单、增删行数、涉及模块与层级（前端 / 服务端 / 共享）。
- 必须同时读取：需求文档、AC 清单、Plan（存在时）、`CODE_STYLE.md`（存在时）。
- 缺需求文档时，R1 降级为「无法核对」，**不得默认为通过**。

### S2 三项并行检查

三项互不依赖，可并行执行；任一项无法执行时必须记录原因，不得静默跳过。

### S3 汇总与分级

- 同一问题多处出现时合并为一条，列出所有位置。
- 每条问题必须含：级别、文件、行号、问题描述、修复建议、所属检查项（R1/R2/R3）。
- 分级不明确时取更严格的一级。

### S4 自主修复验证循环

对 `blocker` 与 `major`：

1. 生成最小修复方案（不改变需求语义）。
2. 应用修复。
3. **复验**：重跑 R1–R3 与受影响的测试。
4. 未闭环则进入下一轮，最多 5 轮。
5. 达到上限仍未闭环时，标记 `unresolved`，列出阻塞原因与建议，**不得声称已修复**。

约束：
- 不得通过改断言、跳过用例、放宽 lint 规则、加 `// @ts-ignore` 来「修复」问题。
- 修复必须保持与需求文档一致；需要变更需求时先停下来问用户。
- 每轮修复都记录 diff 摘要与复验结果，可回溯。

### S5 输出

产物固定两份：`code-review_{范围}_{时间戳}.md` 与 `.json`。

## 输出契约

```json
{
  "version": "1.0",
  "generated_at": "",
  "scope": { "type": "diff | staged | pr | commit_range", "ref": "", "files": [] },
  "inputs": { "requirements": "path | 无", "plan": "path | 无", "code_style": "path | 无" },
  "checks": {
    "R1_requirement": { "status": "passed | failed | not_applicable", "evidence": "" },
    "R2_stack": { "status": "passed | failed | warning", "evidence": "" },
    "R3_static": { "status": "passed | failed | not_run", "commands": [], "output_path": "" },
    "R4_fix_loop": { "rounds": 0, "fixed": [], "unresolved": [] }
  },
  "findings": [
    {
      "id": "CR-01",
      "severity": "blocker | major | minor | info",
      "check": "R1 | R2 | R3",
      "file": "",
      "line": 0,
      "issue": "",
      "suggestion": "",
      "status": "open | fixed | unresolved | rejected",
      "resolution_note": ""
    }
  ],
  "summary": { "blocker": 0, "major": 0, "minor": 0, "info": 0 },
  "verdict": {
    "decision": "pass | pass_with_notes | block",
    "reason": "",
    "blocking_findings": []
  }
}
```

**准入结论规则**：

| 条件 | decision |
|------|---------|
| 存在 `open` 或 `unresolved` 的 blocker | `block` |
| 无 blocker，但存在未处理的 major | `block`（需修复或书面说明） |
| 仅 minor / info | `pass_with_notes` |
| 全部通过 | `pass` |

## 完成标准

1. 改动范围已确定，文件清单与实际 diff 一致。
2. R1 / R2 / R3 三项均已执行，或明确记录无法执行的原因。
3. R3 使用**实际命令输出**判定，未凭空推断。
4. 所有问题都有级别、文件、行号、建议与所属检查项。
5. R4 对 blocker / major 执行了修复与复验，记录轮次与结果。
6. `verdict.decision` 与 findings 状态一致，无 blocker 却被判 `pass` 视为失败。
7. 报告已落盘为 md + json，两者内容一致。

## 错误处理

- **无需求文档**：R1 标 `not_applicable`，整体最多 `pass_with_notes`，不得判 `pass`。
- **构建/类型检查命令不存在**：R3 标 `not_run`，提示需补 CI，整体最多 `pass_with_notes`。
- **修复会改变需求语义**：停止修复，输出待确认项。
- **5 轮未闭环**：标记 `unresolved`，给出手工修复建议。
- **改动范围过大（>500 文件）**：要求用户缩小范围或分批审查。

## 注意事项

- 不做风格偏好之争：以项目 `CODE_STYLE.md` 为准，无规范时才用通用规范并标注「无项目规范」。
- 不因为是 AI 生成的代码就放松标准，也不因为是人写的就提高标准。
- 安全相关问题（注入、越权、敏感信息泄露）默认为 `blocker`，见 `security-scanner`。
- 报告只来自本次真实执行结果，不虚构检查结论。

## 文件系统位置

- 主 Skill：`.claude/skills/code-review/SKILL.md`
- 原子 Skill：`.claude/skills/code-review/atomic-skills/*/SKILL.md`

## 版本

- v1.0：初始版本。四项必检（需求符合 / 框架规范 / 语法编译 / 自主修复验证），四档问题分级，五段执行流程，md + json 双产物。
