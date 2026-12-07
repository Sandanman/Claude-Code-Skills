---
name: test-case-generator
description: 为每个功能模块生成测试用例，作为代码完成度的检验标准；覆盖正常路径、异常场景、边界条件与权限控制，每条用例带 ac_id（验收标准 ID）和可执行 assertion（断言）。在需求分析后自动执行。
---

# Test Case Generator 原子 Skill

## 概述

为需求中的每个功能模块生成测试用例，覆盖正常流程、异常场景、边界条件和权限控制。

本原子 Skill 产出的 `test_cases` 是**代码完成度的唯一判定依据**：`code-generator` 生成代码后，按本清单逐条核对；全部 P1 用例通过才视为代码完成，任一 P1 失败即未完成、不得合入。

## 核心能力

- 生成正常路径、异常场景、边界条件、权限控制测试用例
- 为每条用例分配 `ac_id`，建立**验收标准 ↔ 测试用例**的双向映射
- 为每条用例输出**可执行断言** `assertion`（target / operator / value）
- 作为代码完成度检验标准，供 `code-generator` 与人工 Review 逐条核对
- 不依赖具体测试框架，输出框架中立的断言描述

## 输入

- requirement-analysis 输出的需求分析
- ui-component-identifier 输出的 UI 组件清单
- requirement-decomposition 输出的模块清单（含 `layer`：server / frontend / shared）

## 输出

```json
{
  "test_cases": [
    {
      "id": "TC-001",
      "ac_id": "AC-001",
      "module": "用户登录",
      "layer": "frontend",
      "type": "normal",
      "priority": "P1",
      "title": "正常登录",
      "preconditions": "用户已注册，账号密码正确",
      "steps": [
        "1. 访问 /login 页面",
        "2. 输入用户名：testuser",
        "3. 输入密码：123456",
        "4. 点击登录按钮"
      ],
      "expected": [
        "调用 POST /api/login",
        "收到 200 响应",
        "跳转到 /home 页面",
        "localStorage 保存 token"
      ],
      "assertion": {
        "kind": "api",
        "target": "response.status",
        "operator": "equals",
        "value": 200
      },
      "validation_points": [
        "API 请求参数正确",
        "响应 token 不为空",
        "路由跳转正确"
      ]
    },
    {
      "id": "TC-002",
      "ac_id": "AC-002",
      "module": "用户登录",
      "layer": "frontend",
      "type": "boundary",
      "priority": "P1",
      "title": "用户名为空",
      "preconditions": "无",
      "steps": [
        "1. 访问 /login 页面",
        "2. 不输入用户名",
        "3. 输入密码：123456",
        "4. 点击登录按钮"
      ],
      "expected": [
        "表单验证提示'用户名不能为空'",
        "不调用 API",
        "页面停留在登录页"
      ],
      "assertion": {
        "kind": "ui",
        "target": "form.error.username",
        "operator": "equals",
        "value": "用户名不能为空"
      },
      "validation_points": [
        "前端验证生效",
        "无网络请求"
      ]
    },
    {
      "id": "TC-003",
      "ac_id": "AC-001",
      "module": "订单创建",
      "layer": "server",
      "type": "exception",
      "priority": "P1",
      "title": "库存不足时创建订单",
      "preconditions": "商品库存为 0",
      "steps": [
        "1. POST /api/orders，body 含 skuId 与 quantity"
      ],
      "expected": [
        "返回 409",
        "错误码 STOCK_NOT_ENOUGH",
        "不写入 t_order"
      ],
      "assertion": {
        "kind": "api",
        "target": "response.body.code",
        "operator": "equals",
        "value": "STOCK_NOT_ENOUGH"
      },
      "validation_points": [
        "事务回滚",
        "库存未被扣减"
      ]
    }
  ],
  "ac_coverage": [
    { "ac_id": "AC-001", "cases": ["TC-001", "TC-003"] },
    { "ac_id": "AC-002", "cases": ["TC-002"] }
  ],
  "test_summary": {
    "total": 3,
    "normal": 1,
    "exception": 1,
    "boundary": 1,
    "auth": 0,
    "priority_p1": 3,
    "priority_p2": 0,
    "coverage": "全部 AC 已覆盖"
  }
}
```

## assertion 字段规格

每条用例必须带一个 `assertion`，用于机器判定：

| 字段 | 取值 | 说明 |
|------|------|------|
| `kind` | `api` / `ui` / `route` / `storage` / `db` / `model` | 断言对象类别；`model` 用于 AI 业务（检索命中、召回率、流式首包等） |
| `target` | 具体路径 | 如 `response.status`、`form.error.username`、`router.path`、`table.t_order.count` |
| `operator` | 见下表 | 判定方式 |
| `value` | 期望值 | `exists` / `not_exists` / `called` / `not_called` / `visible` / `hidden` 时可省略 |

**operator 取值**：
`equals` / `not_equals` / `contains` / `not_contains` / `matches` / `exists` / `not_exists` / `greater_than` / `less_than` / `length_equals` / `called` / `not_called` / `visible` / `hidden` / `navigates_to` / `stores`

**约束**：
- `target` 必须指向可观测对象，不得写「结果正确」这类不可执行描述。
- 一条用例只允许一个主断言；需多条件时用 `validation_points` 记录辅助检查，或拆成多条用例。
- `expected`（自然语言）与 `assertion`（可执行）必须语义一致，冲突时以 `assertion` 为准并修正 `expected`。

## ac_id 字段规格

