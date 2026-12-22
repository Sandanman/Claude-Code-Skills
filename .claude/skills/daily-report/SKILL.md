---
name: daily-report
description: 生成并维护桌面月度日报、周报、月报（~/Desktop/日报/YYYY年MM月.md）。默认整理今日工作，也支持按指定日期补写；会汇总本机其他终端当天的工作，并兼容迁移旧版 .txt 日报。
version: 1.7
context: fork
match_keywords:
  - 日报
  - 周报
  - 月报
  - 工作总结
  - 补写日报
  - 指定日期日报
  - 桌面周报
  - 桌面月报
layer: reporting
upstream_dependencies: []
status: 启用
---

# Daily Report 主 Skill（桌面月度日报 / 周报 / 月报生成器）

> 把某一天的实际工作整理成 Markdown 日报，按月写入 `~/Desktop/日报/YYYY年MM月.md`；日报按周分组，每周附周报，月末附月报。默认今日，可指定日期；同日重复执行只追加不重复的内容；多个终端可同时读取和写入。

## 运行方式（context: fork）

本 Skill 以 `context: fork` 在独立 subagent 中运行，不继承主会话历史，避免每次调用都重复读取长会话缓存；只把摘要回传主会话。

- fork 后**看不到当前会话**，因此「内容来源」中优先级 2（当前会话已完成的实际工作）不再自动可用；需要时由调用方通过 `items` 参数传入，或依赖来源 3/4/5（git、任务归档、会话扫描，其中会话扫描已覆盖当前会话记录）。
- 调用方传入的 `items`、`date`、`scope` 必须写进 fork 的任务描述里，fork 内不得假设已知上文。

## 按需加载（先看这张表，不要一次读完所有文件）

| 文件 | 什么时候读 |
| --- | --- |
| `references/format.md` | 需要写入或校验日报结构时（`scope=day` 必读） |
| `references/weeks.md` | 需要判定周归属、生成周报标题、处理跨月周时 |
| `references/summary.md` | `scope=week/month`，或本次有新增条目需要重写周报/月报时 |
| `references/write.md` | 本次会改动文件时（写入、去重、加锁、迁移） |
| `references/prewarm.md` | 仅在用户要求配置索引预热时 |
| `references/history.md` | 仅在需要核对版本变更时 |

`scope=month` 且只刷新月报时，只读 `format.md` + `summary.md` + `write.md`，不读 `weeks.md`。

## 触发与边界

| 场景 | 处理 |
| --- | --- |
| “输出今日日报”“生成日报”“工作总结” | 本 Skill，日期为今天 |
| “输出 11 月 15 日日报”“补写昨天的日报” | 本 Skill，日期为指定日期 |
| “生成本周周报”“输出桌面周报”“刷新第 3 周周报” | 本 Skill，`scope=week` |
| “生成本月月报”“输出 10 月月报” | 本 Skill，`scope=month` |
| “迭代计划”“每日计划”“进度追踪”“超期预警”，以及 `project-planner` 的周目标完成率类周报 | 不属于本 Skill，走 `project-planner` |

本 Skill 的周报、月报是对桌面日报文件内容的归纳，只总结“已经做了什么”，不做排程、估算、进度和预警。`project-planner` 的当日排程文件可作为可选参考来源，但不是依赖。

## 输入

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `scope` | 否 | `day`（默认）：整理日报并联动刷新周报、月报；`week`：只依据已有日报生成/刷新 `date` 所在周的周报并联动月报；`month`：只刷新 `date` 所在月的月报 |
| `date` | 否 | 目标日期，默认今天。接受 `YYYYMMDD`、`YYYY-MM-DD`、`MM月DD日`（年份取今年）、`今天`/`昨天`/`前天`。仅支持单个日期；多天请分次执行 |
| `items` | 否 | 用户直接给出的条目（项目名 + 内容）。给出时优先使用 |
| `project` | 否 | 条目所属项目名；未给出时按 `references/summary.md` 的分组规则判定 |

### 日期校验

- 日期必须是真实存在的日历日期；无法解析时返回 `failed` 并询问，不猜测。
- 晚于今天的日期拒绝写入，返回 `failed`（不为未来写日报）。
- 目标月份文件由**目标日期所在周的归属月份**（该周周一所在月份）决定，与执行当天无关；跨月补写只改动归属月份文件。目标日期落在归属月份次月的文件里时（跨月周的下月部分），它在本月文件中只以跨月同步区形式出现，不重复写入。

## 内容来源

按下表确定条目，优先级从上到下，**不得臆造没有依据的工作内容**：

