---
name: requirement-conformance
description: 对照需求文档与 AC 清单，核对改动是否实现需求、是否多实现、是否偏离功能边界。
---

# Requirement Conformance 原子 Skill

## 职责

回答一个问题：**这批改动是不是需求要的东西，且只是需求要的东西。**

## 输入

- `code-collection` 输出的 `diff` 与 `references`
- 需求文档 / AC 清单 / Plan（存在时）

## 执行

1. **建立核对清单**：从需求文档提取 AC（`ac_id` + 验收标准），从 Plan 提取实施范围。
2. **逐条映射**：每条 AC 找到对应实现位置（文件:行号）。
3. **三类判定**：

   | 判定 | 含义 | 级别 |
   |------|------|------|
   | `missing` | AC 未实现或实现不完整 | blocker |
   | `drifted` | 实现与 AC 语义不一致（字段、状态、分支、文案） | blocker |
   | `extra` | 实现了需求中不存在的功能 | major |

4. **交叉核对 test_cases**：AC 无所属用例时标记 `uncovered`（major）。
5. **无需求文档时**：整体标 `not_applicable`，只做「改动与描述是否自洽」的粗检，不得判通过。

## 输出

```json
{
  "status": "passed | failed | not_applicable",
  "ac_table": [
    { "ac_id": "AC-01", "expected": "", "impl": "file:line | 无", "verdict": "ok | missing | drifted | uncovered", "note": "" }
  ],
  "extras": [{ "file": "", "line": 0, "description": "" }],
  "findings": []
}
```

## 完成标准

1. 需求文档存在时，每条 AC 都有判定，无遗漏。
2. `missing` / `drifted` 必须给出实现位置或明确「未找到」。
3. `extra` 必须说明为何超出需求范围。
4. 输出 findings 的级别与主 Skill 分级一致。

## 错误处理

- 需求文档无 AC：从功能描述反推 AC 并标注「反推」，同时提示补 AC。
- 需求与 Plan 冲突：以需求为准，冲突记入 findings。
- 需求本身模糊：列为待确认，不擅自解释。

## 版本

- v1.0：初始版本
