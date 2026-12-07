---
name: requirement-decomposition
description: 将原始需求分解为分层功能模块（server / frontend / shared），识别模块边界、数据实体、接口契约和依赖关系，标记可忽略的模块。在需求输入处理完成后自动执行。
---

# Requirement Decomposition 原子 Skill（v2.0）

## 概述

将 requirement-input-processor 输出的原始需求分解为独立的功能模块，先判定**分层**（服务端 / 前端 / 共享），再按层使用不同的拆分维度：

- **服务端（server）**：按**数据模块**拆分——一个核心数据实体（或实体簇）对应一个服务端模块。
- **前端（frontend）**：按**页面 / 功能模块**拆分。
- **共享（shared）**：跨端复用的类型、常量、工具。

拆出模块边界、依赖关系、数据实体与接口契约后，为后续逐个分析提供清晰清单。

## 核心能力

- 分层判定（server / frontend / shared）与服务端、前端双维度拆分
- 服务端数据实体识别（表名、主键、字段、关系）
- 接口契约抽取（method / path / operation），作为前后端依赖的锚点
- 语义聚类分析（将相关功能点归为同一模块）
- 模块边界识别与跨层依赖识别（前端 `consumes_api` ↔ 服务端 `api_endpoints`）
- 识别可忽略模块（用户指定"暂不实现"或优先级低）
- 预估模块数量和工作量

## 输入

requirement-input-processor 输出的原始需求数据（含 code_snippet_analysis 和 api_spec_analysis 时）。

## 模块分层

| layer | 拆分维度 | 典型模块类型 |
|-------|---------|-------------|
| `server` | 按数据模块（实体 + 其数据访问 + 业务规则 + 接口暴露） | `service` / `data` / `api` / `middleware` / `job` / `integration` / `model` |
| `frontend` | 按页面 / 功能模块 | `page` / `component` / `store` / `layout` / `auth` / `wizard` / `realtime` / `visualization` |
| `shared` | 跨端复用的定义 | `type` / `constant` / `util` |

## 模块类型分类

### 服务端（layer: server）

| 类型 | 说明 | 示例 |
|------|------|------|
| `service` | 业务服务，承载一个数据模块的核心规则 | 订单服务、结算服务、知识库服务 |
| `data` | 数据访问层，负责实体的持久化 | 订单仓储、切片仓储 |
| `api` | 接口层，对外暴露 HTTP/内部接口 | 订单接口、用户接口 |
| `middleware` | 拦截与横切逻辑 | 鉴权、限流、审计日志、租户隔离 |
| `job` | 定时 / 异步任务 | 库存回补、向量化任务、对账 |
| `integration` | 第三方或外部系统对接 | 支付网关、短信、对象存储 |
| `model` | AI 能力模块 | RAG 检索、Agent 编排、embedding 服务、提示词管理 |

### 前端（layer: frontend）

| 类型 | 说明 | 示例 |
|------|------|------|
| `page` | 独立路由页面 | 订单列表页、订单详情页 |
| `component` | 可复用组件 | 订单卡片、筛选栏 |
| `store` | 状态管理 | 购物车 store |
| `layout` | 布局与公共外壳 | 导航栏、侧边栏、页脚 |
| `auth` | 认证授权 | 登录、注册、权限管理 |
| `wizard` | 向导流程 | 多步骤表单、结账向导 |
| `realtime` | 实时交互 | 聊天、协作、通知 |
| `visualization` | 可视化 | 图表、仪表盘、数据大屏 |

### 共享（layer: shared）

| 类型 | 说明 | 示例 |
|------|------|------|
| `type` | 共享类型定义 | 订单 DTO、枚举 |
| `constant` | 共享常量 | 状态码表、错误码表 |
| `util` | 共享工具函数 | 金额格式化、脱敏 |

## 拆分算法

### 步骤 1：分层判定

依据需求内容判断本次涉及哪些层：

- 只涉及界面、交互、展示 → `frontend`
- 只涉及接口、数据、业务规则、定时任务 → `server`
- 同时涉及两端 → `server` + `frontend`，并额外产出 `cross_layer_deps`
- 无法判定时标记为 `shared` 并记录 `unclassified_reason`，向用户确认

### 步骤 2：服务端按数据模块拆分

