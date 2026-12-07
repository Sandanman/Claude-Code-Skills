---
name: static-check
description: 实际执行语法检查、类型检查与构建命令，采集真实输出并判定是否存在编译级错误。
---

# Static Check 原子 Skill

## 职责

回答一个问题：**这批代码到底能不能编译通过。**

必须实际执行命令，**不得凭代码阅读推断**。

## 输入

- `code-collection` 输出的改动文件与项目配置
- 技术栈（决定执行哪些命令）

## 命令选择

按项目实际脚本执行，找不到脚本时按下列默认顺序探测：

| 层级 | 命令候选 |
|------|---------|
| 前端语法 | `npm run lint` / `npx eslint <files>` |
| 前端类型 | `npm run type-check` / `npx tsc --noEmit` |
| 前端构建 | `npm run build` |
| 服务端 | `mvn -q compile` / `gradle compileJava` / `go build ./...` / `python -m compileall` / `npm run build` |
| 测试 | 交由 `test-generator` / `test-runner` 执行，本 Skill 只记录结果 |

只执行项目**已配置**的命令，不新增依赖、不改配置来「让检查跑起来」。

## 执行

1. 识别改动文件所属层级。
2. 选择并执行对应命令，捕获 stdout / stderr / 退出码。
3. 解析输出，定位到 文件:行号:错误码。
4. 完整日志落盘：`docs/lijianxin/code-review/<时间戳>-static.log`。
5. 判定：
   - 任一命令退出码非 0 且含 error → `failed`，全部 error 转成 `blocker` 级 finding。
   - 只有 warning → `warning`，转 `minor`。
   - 命令不可用 → `not_run`，不是通过。

## 输出

```json
{
  "status": "passed | failed | warning | not_run",
  "commands": [
    { "command": "", "exit_code": 0, "errors": 0, "warnings": 0, "log_path": "" }
  ],
  "findings": [
    { "id": "CR-T01", "severity": "blocker", "file": "", "line": 0, "code": "TS2339", "message": "" }
  ]
}
```

## 完成标准

1. 每个改动文件所属层级的命令都已尝试执行。
2. 退出码、错误数、日志路径已记录。
3. 所有 error 都转为 blocker finding 并带位置。
4. 命令不可用时标 `not_run` 并说明原因，不判通过。

## 错误处理

- 命令不存在：`not_run`，提示补 CI 与脚本。
- 超时：记录超时并标 `not_run`，不假装通过。
- 日志过大：只落盘完整版，报告里摘要前 50 条。
- 编译通过但运行时报错：属于 `test-generator` 职责，在此标注交接。

## 版本

- v1.0：初始版本
