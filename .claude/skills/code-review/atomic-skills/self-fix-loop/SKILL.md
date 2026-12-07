---
name: self-fix-loop
description: 对 Review 发现的 blocker / major 问题生成最小修复、应用并复验，最多 5 轮，输出闭环结果。
---

# Self Fix Loop 原子 Skill

## 职责

回答一个问题：**这些问题能不能自己修好，修完之后是不是真的好了。**

这是「发现问题 → 自主检验修复验证」的落地环节。

## 输入

- 汇总后的 findings（含 `severity`、`file`、`line`、`check`）
- `code-collection` 的上下文（需求文档、规范、技术栈）
- 可复用的检查能力：`requirement-conformance`、`stack-conformance`、`static-check`、测试执行

## 执行

```text
筛选 blocker / major
  ↓
生成最小修复方案
  ↓
应用修改
  ↓
复验：重跑 R1 + R2 + R3 + 受影响测试
  ↓
全部闭环？ → 结束
  否 → 下一轮（最多 5 轮）
```

### 每轮规则

1. **最小改动**：只改与 finding 直接相关的代码，不顺手重构、不扩大范围。
2. **不改需求**：修复必须保持需求语义；需要变更需求时停止并输出待确认项。
3. **必须复验**：修复后重跑三项检查与受影响测试，记录结果；不复验的修复不算修复。
4. **必须可回溯**：每轮记录 diff 摘要、修复的 finding ID、复验结论。
5. **禁止作弊**：不得改断言、跳过用例、放宽 lint 规则、加 `@ts-ignore` / `# noqa` / `eslint-disable` 来消掉问题。

### 停止条件

- 全部 blocker / major 状态变为 `fixed` → 正常结束。
- 达到 5 轮仍有未闭环 → 标记 `unresolved`，输出阻塞原因与手工修复建议。
- 修复会改变需求语义 → 立即停止，转人工确认。

## 输出

```json
{
  "rounds": [
    {
      "round": 1,
      "fixed": ["CR-01"],
      "attempted": ["CR-01", "CR-02"],
      "recheck": {
        "R1": "passed | failed",
        "R2": "passed | warning",
        "R3": "passed | failed",
        "tests": "passed | failed | not_run"
      },
      "diff_summary": "",
      "note": ""
    }
  ],
  "status": "closed | partially_closed | unresolved",
  "fixed": [],
  "unresolved": [
    { "id": "CR-02", "reason": "", "suggestion": "" }
  ]
}
```

## 完成标准

1. 所有 blocker 与 major 都被尝试处理，或有明确的未处理原因。
2. 每条 `fixed` 的 finding 都有对应的复验通过记录。
3. 复验包含 R1（需求）、R2（规范）、R3（编译）与受影响测试。
4. 未闭环项标记 `unresolved` 并给出建议，不声称已修复。
5. 全程未出现改断言、跳过用例、禁用规则等作弊行为。

## 错误处理

- 修复引入新 blocker：本轮记为失败，回退该轮改动后重试。
- 复验环境不可用：标 `not_run`，整体最多 `partially_closed`。
- 多轮反复修改同一处：超过 3 轮时停止，判定为设计问题，提交人工决策。
- 无权限修改文件：报告权限问题，列出需要人工应用的 diff。

## 注意事项

- 自修复的边界是「把已知问题修对」，不是「顺手把代码改好看」。
- 修不动的要如实上报，虚报闭环比不修更糟。
- 每轮都是可回退的独立单元，便于人工接管。

## 版本

- v1.0：初始版本。最多 5 轮，强制复验，禁止作弊式修复。