1. **实体识别**：从需求中提取名词性数据对象（订单、用户、会话、知识库、切片、商品），区分主实体与从属实体。
2. **模块归并**：一个主实体（含其从属实体）归为一个 `service` 模块；同一实体簇内的增删改查、状态流转、校验规则都放在同一模块。
3. **数据层拆分**：每个 `service` 模块对应一个 `data` 模块，一一对应，不跨模块访问实体。
4. **接口暴露**：`api` 模块按调用方（前端、外部系统、任务）拆分；同一资源的接口归入同一模块。
5. **横切模块**：鉴权、限流、审计等不绑定单一实体的能力，拆为 `middleware`。
6. **AI 能力**：涉及检索、生成、编排、向量化时，拆为独立的 `model` 模块，并标注依赖的向量库与 embedding 模型。

**拆分原则**：
- 一个服务端模块有且只有一个主实体；无法满足时说明拆分理由。
- 跨模块共享的实体提升为 `shared`，避免双向依赖。
- 不得按技术层（controller / service / dao）横切拆分，必须按数据模块纵切。

### 步骤 3：前端按页面 / 功能模块拆分

1. 按路由页面拆分 `page` 模块，一页一模块。
2. 页面内可复用的块抽为 `component` 模块。
3. 跨页面共享状态抽为 `store` 模块。
4. 每个 `page` 模块标注其消费的接口（`consumes_api`）。

### 步骤 4：跨层契约对齐

服务端产出的 `api_endpoints` 与前端产出的 `consumes_api` 逐条对齐：

- 能对上 → 记录映射关系。
- 前端消费了但服务端未定义 → 记入 `contract_gap`，标记方向 `frontend_missing_server`。
- 服务端定义了但无前端消费 → 记入 `contract_gap`，标记方向 `server_unconsumed`（可能是外部调用，需说明）。

任一 `contract_gap` 未说明原因时，不得报告完成。

### 步骤 5：依赖识别

- 模块间依赖关键词："基于…的"、"在…基础上"、"先…后…"。
- 服务端：`api` → `service` → `data`；`job` / `integration` 依赖 `service`。
- 前端：`page` → `component` / `store`；`page` 依赖服务端 `api`（跨层依赖，写入 `cross_layer_deps`）。
- 输出依赖图，禁止循环依赖。

### 步骤 6：优先级与复杂度评估

- 高：核心功能，影响产品可用性
- 中：重要功能，影响用户体验
- 低：增强功能，可后续实现

复杂度（不同层口径不同）：

| layer | low | medium | high |
|-------|-----|--------|------|
| `frontend` | 1 个表单/页面，<200 行 | 2–3 个页面/组件，200–500 行 | 4+ 页面/组件，500+ 行 |
| `server` | 1 个实体，单表 CRUD | 2–3 个实体，含事务或联表 | 4+ 实体，含状态机、异步任务或 AI 链路 |

## 输出

```json
{
  "decomposition": {
    "layers": ["server", "frontend"],
    "modules": [
      {
        "name": "订单管理",
        "layer": "server",
        "type": "service",
        "description": "订单的创建、查询、状态流转",
        "features": ["创建订单", "查询订单", "取消订单"],
        "data_entities": [
          {
            "name": "order",
            "table": "t_order",
            "primary_key": "id",
            "key_fields": ["user_id", "sku_id", "quantity", "status"],
            "relations": [
              { "type": "one_to_many", "target": "t_order_item", "foreign_key": "order_id" }
            ]
          }
        ],
        "api_endpoints": [
          { "method": "POST", "path": "/api/orders", "operation": "create" },
          { "method": "GET", "path": "/api/orders/:id", "operation": "read" }
        ],
        "dependencies": [],
        "priority": "high",
        "ignore": false,
        "estimated_complexity": "medium",
        "estimated_lines": 400,
        "source": "user_text"
      },
      {
        "name": "订单列表页",
        "layer": "frontend",
        "type": "page",
        "description": "展示当前用户订单，支持筛选与跳转详情",
        "route": "/orders",
        "features": ["订单列表", "状态筛选", "跳转详情"],
        "consumes_api": [
          { "method": "GET", "path": "/api/orders", "operation": "list" }
        ],
        "dependencies": ["订单管理"],
        "priority": "high",
        "ignore": false,
        "estimated_complexity": "medium",
        "estimated_lines": 300,
        "source": "user_text"
      }
    ],
    "ignored_modules": [],
    "total_modules": 2,
    "dependency_graph": {
      "订单管理": [],
      "订单列表页": ["订单管理"]
    },
    "cross_layer_deps": [
      { "from": "订单列表页", "to": "订单管理", "via": "GET /api/orders" }
    ],
    "contract_gap": [],
    "entry_points": ["/orders"]
  }
}
```