| 优先级 | 来源 | 适用 |
| --- | --- | --- |
| 1 | 用户在请求中直接给出的条目 | 任意日期 |
| 2 | 当前会话中已完成的实际工作 | 仅目标日期为今天 |
| 3 | 相关 git 仓库在目标日期由当前用户产生的提交 | 任意日期 |
| 4 | `docs/lijianxin/tasks/history/YYYY-MM/` 中该日期归档的任务摘要 | 任意日期 |
| 5 | 本机其他终端（其他 Claude Code 会话）当天的工作，见下文「其他终端会话」 | 任意日期（会话记录仍保留时） |

- 同时有多个来源时合并后统一去重。
- 目标日期为**工作日**（周一至周五）且所有来源都没有可用内容时，不臆造内容，在该日期段落写入 `**【无记录】**` 分组，条目为 `1. 无记录`，并在输出摘要中提示用户确认是否为请假或其他原因；用户确认后把原因追加为 `1. 无记录（请假）` 之类，未确认前不改动。状态为 `passed`。
- 目标日期为**非工作日**（周六、周日）且所有来源都没有可用内容时，不创建该日期段落、不改动文件，状态为 `passed`，摘要中说明“非工作日无内容，已跳过”。
- 提交信息、任务摘要需要改写成“做了什么”的一句话，不照搬 hash 或任务 ID。
- 输出摘要中必须列出本次条目及来源，便于用户核对。

### 批量取证（来源 3，必须批量执行）

**不要按条目重复跑 `git log`。** 一次任务涉及多个仓库时，先汇总仓库、再去重、再每个仓库执行一次：

```bash
D="YYYY-MM-DD"; AUTHOR="$(git config user.name)"
for repo in $REPOS; do
  git -C "$repo" log --author="$AUTHOR" \
    --since="$D 00:00:00" --until="$D 23:59:59" \
    --pretty='%h %ad %s' --date=format:'%H:%M'
done
```

- `REPOS` = 来源 5 的所有 `cwd` 分别 `git rev-parse --show-toplevel` 去重后的集合，加上当前仓库。
- 仓库数为 N 时，`git log` 只执行 N 次；不随条目数增长。
- 扫描脚本的 `groups[].repo` 已给出每个分组的仓库根，可直接用它构造 `REPOS`，无需再逐条解析。

### 其他终端会话（来源 5）

目的：日报要覆盖“今天所有终端做了什么”，而不只是当前终端。

1. **发现与提取**：直接调用本 Skill 自带的扫描脚本，一次拿到目标日期的全部用户请求与分组，**不要手工遍历会话文件**：

   ```bash
   # 脚本与本 SKILL.md 同目录；优先项目内安装，回退本地安装
   SCRIPT="$(dirname "$0")/scan_sessions.py"
   [ -f "$SCRIPT" ] || SCRIPT=".claude/skills/daily-report/scan_sessions.py"
   [ -f "$SCRIPT" ] || SCRIPT="$HOME/.claude/skills-local/daily-report/scan_sessions.py"
   [ -f "$SCRIPT" ] || SCRIPT="$HOME/.claude/skills/daily-report/scan_sessions.py"
   /usr/bin/python3 -I "$SCRIPT" --date YYYY-MM-DD --min-chars 4 --groups-only
   ```

   默认带 `--groups-only`：只输出 `groups[]`，不再输出重复的扁平 `items[]`，输出体积约减半；仅在需要交叉核对时才去掉该参数。

   输出 JSON：
   - `date`：查询日期。
   - `groups[]`：**已按仓库聚合**，字段 `key`（仓库名，无法解析时为目录名）、`kind`（`repo` / `dir`）、`cwd`、`repo`（仓库根，可能为空）、`count`、`first_time`、`last_time`、`items[]`（字段 `time`/`cwd`/`session`/`text`）。**直接采用该分组，不要重新归组**。
   - `items[]`：扁平的全量列表，用于交叉核对；仅在未加 `--groups-only` 时输出。
   - `stats`：本次扫描统计（含 `items_total`），可写进摘要便于核对。

   脚本参数：
   - `--min-chars 4`：过滤掉过短的噪声请求（如单词“日报”）。默认 0 表示不过滤；调大前先确认不会误删真实工作。
   - `--max-text 300`（默认）：单条文本截断长度，`0` 表示不截断。
   - `--rebuild` 强制重建索引；`--no-index` 不读不写索引（仅排错用）。

   脚本内置的性能规则，执行时**不要绕过**：
   - **严格 mtime 预筛**：只遍历 mtime 不早于目标日期 00:00（本地时区）的会话文件，其余文件不打开。
   - **增量索引** `~/Desktop/日报/.cache/session-index.json`：按文件记录已解析字节位置与各本地日期的字节区间；同日重跑只读区间，仅追加时只解析新增字节，文件截断或改写（前缀或尾部指纹变化）时自动全量重扫，索引损坏自动重建，写不进去则降级为全量扫描。
   - **只读**：只读本机当前用户自己的会话记录，不改动会话文件；索引只存日期与字节区间，不存请求正文。

   脚本不可用时才退回手工方式：先 `find ~/.claude/projects -maxdepth 2 -name '*.jsonl' -newermt "$D 00:00:00"` 取文件列表，**只解析这些文件**，再按记录内 `timestamp`（UTC）换算本地时区过滤；不要遍历全部会话文件。

