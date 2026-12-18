# 任务基础信息
任务ID：{自动生成，格式：YYYYMMDD-NNN，当日三位递增序号}
用户意图：{用户原始请求}
最终目标：{本次要达成的目标}
归属主skill：{所选主skill名称}
创建时间：{YYYY-MM-DD HH:MM:SS}
记录级别：lite
执行路径：fast
风险等级：low
校验级别：L0
执行模式：serial_by_default
当前状态：待执行/执行中/已完成/失败
升级原因：无 / {从 fast 升级到 durable 的原因}
归档路径：未归档（终态后自动更新为 docs/lijianxin/tasks/history/YYYY-MM/）

# 匹配信息
匹配关键词：{matched_keywords}
匹配分数：{match_score}
选择理由：{selection_reason}

# 执行日志（实时更新）
{YYYY-MM-DD HH:MM:SS}：任务创建，执行路径 fast
{YYYY-MM-DD HH:MM:SS}：开始执行 {主skill名称}
{YYYY-MM-DD HH:MM:SS}：{主skill名称}执行成功/失败
{YYYY-MM-DD HH:MM:SS}：{升级为 durable，原因：…}（如有）

# 最终结果
结果内容：{结果摘要}
是否符合目标：{是/否/部分}
校验结果：{passed/failed/partial}
失败原因：{无则填「无」}

# 升级说明（仅升级时填写）
升级时间：{YYYY-MM-DD HH:MM:SS}
升级原因：{具体原因}
补全内容：依赖 DAG / 原子skill清单 / 共享上下文 / 错误日志 / Harness 探索（按实际填写）
说明：若因缺失能力触发 Harness 探索，Fast Path 必须升级为 Durable Path，并在同一任务文件补全“Harness 探索”区块。

# 归档说明
归档时间：{终态后自动填写}
归档路径：{docs/lijianxin/tasks/history/YYYY-MM/task_{任务ID}.md}