## 字段说明

| 字段 | 适用层 | 说明 |
|------|--------|------|
| `layer` | 全部 | `server` / `frontend` / `shared`，必填 |
| `data_entities` | server | 主实体及从属实体；`service` / `data` 模块必填 |
| `api_endpoints` | server | 该模块对外提供的接口；`api` 模块必填 |
| `route` | frontend | 页面路由；`page` 模块必填 |
| `consumes_api` | frontend | 该模块消费的接口；`page` / `store` 模块必填 |
| `cross_layer_deps` | 顶层 | 前端模块到服务端模块的依赖 |
| `contract_gap` | 顶层 | 前后端契约对不上的条目 |
| 其余旧字段 | 全部 | 保持 v1.1 语义不变 |

## 执行逻辑

1. 接收原始需求数据（含 code_snippet_analysis / api_spec_analysis 时优先处理）
2. 分层判定，确定 `layers`
3. 服务端：识别实体 → 按数据模块拆分 → 拆 `data` / `api` / `middleware` / `job` / `integration` / `model`
4. 前端：按页面拆分 `page` → 抽 `component` / `store`
5. 契约对齐，产出 `cross_layer_deps` 与 `contract_gap`
6. 识别模块间与跨层依赖，检查循环
7. 评估优先级与复杂度
8. 标记用户指定的忽略模块
9. 输出模块清单、依赖图与契约缺口

## 依赖关系

- 依赖：requirement-input-processor

## 完成标准

1. 已判定 `layers`，每一层至少 1 个模块，或明确说明该层不涉及
2. 每个模块都有明确的 `name`、`layer`、`type`、`description`
3. 每个服务端模块有且只有一个主实体（`data_entities` 首项），不符时已说明理由
4. `service` / `data` 模块的实体与模块一一对应
5. 每个前端 `page` 模块有 `route` 与 `consumes_api`
6. 同时含 server 与 frontend 时，已产出 `cross_layer_deps`，且每条均能在服务端 `api_endpoints` 中找到对应项
7. 所有 `contract_gap` 已说明原因或标记待确认
8. 已识别模块间依赖，无循环依赖
9. 已标注优先级与复杂度，`shared` 除外
10. 标记可忽略模块（如有）
11. 输出完整 JSON

## 错误处理

- **层无法判定**：标记 `shared` + `unclassified_reason`，向用户确认，不擅自猜测。
- **实体不明确**：按功能点临时命名实体并标记 `entity_pending: true`，在完成标准中记录。
- **一个模块出现多个主实体**：拆成多个模块；确需合并时写明理由。
- **契约对不上**：记入 `contract_gap`，不得静默补齐接口。
- **依赖冲突**：记录警告，不建立循环依赖。
- **功能点不足**：少于 3 个功能点时创建单模块，仍须完成分层判定。

## 示例

**输入**：需求"实现订单管理，前端要有订单列表页和详情页，后端要能创建、查询、取消订单，库存不足要拒绝创建。"

**输出要点**：
- `layers`: `["server", "frontend"]`
- server：`订单管理`（service，主实体 `t_order` + 从属 `t_order_item`）+ `订单接口`（api）
- frontend：`订单列表页`（page，`/orders`）、`订单详情页`（page，`/orders/:id`）
- `cross_layer_deps`：两个 page → `订单管理`，via `GET /api/orders` 与 `GET /api/orders/:id`
- `contract_gap`：空

## 注意事项

- 依赖关系必须准确，影响后续生成
- 服务端**必须按数据模块纵切**，不得按 controller / service / dao 横切
- 忽略的模块不能影响核心流程
- 复杂度评估用于指导资源分配
- 所有判断基于语义分析，不扫描项目
- 当 input_type 为 code_snippet 时，模块分解应考虑复用现有代码
- 纯前端需求保持 v1.1 行为，只输出 `frontend` 层模块，不强制生成服务端字段

## 版本

- v2.0：新增 `layer` 分层与服务端按数据模块拆分；新增 `data_entities` / `api_endpoints` / `consumes_api` / `cross_layer_deps` / `contract_gap`；模块类型扩展服务端 7 类、前端 9 类；复杂度按层区分口径
- v1.1：增强与 code_snippet_analysis / api_spec_analysis 的整合
