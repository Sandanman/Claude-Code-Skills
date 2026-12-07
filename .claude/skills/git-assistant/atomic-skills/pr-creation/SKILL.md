---
name: pr-creation
description: 创建 Pull Request、生成描述、读取 Required Check 状态并判定是否允许合入；检测绕过 PR 的主干直推。
---

# PR Creation 原子 Skill

## 职责

把「代码可合入标准」从人的判断变成机器的判断。负责：

1. 前置校验（分支不是主干、提交已推送、关联 AC 与 task 已存在）
2. 生成 PR 标题与描述（关联 AC-ID、task ID、验证结果）
3. 创建 PR
4. 读取 Required Check 实时状态
5. 输出合入判定（allow / block）与阻塞原因
6. 检测绕过 PR 的主干直推

不负责合并本身：`merge` 属于高风险操作，必须由用户在状态为 `allow` 后显式确认。

## 输入

```yaml
head: string                  # 源分支，必填
base: string                  # 目标分支，默认 main/master
title: string | null
body: string | null
related:
  task_id: string | null
  ac_ids: [string]
  test_result_path: string | null
platform: github | gitlab | other
required_checks: [string]     # 默认 unit / integration / e2e / build（以项目实际为准）
draft: boolean                # 默认 false
```

## 输出

```yaml
status: passed | partial | failed | blocked
pr:
  number: int | null
  url: string | null
  title: string
  base: string
  head: string
checks:
  required: [string]
  result:
    - name: string
      status: queued | in_progress | success | failure | neutral | skipped
      url: string | null
  all_green: boolean
merge_decision:
  allow: boolean
  reason: string
  blocking_checks: [string]
violations:
  - type: direct_push | missing_check | bypass_detected
    detail: string
commands: []
requires_confirmation: boolean   # merge 前必须为 true
```

## 执行流程

### 1. 前置校验

```text
git branch --show-current
git status --porcelain
git rev-parse --abbrev-ref @{upstream}
git log origin/<base>..<head> --oneline
```

| 校验项 | 不通过时的处理 |
|--------|----------------|
| 当前分支不是主干 | 在主干上时**拒绝创建 PR**，提示先建分支 |
| 工作区干净 | 有未提交改动时停止，不得代替用户提交 |
| 提交已推送 | 未推送时提示先 push，不自动强推 |
| 与 base 有差异 | 无差异时报告「空 PR」并停止 |
| 关联项存在 | 缺 task_id / ac_ids 时标记 `partial`，在描述中写明「未关联」 |

### 2. 生成描述

描述必须包含以下段落，缺项时明确标「无」：

```markdown
## 变更概述
{2–3 句，说明本次改动解决的问题}

## 关联
- Task: {task_id 或「无」}
- AC: {AC-ID 列表或「无」}

## 验证
- 测试命令: {command}
- 结果: {passed}/{total}
- 日志: {raw_log_path}
- AI Review: {结论或「未执行」}

## 风险与回退
{影响面、回退方式}
```

### 3. 创建 PR

```bash
gh pr create --base <base> --head <head> --title "<title>" --body-file <body_file>
# 或
glab mr create --target-branch <base> --source-branch <head> ...
```

命令参数必须**参数化传入**，不得把用户输入拼接进 shell 字符串。

### 4. 读取 Required Check

```bash
gh pr checks <number> --json name,state,link
gh pr view <number> --json mergeable,mergeStateStatus,reviewDecision
```

- Required Check 全部 `success` → `all_green: true`。
- 任一 `failure` / `queued` / `in_progress` → `all_green: false`。
- `skipped` / `neutral` 只有在项目显式声明允许时才算通过，否则视为未通过。

### 5. 合入判定

| 条件 | merge_decision |
|------|----------------|
| 存在失败 / 未完成的 Required Check | `allow: false`，`blocking_checks` 列出 |
| 存在未处理的阻断级 Review finding | `allow: false` |
| `all_green: true` 且无阻断 finding | `allow: true`，且 `requires_confirmation: true` |

**硬约束**：`allow: false` 时不得执行任何合并命令；不得用 `--admin`、`--force`、临时关闭 branch protection 等方式绕过。

### 6. 直推检测

对 base 分支执行：

```bash
git log origin/<base> --first-parent --pretty=%H -n 50
```

- 存在未经过 PR 的提交（无关联 PR 号）→ 输出 `violations: direct_push`，列出提交 hash 与作者。
- 输出仅作报告，不自动回滚。

### 7. 生成保护配置模板

当项目未配置 Required Check 时，输出配置模板（不自动应用）：

```yaml
# GitHub branch protection 要点
required_status_checks:
  strict: true
  contexts: [unit, integration, e2e, build]
enforce_admins: true        # 关键：管理员同样受限
required_pull_request_reviews:
  required_approving_review_count: 1
allow_force_pushes: false
allow_deletions: false
```

`enforce_admins: true` 是必填项——否则管理员可绕过，门禁形同虚设。

## 完成标准

1. 前置校验全部执行，结果已记录。
2. PR 已创建，`url` 可访问；或明确说明未创建的原因。
3. 描述包含变更概述 / 关联 / 验证 / 风险四段。
4. Required Check 状态已读取并逐项列出。
5. `merge_decision` 明确给出 `allow` 与原因；`allow: false` 时列出 `blocking_checks`。
6. 已执行直推检测并输出结果（无违规时写「无」）。
7. 合并动作前 `requires_confirmation: true`。
8. 不存在绕过门禁的命令。

## 错误处理

- **平台 CLI 未安装 / 未登录**：报告缺失，输出应执行的命令供用户手动运行，不尝试其他绕过方式。
- **无权限创建 PR**：报告权限不足，停止，不得改用直推。
- **Required Check 为「无配置」**：标记 `partial`，输出保护配置模板并提示风险。
- **PR 已存在**：读取现有 PR 状态，不重复创建；补充描述前先确认。
- **检查长期 `queued`**：超过设定阈值时报告等待超时，保持 `allow: false`。

## 注意事项

- 合并是高风险、不可逆操作，必须用户显式确认。
- 不得因为「急着上线」而跳过 Required Check；这不是效率问题，是 L3 的一票否决项。
- 直推检测是**事后审计**，替代不了分支保护；两者都要有。
- 报告只来自本次真实命令输出，不虚构 check 状态。

## 版本

- v1.0：初始版本，覆盖 PR 创建、Required Check 读取、合入判定、直推检测与保护配置模板