- `ac_id` 指向验收标准编号，格式 `AC-<三位序号>`（如 `AC-001`）。
- 生成 ac_id 时遵循以下规则：
  1. 需求分析已给出 AC 清单 → 直接引用既有 ac_id。
  2. 需求分析未给出 AC → 由本 Skill 按「一条可独立判定的业务规则 = 一条 AC」生成 AC 清单，并在输出的 `ac_coverage` 中登记。
  3. 一条用例可对应多条 AC 时，`ac_id` 取主 AC，其余写入 `validation_points`；不得留空。
- 每条 AC 至少要有一条用例覆盖；无法覆盖的 AC 必须写明原因（如依赖外部系统、无法观测）。

## 测试用例类型

| 类型 | 说明 | 示例 |
|------|------|------|
| `normal` | 正常流程 | 正确输入→正常提交 |
| `exception` | 异常处理 | 网络错误、服务器错误、参数错误、库存不足 |
| `boundary` | 边界条件 | 密码最大长度、空值、最大值、分页边界 |
| `auth` | 权限控制 | 未登录访问受保护页面、越权访问 |
| `negative` | 负向用例 | 非法输入、恶意数据、越权参数 |

## 测试用例生成规则

### 1. Normal（正常流程）
- 必填字段都输入有效值
- 输入符合业务规则
- 预期：成功完成业务操作

### 2. Exception（异常场景）
- 网络超时、服务器 500、API 返回错误
- 输入错误数据（用户名错误、密码错误）
- 服务端：资源不存在、状态非法流转、库存/额度不足、并发冲突
- 预期：显示错误提示或返回明确错误码，不崩溃、不产生脏数据

### 3. Boundary（边界条件）
- 必填字段为空
- 长度边界（0 字符、最大长度、超长）
- 数值边界（0、负数、最大值、越界）
- 分页边界（第 0 页、超出总页数）
- 预期：验证提示或明确拒绝

### 4. Auth（权限控制）
- 无 token 访问需要认证的 API
- 普通用户访问管理员功能
- 跨租户/跨用户访问他人数据
- 预期：返回 401/403

## 优先级定义

- **P1**：核心功能，必须测试；**P1 全通过 = 代码完成**
- **P2**：重要功能，需要测试
- **P3**：增强功能，可选测试

## 作为代码完成度的检验标准

本 Skill 的产出在链路中的用法固定为三步：

1. **编码前**：`code-generator` 读取 `test_cases`，确认要实现的行为范围。
2. **编码后**：逐条核对 P1 用例，记录每条用例的 `passed` / `failed`。
3. **判定**：P1 全部 `passed` → 代码完成；任一 P1 `failed` → 代码未完成，返回修复，不得进入 Review 与合入。

判定记录必须可追溯：每条用例记录 `assertion` 实际结果与失败原因。

## 执行逻辑

1. 接收模块清单、需求分析与 UI 组件清单
2. 确认或生成 AC 清单，分配 `ac_id`
3. 为每个模块生成测试用例，覆盖 normal / exception / boundary / auth
4. 为每条用例补 `assertion` 与 `ac_id`
5. 计算 `ac_coverage`，标记未覆盖 AC 及原因
6. 分配优先级
7. 格式化为标准 JSON 并输出

## 依赖关系

- 依赖：requirement-analysis + ui-component-identifier
- 可选输入：requirement-decomposition（提供 `layer` 与模块边界）

## 完成标准

1. 每个模块至少 1 个 normal 测试用例
2. 每个必填字段有 boundary 测试用例
3. 涉及 API 调用时，有 exception 测试用例
4. 涉及权限时，有 auth 测试用例
5. 每条用例都有非空 `ac_id`，且 `ac_id` 在 AC 清单中存在
6. 每条用例都有完整 `assertion`（kind / target / operator，必要时 value）
7. 每条 AC 至少被一条用例覆盖，或有明确未覆盖原因
8. 所有用例步骤清晰、可执行
9. 输出完整 JSON，且 `test_summary.total` 与 `test_cases` 长度一致

## 错误处理

- **无法生成 assertion**：该用例为无效用例，必须重写 `target` 或拆分用例；不得用「结果正确」占位。
- **ac_id 缺失**：先补 AC 清单再生成用例，不得留空或编号。
- **模块无可用 UI 组件**：按服务端接口行为生成 api 类用例，不臆造 UI 元素。
- **场景无法覆盖**：写入 `ac_coverage` 并说明原因，不静默丢弃。

## 示例

**模块**："用户登录"
**UI组件**：form（username、password）+ button

**生成测试用例**：
1. TC-001 AC-001 正常登录（normal）→ `response.status equals 200`
2. TC-002 AC-002 用户名为空（boundary）→ `form.error.username equals "用户名不能为空"`
3. TC-003 AC-002 密码为空（boundary）→ `form.error.password equals "密码不能为空"`
4. TC-004 AC-001 密码错误（exception）→ `response.body.code equals "AUTH_FAILED"`
5. TC-005 AC-003 未登录访问受保护页（auth）→ `router.path navigates_to "/login"`

## 注意事项

- 测试用例必须具体、可执行
- 步骤要明确，不能模糊
- `expected` 必须可观察，`assertion` 必须可执行，两者语义一致
- 不依赖具体测试框架（Jest/Vitest/Playwright），只输出框架中立断言
- 服务端模块的用例以接口行为、数据状态、错误码为主，不要套用 UI 断言

## 版本

- v1.2：每条用例新增 `ac_id` 与 `assertion`，新增 `ac_coverage` 映射；明确「测试用例 = 代码完成度检验标准」的定位；补充服务端（api / db / model）用例类型
- v1.1：增强与 validation sub-flow 的整合，每个字段都有 boundary 测试用例
