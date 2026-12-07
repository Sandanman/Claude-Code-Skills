# Task Generator 原子 Skill

## 1. 核心定位

读取意图、匹配结果和主 Skill 定义，按执行路径生成任务计划。**所有任务都必须生成任务记录**：Fast Path 生成精简记录（lite），Durable Path 生成可恢复状态和完整 DAG（full）。任务记录统一写入 `docs/lijianxin/tasks/current/task_{task_id}.md`。

## 2. 路径规则

### Fast Path

必须同时满足：单主 Skill、无原子依赖、无并行要求、低风险、无确认和恢复需求。

**仍必须创建任务记录**（精简版）：

```yaml
task_id: YYYYMMDD-NNN
task_path: docs/lijianxin/tasks/current/task_{task_id}.md
route_mode: fast
persisted: true
record_level: lite          # lite | full
execution_mode: serial_by_default
selected_skill: skill-name
validation_level: L0
```

精简记录包含：任务 ID、创建时间、原始意图、匹配关键词与匹配分数、选中的主 Skill、执行路径、校验级别、最终状态、结果摘要。

**不包含**：依赖 DAG、并行层、完整原子清单、共享上下文正文——这些只在升级为 Durable Path 时补写。

发现任意依赖、第二个 Skill、确认节点、跨步骤上下文或高风险副作用时，返回 `upgrade_required: true`，由上层转换为 Durable Path，并在**同一 `task_id`、同一文件**上把精简记录升级为完整记录，不得新建文件或另起序号。

### Durable Path

执行依赖图检查、循环检测、稳定拓扑排序、计划层识别和任务状态创建，生成 `record_level: full` 的完整记录。

## 3. 生成流程

```python
def generate_task(intent, matched_skill, atomic_skills_list, route_mode="durable"):
    if route_mode == "fast":
        if atomic_skills_list or matched_skill.get("requires_confirmation"):
            return {"upgrade_required": True, "reason": "任务存在依赖或确认节点"}
        task_id = generate_task_id()
        task_path = f"docs/lijianxin/tasks/current/task_{task_id}.md"
        create_task_lite_file(
            task_id=task_id,
            task_path=task_path,
            intent=intent,
            matched_skill=matched_skill,
        )
        return {
            "route_mode": "fast",
            "persisted": True,
            "record_level": "lite",
            "task_id": task_id,
            "task_path": task_path,
            "execution_mode": "serial_by_default",
            "selected_skill": matched_skill["name"],
            "validation_level": "L0",
        }

    graph, in_degree, dag_error = build_dependency_graph(atomic_skills_list)
    if dag_error:
        return {"error": dag_error}

    sorted_skills = topological_sort(graph, in_degree)
    if not sorted_skills:
        return {"error": "循环依赖"}

    parallel_layers = identify_parallel_layers(sorted_skills, graph)
    task_id = generate_task_id()  # 格式 YYYYMMDD-NNN，见下方“任务 ID 规则”
    task_path = f"docs/lijianxin/tasks/current/task_{task_id}.md"
    task_skill_md = create_task_skill_file(
        task_id=task_id,
        task_path=task_path,
        route_mode="durable",
        intent=intent,
        matched_skill=matched_skill,
        parallel_layers=parallel_layers,
        execution_mode="serial_by_default",
        validation_level="L1",
    )

    return {
        "route_mode": "durable",
        "task_id": task_id,
        "task_path": task_path,
        "task_skill_md": task_skill_md,
        "parallel_layers": parallel_layers,
        "execution_mode": "serial_by_default",
        "validation_level": "L1",
    }
```

### 任务 ID 规则

- 格式：`YYYYMMDD-NNN`，文件名为 `task_{任务ID}.md`，如 `task_20261118-001.md`、`task_20261118-002`、`task_20261119-001`。
- NNN 为当日三位递增序号：扫描 `docs/lijianxin/tasks/current/` 与 `docs/lijianxin/tasks/history/YYYY-MM/` 中当日已有的 `task_YYYYMMDD-*.md`，取最大序号加 1；当日无任务时为 `001`；次日从 `001` 重新开始。
- 创建时若目标文件已存在，序号再加 1 重试，不得覆盖已有文件。
- 旧格式（`task_skill.md`、`task_skill_{任务ID}.md`、`YYYYMMDDHHMMSS_随机6位数字`）仅用于兼容读取，不再生成。

## 4. 完成标准

- **所有任务（含 Fast Path）均生成任务记录**，路径为 `docs/lijianxin/tasks/current/task_{task_id}.md`。
- Fast Path 记录为精简版（`record_level: lite`），不含 DAG 与并行层；升级时在同一文件上补全，不新建文件。
- 能识别需要升级为 Durable Path 的条件。
- Durable Path 正确检查缺失依赖和循环依赖。
- 拓扑顺序稳定，计划层仅表示可计划并行，不代表实际并发。
- 新 Durable 任务使用带任务 ID 的状态路径，不覆盖已有文件。
- 生成的任务文件包含路由模式、风险级别、校验级别、执行模式和恢复信息。
- 任务状态可被 `execution-controller` 读取和恢复。
