---
name: stack-conformance
description: 对照项目语言、框架、目录与编码规范，检查改动是否符合项目约定与既有分层结构。
---

# Stack Conformance 原子 Skill

## 职责

回答一个问题：**这批改动是不是按项目自己的规矩写的。**

## 输入

- `code-collection` 输出的 `diff`、`references.code_style`、`references.configs`
- 技术栈信息（前端 / 服务端 / 共享）

## 检查项

| 类别 | 检查内容 | 级别 |
|------|---------|------|
| 语言与语法风格 | 缩进、引号、分号、import 顺序、`var` 使用 | major |
| 命名 | 组件 PascalCase、变量 camelCase、常量 UPPER_SNAKE_CASE | minor |
| 框架约定 | Vue 用 `<script setup>` 且样式 `scoped`；React 用 Hooks 与函数组件；服务端按数据模块分层不横切 | major |
| 目录与分层 | 文件落在正确目录（views / components / api / services / data） | major |
| 依赖使用 | 未引入项目未使用的库；未重复实现已有工具函数 | major |
| 错误处理 | async/await 有 try-catch；无裸 await | major |
| 资源清理 | 定时器 / 监听在卸载时清理 | major |
| 安全红线 | 硬编码密钥 / token、`v-html` 未净化、SQL 拼接 | blocker |

## 执行

1. 读取 `CODE_STYLE.md`；不存在时使用通用规范并在输出中标注「无项目规范」。
2. 逐文件比对 diff 中的新增行，命中检查项时记录。
3. 同一规则多处违反时合并为一条，列出全部位置。
4. 输出 findings（文件、行号、规则、实际、期望）。

## 输出

```json
{
  "status": "passed | failed | warning",
  "standards_source": "CODE_STYLE.md | general",
  "findings": [
    { "id": "CR-S01", "severity": "major", "rule": "async_try_catch", "file": "", "line": 0, "actual": "", "expected": "" }
  ]
}
```

## 完成标准

1. 已明确规范来源（项目规范或通用规范）。
2. 所有新增行都与规则比对过，未抽样。
3. findings 含文件与行号，可直接定位。
4. 安全类问题一律 `blocker`。

## 错误处理

- 无 `CODE_STYLE.md`：标 `standards_source: general`，整体最多 `warning`。
- 技术栈无法识别：跳过框架专有项并说明，不猜测。
- 规则与代码冲突且规则明显过时：列为 `info` 并提示更新规范。

## 版本

- v1.0：初始版本
