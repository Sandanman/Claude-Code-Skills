---
name: code-collection
description: 确定 Review 范围并收集改动、需求文档、AC 清单、Plan 与代码规范，输出统一上下文。
---

# Code Collection 原子 Skill

## 职责

为后续三项检查准备同一份上下文，避免各自重复读取或读到不一致的版本。

## 输入

```yaml
scope:
  type: diff | staged | pr | commit_range
  ref: string | null        # PR 号 / commit range，如 "a1b2c3..d4e5f6"
project_root: string
```

## 执行

1. **确定范围**：默认 `diff`（工作区）或 `staged`；指定 PR/commits 时用该范围。
2. **收集改动**：
   ```bash
   git diff --stat <scope>
   git diff <scope> --unified=3
   git diff --numstat <scope>
   ```
3. **识别层级**：按路径判定改动属于 `frontend` / `server` / `shared`。
4. **读取参照物**（存在才读，缺失记 `无`）：
   - 需求：`requirements*.json` / `requirements*.md`
   - Plan：`docs/lijianxin/**/*plan*.md`
   - 规范：`CODE_STYLE.md` / `CODE_STYLE_PERSONAL.md`
   - 配置：`package.json`、`tsconfig.json`、ESLint/Prettier、服务端构建文件
5. **输出统一上下文**。

## 输出

```json
{
  "scope": { "type": "", "ref": "", "files": [{ "path": "", "added": 0, "removed": 0, "layer": "" }] },
  "diff": "",
  "references": {
    "requirements": "path | 无",
    "plan": "path | 无",
    "code_style": "path | 无",
    "configs": []
  },
  "commands": []
}
```

## 完成标准

1. 范围已确定，`files` 与 `git diff --numstat` 一致。
2. 每个文件已标注 `layer`。
3. 参照物缺失时明确写 `无`，不静默省略。
4. 无改动时返回 `failed` 并说明「空范围」。

## 错误处理

- 非 Git 仓库：报告并停止。
- PR 号无效：报告，提示核对。
- 改动超过 500 个文件：返回 `partial`，提示分批审查。

## 版本

- v1.0：初始版本
