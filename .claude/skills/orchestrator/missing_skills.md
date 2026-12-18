# 缺失技能清单（Skill 演化需求库）v2.0

## 说明
本清单记录 `harness-explorer` 在缺失能力探索中产生的记录，用于后续技能补充，不影响当前流程执行。
由 orchestrator 在触发 Harness 探索后写入；`harness-explorer` 失败或阻断时也必须记录。

## 字段说明

| 字段 | 说明 |
|------|------|
| 记录时间 | 事件实际发生时间（YYYY-MM-DD HH:MM:SS） |
| 用户意图（核心） | 用户原始需求的核心描述 |
| 缺失技能类型 | 主 skill / 原子 skill |
| 缺失位置 | 所在 DAG 节点或执行步骤 |
| 已探索路径 | 三层探索记录（L1 本地扫描 / L2 subAgent 近场 / L3 WebSearch 远场） |
| 置信度 | 探索结果置信度（0-1） |
| 停止原因 | budget_exhausted / low_confidence / destructive_risk / layers_exhausted |
| 临时替代方案 | 若存在 subAgent 临时实现或已有 skill 组合，记录在此 |
| 建议补充方式 | 基于探索经验给出的补充建议 |
| 处理状态 | 未处理 / 已处理 |

## 记录表

| 记录时间 | 用户意图（核心） | 缺失技能类型 | 缺失位置 | 已探索路径 | 置信度 | 停止原因 | 临时替代方案 | 建议补充方式 | 处理状态 |
|----------|------------------|--------------|----------|------------|--------|----------|--------------|--------------|----------|
| 2026-12-18 11:12:00 | 把 docs/lijianxin 下所有 Markdown 文档转成中文语音播报 MP3 | 主 skill: markdown-to-speech（中文语音播报） | 意图匹配 | L1 本地扫描失败（无相近 skill、pattern 库为空、doc-generator 不支持音频）→ L2 subAgent 近场成功（say/afconvert/textutil 可用，可输出 M4A；MP3 需 ffmpeg/lame） | 0.9 | 无（L2 成功） | say + afconvert 生成 M4A；MP3 需补装 ffmpeg | 新增 markdown-to-speech 主 skill；或安装 ffmpeg 后沿用 say + ffmpeg 管线 | 未处理 |
| 2026-04-08 13:30:00 | 分析项目结构和基本信息 | 主 skill: analyze_project | 意图匹配 | L1 本地扫描 | 0.2 | layers_exhausted | 无 | 新增 analyze_project 主 skill | 未处理 |
| 2026-05-21 20:00:00 | 自动生成测试用例 | 主 skill: test-generator | 意图匹配 | L1 本地扫描 | 0.8 | - | 无 | 新增 test-generator 主 skill | 已处理 |
| 2026-05-21 20:00:00 | 性能优化和基准测试 | 主 skill: performance-optimizer | 意图匹配 | L1 本地扫描 | 0.8 | - | 无 | 新增 performance-optimizer 主 skill | 已处理 |
| 2026-05-21 20:00:00 | 安全漏洞扫描 | 主 skill: security-scanner | 意图匹配 | L1 本地扫描 | 0.8 | - | 无 | 新增 security-scanner 主 skill | 已处理 |
| 2026-05-21 20:00:00 | 文档自动生成 | 主 skill: doc-generator | 意图匹配 | L1 本地扫描 | 0.8 | - | 无 | 新增 doc-generator 主 skill | 已处理 |

## 补充建议

### 新增技能（v1.2 规划）
以下技能已在 v1.2 中实现，位于 `.claude/skills/` 目录下：
- `test-generator`: 自动生成测试用例
- `performance-optimizer`: 性能优化和基准测试
- `security-scanner`: 安全漏洞扫描
- `doc-generator`: 文档自动生成
- `git-helper`: Git操作辅助
- `deploy-helper`: 部署辅助

### 待评估技能
以下技能方向待评估是否需要实现：
- `data-migration`: 数据迁移辅助
- `api-mock-generator`: API Mock生成器
- `i18n-helper`: 国际化辅助工具
- `accessibility-checker`: 无障碍访问检查

---

**版本**: 2.0
**最后更新**: 2026-12-17