2. **提取口径**：只取 `type=user` 的纯文本请求（`content` 为数组时取 `text` 片段），跳过以 `<` 开头的系统注入内容和 Skill 展开文本（`Base directory for this skill...`）。记录里的 `timestamp` 为 UTC，必须换算成本地时区后再按目标日期过滤，跨午夜的请求按本地日期归属。以上由脚本完成。
3. **取证**：请求只是线索，不是结论。每条必须有至少一项可核实证据才能写入：
   - 该分组仓库当天由当前用户提交的 commit；
   - 当天生成或修改的产出文件（如桌面文档）；
   - 其他可直接核对的结果。
4. **状态类表述必须核实**：写“已推送”“已合并”“已发布”等状态前，用 `git status -sb`、`git ls-remote` 等核对；无法核实或核实结果相反时，写“本地合并（尚未推送）”之类的实际状态，或省略该状态。
5. **无证据的请求不写入**：只有请求、没有任何证据的内容（含只是提问、方案讨论、被中断的请求）不写入日报，在输出摘要中列为“未采纳”，让用户决定是否补充。
6. **归属**：优先使用 `groups[].key`；非项目内容取工作目录名，并在输出摘要中说明，方便用户改名。
7. **隐私**：只读取本机当前用户自己的会话记录；日报条目只写一句话概括，不照搬请求原文、接口返回、token、密钥或长 JSON。

## 执行流程

```text
1. 解析日期与范围  → 默认今天、scope=day；校验日期合法且不晚于今天
2. 收集内容        → scope=day：按“内容来源”优先级取条目（其他终端会话用 scan_sessions.py 一次取齐并直接采用 groups[]；提交按仓库批量取）
                     工作日无依据则写入“无记录”，非工作日无依据则跳过；scope=week/month：跳过，直接读已有日报
3. 归属与分组      → 采用 groups[].key，或按 summary.md 的分组规则判定
4. 区间读取        → 用 report_edit.py read 只读需要的区间，不整份读取月度文件：
                     日报读 --scope day；更新周报读 --scope week-report；
                     周五（或 scope=week）读 --scope week 整周；更新月报读 --scope month-weeklies
5. 去重与合并      → 由 report_edit.py apply 在锁内完成：传入当天新增条目（groups）、可选周报/月报表行，
                     脚本读取全文、去重、按区间插入或替换、临时文件原子替换并显式释放锁
6. 生成周报月报    → 每日新增条目同步更新该周周报（把当天内容合并追加进对应分组要点）；
                     周五时按整周日期段落整体总结重写周报，并读该月各周周报重写月报；scope=week/month 强制重写
7. 跨月同步        → 目标日期位于跨月周时，写完归属月份文件后运行 report_edit.py sync-cross，
                     只读取归属文件该跨月周的日期段落并把属于次月的部分同步到次月文件首部（不读整月）
8. 结构校验        → 运行 validate_report.py，`status` 必须为 `passed`；有 error 时按提示修复后重跑
9. 校验与输出      → 读回校验并输出新增、跳过、未采纳及来源，附周报、月报正文与字数
```

**第 8 步不可省略**：只要有写入（含新建月份文件、仅刷新周报/月报），就必须跑一次结构校验。

```bash
/usr/bin/python3 -I .claude/skills/daily-report/validate_report.py \
  --file "$HOME/Desktop/日报/YYYY年MM月.md"
```

- 退出码 0 = `passed`，可继续第 9 步。
- 退出码 1 = 存在 error，必须先修复再重跑；不得跳过校验直接报告完成。
- `warnings` 不阻塞，但需在输出摘要中列出。
- 校验失败且无法自动修复时，返回 `partial` 并保留已写入内容与失败项。

路由：默认 `fast`（L0 校验）；内容来源不足需向用户确认、其他终端会话证据相互矛盾、拿不到锁需重试或恢复时升级为 `durable`。`scope=week/month` 目标周/月没有日报时返回 `partial` 并说明，不生成空周报/月报。

## 状态

- `passed`：日期合法，条目已写入或确认无新增，周报月报已按规则刷新或确认无需刷新，读回校验通过，锁已释放。
- `partial`：拿不到锁未写入，或 `scope=week/month` 的目标周/月无日报，或跨月同步所需的上月文件缺失。
- `failed`：日期无法解析或晚于今天，写入失败或读回校验失败。
- `cancelled`：用户取消，不改动文件。

## 完成标准

1. 目标日期合法，月份文件路径由目标日期决定（细则见 `weeks.md`）。
2. 结构与 `format.md` 一致：`#` 月标题、`##` 周标题、`### YYYYMMDD 周*` 日期标题，星期正确、周内升序不重复；跨月周的日期段落与周报都在周一所在月份的文件中。
3. 条目均有依据并已列出来源；其他终端会话已扫描，其条目均有可核实证据，状态类表述已核实，无证据的请求已列为“未采纳”；工作日确无内容已写入 `**【无记录】**` 并提示确认原因，非工作日无内容未创建日期段落。
4. 同日条目无重复；每个分组有 `**【分组键】**` 标题，条目不带项目名前缀；未改动写入范围之外的内容（新建月份文件的跨月同步区除外）。
5. 每个有日报的周紧随其后有周报表格，月报位于文件末尾；分组齐全，字数与来源符合 `summary.md`，`**【无记录】**` 未进入表格，`|` 已转义，`---` 位置符合 `format.md`。
6. 写入经加锁、重读、临时文件原子替换，锁目录已显式清理（`ls -a` 确认无 `.lock` 残留）；写入由 `report_edit.py apply` 一次完成，模型未整份读取月度文件。
7. 读回校验通过：非空、结构完整、序号连续；由 `.txt` 迁移时原有条目无丢失且原 `.txt` 未被改动。
8. 新建月份文件且该月 1 日不是周一时，文件最前部有跨月同步区，内容与上月文件同周日期段落一致、不含周报；本月自有周块序号从第 2 周开始。
9. `validate_report.py` 校验结果为 `passed`（0 error）；存在 warning 时已在输出摘要中列出。
10. 有新增条目时该周周报已同步更新；周五时周报已按整周整体重写，月报已按该月周报更新（跨月周同时处理两份月报）。

## 文件系统位置

- 主 Skill 路径：`.claude/skills/daily-report/SKILL.md`
- 参考文档：`.claude/skills/daily-report/references/`（format / weeks / summary / write / prewarm / history）
- 会话扫描脚本：`.claude/skills/daily-report/scan_sessions.py`（来源 5 用，纯只读）；本地安装时位于 `~/.claude/skills-local/daily-report/`，两处内容必须保持一致
- 周块定位脚本：`.claude/skills/daily-report/locate_week.py`（只读，按日期返回行区间；日常读写由 `report_edit.py` 覆盖）
- 读写脚本：`.claude/skills/daily-report/report_edit.py`（`read` 区间读取 / `apply` 加锁原子写入 / `sync-cross` 跨月同步）
- 结构校验脚本：`.claude/skills/daily-report/validate_report.py`（只读，退出码 0 表示通过；写入后必跑）
- 本地安装目录（同步目标）：`~/.claude/skills-local/daily-report/`
- 扫描索引（缓存，可随时删除后自动重建）：`~/Desktop/日报/.cache/session-index.json`
- 输出文件：`~/Desktop/日报/YYYY年MM月.md`
- 旧版文件（仅迁移时读取，不再写入）：`~/Desktop/日报/YYYY年MM月.txt`
- 锁目录：`~/Desktop/日报/.lock`
- 可选参考：`docs/lijianxin/project-planner/`、`docs/lijianxin/tasks/history/`
- 其他终端会话记录（只读）：`~/.claude/projects/*/*.jsonl`

## 修改本 Skill 后的同步约定

本 Skill 在项目内维护（`.claude/skills/daily-report/`），本机另有一份本地安装副本 `~/.claude/skills-local/daily-report/` 供日常使用。**每次修改本 Skill 的任意文件（`SKILL.md`、`references/`、`*.py`）后，必须立即把整份目录同步到本地安装副本，再报告完成**；不得只改一处就结束。约定对本 Skill 自身的任何改动都生效，包括只改一个字符。

```bash
cd <项目根>
rsync -a --delete \
  --exclude '__pycache__' --exclude '.DS_Store' \
  .claude/skills/daily-report/ \
  "$HOME/.claude/skills-local/daily-report/"

# 核对两处一致：dry-run 无输出即一致
rsync -an --delete \
  --exclude '__pycache__' --exclude '.DS_Store' \
  .claude/skills/daily-report/ \
  "$HOME/.claude/skills-local/daily-report/"
```

- 同步方向默认「项目 → 本地安装」；若改动发生在本地安装副本（例如现场排错），改完同样反向同步回项目目录，两处始终保持一致。
- `--delete` 会删除本地安装副本中源目录已不存在的文件，执行前确认本次没有误删。
- `__pycache__` 与 `.DS_Store` 不参与同步，也不作为不一致的判定依据。
- 同步失败（权限、磁盘）时如实报告，不宣称已完成，并在输出摘要中说明两处可能不一致。
