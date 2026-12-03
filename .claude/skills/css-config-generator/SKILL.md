---
name: css-config-generator
description: 提供一套标准 CSS 样式模版（css-config.default.json，含各元素的基础、尺寸、变体与全部状态样式）和可叠加的扩充主题（对默认主题添加或覆盖）。使用时先展示样式让用户确认或自定义覆盖；最终样式与默认差异超过 50% 时在 templates 目录保存用户自定义 json；确认后询问要生成的样式文件类型（less、scss、原生 css 等，可多选或自行输入），再把模版转换为项目所需的样式语法。当用户要求生成全局样式、设计 token、主题色/圆角/边距配置、暗色或多主题样式、Less/SCSS 变量统一管理时使用。
version: 2.0
match_keywords:
  - 全局样式
  - 全局样式配置
  - 样式模版
  - 样式配置
  - 设计token
  - design tokens
  - 主题色配置
  - 圆角边距配置
  - 扩充主题
  - 暗色主题
  - 自定义样式
  - 生成样式文件
  - less变量
  - scss变量
  - 换肤变量
layer: generation
upstream_dependencies:
  - scan-object-info
status: 启用
---

# CSS Config Generator 主 Skill v2.0

## 一、定位与边界

本 Skill 只做三件事：

1. **提供标准模版**：`templates/css-config.default.json` 是唯一的默认样式，包含原子 `tokens` 与 `components`（每个元素的基础、尺寸、变体、全部状态样式）。
2. **提供扩充主题**：`templates/themes/*.json` 对默认主题**添加或覆盖**，如 `dark.json`、`compact.json`。
3. **按项目转换**：用户确认最终样式后，把模版转换为项目所需的样式语法（less、scss、原生 css 等）。

**不做**：不提供生成脚本、Vite 插件、运行时切换工具；不改业务组件样式；不替换 UI 库主题；不自动 commit。转换由 AI 按本文第六节的规则直接完成。

与其他 Skill 的关系：技术栈和样式方案读取 `scan-object-info` 的结果，不重复检测。

## 二、资源结构

```text
.claude/skills/css-config-generator/
├── SKILL.md
└── templates/
    ├── css-config.default.json       ← 默认模版（唯一标准）
    ├── themes/                       ← 扩充主题（extends default，添加或覆盖）
    │   ├── dark.json
    │   └── compact.json
    └── css-config.custom.<名称>.json  ← 用户自定义样式（差异 >50% 时生成，供后续复用）
```

### 模版结构

```json
{ "meta": {}, "tokens": { "color": {}, "font": {} }, "components": { "button": {}, "input": {} } }
```

- `tokens`：原子值（color、font、radius、border、spacing、shadow、layout、control、motion、opacity、z-index、breakpoint）。
- `components`：每个元素的全部样式。典型层次为 `base`（基础）、`sizes`（尺寸）、`variants`（变体，各含 base / hover / active / focus / disabled / loading）、`states`（状态）以及子部件（如 select 的 `dropdown`、`option`）。
- 值以 `ref:分组.名称` 引用 tokens（如 `ref:color.primary`），一个值里可有多处引用（`0 ref:control.padding-x-lg`）。改 token 即可联动所有元素。
- 元素内非 CSS 属性的键（如 `size`、`mark-color`、`inner-color`、`hover-color`、`content`、`align`、`offset`）是**元数据**，不直接输出为声明，由 AI 按元素结构映射到对应子元素或伪元素。

### 扩充主题结构

```json
{ "meta": { "name": "dark", "extends": "default" }, "tokens": {}, "components": {} }
```

只写要变动的部分。

## 三、合并规则（添加或覆盖）

叠加顺序：`default` → 扩充主题（可多个，按选择顺序）→ 用户自定义覆盖。

- 路径已存在：**覆盖**该值。
- 路径不存在：**添加**（新 token、新状态、新元素均可）。
- 对象深合并；值为 `null` 表示移除该路径。
- 引用必须指向合并后已存在的 token，否则提示并让用户修正；不允许循环引用。

## 四、差异度计算

把默认模版与最终合并结果各展平为叶子路径（如 `components.button.variants.primary.hover.background`），统计：

- 修改：同路径值不同。
- 新增：最终有、默认无。
- 删除：默认有、最终无。

```text
差异度 = (修改 + 新增 + 删除) / 默认叶子总数 × 100%
```

比较的是 `ref:` 原值字符串，不展开引用。差异度 **> 50%** 时，把最终合并结果保存为 `templates/css-config.custom.<名称>.json`：

- 内容为合并后的完整样式（自包含，不依赖其他文件），`meta` 写入 `name`、`base: "default"`、`diffRatio`、创建日期。
- 名称由用户确认，默认取主题或项目名；同名文件已存在时先询问是覆盖还是改名，不得静默覆盖。
- 差异度 ≤ 50%：不生成自定义 json，只在本次转换中使用合并结果。

## 五、执行流程

### S1 读取上下文

1. 读取 `scan-object-info` 结果（若已有），否则扫描 `package.json` 与构建配置，获得框架、UI 库、已用样式方案、样式目录。
2. 读取 `templates/css-config.default.json`、`templates/themes/*.json`、已有的 `templates/css-config.custom.*.json`。

### S2 展示样式并确认（用户确认关卡）

先向用户展示当前默认样式的摘要：

- `tokens` 每个分组的全部取值（表格）。
- `components` 的元素清单，每个元素列出已含的变体与状态；用户点名某元素时展示其完整样式。
- 存在自定义 json 时，一并列出可复用的名称。

然后用 `AskUserQuestion` 提问（单选）：

| 选项 | 含义 |
| --- | --- |
| 使用默认样式（推荐） | 不做任何改动，直接进入 S5 |
| 叠加扩充主题 | 从 `themes/` 列出的主题中多选，按第三节规则叠加 |
| 自定义覆盖 | 用户点名要改的 token 或元素样式 |
| 复用已有自定义样式 | 仅在存在 `css-config.custom.*.json` 时出现 |

用户可通过 Other 直接描述修改。

### S3 自定义覆盖

- 用户只点名要改的路径，其余保持当前值；点名路径不存在时视为新增，向用户确认命名。
- 改动 token 时说明联动范围（哪些元素引用了它）。
- 每轮改动后展示变更清单（路径、旧值 → 新值），询问是否继续修改，直到用户确认。
- 无法判断的内容一律提问，不得臆测。

### S4 差异度判断与保存

按第四节计算差异度并告知用户。超过 50% 时展示自定义 json 的文件名并确认后写入 `templates/`。

### S5 最终样式确认（用户确认关卡）

展示：叠加的主题、自定义覆盖清单、差异度、是否已保存自定义 json。用户明确确认后才进入 S6，未确认不得生成任何样式文件。

### S6 询问样式文件类型

使用 `AskUserQuestion` **多选**提问，选项包括：

| 选项 | 说明 |
| --- | --- |
| less | `.less` 变量与样式 |
| scss | `.scss` 变量与样式 |
| 原生 css | `.css`，使用 CSS 自定义属性 |
| stylus | `.styl` |

`scan-object-info` 已检测出项目样式方案时，把对应项排在第一位并标注“（推荐）”。选项不足时，用户可通过 Other 输入其他支持的类型（如 tailwind 主题配置、postcss、CSS-in-JS 对象等）。

用户输入的类型无法确定转换规则时，说明原因并让用户改选；不得随意套用其他语法。

输出目录同样确认：检测到样式目录（如 `src/styles/`、`src/assets/styles/`）作为默认，否则询问。目标文件已存在时先询问覆盖或合并。

### S7 转换并写入

按第六节规则为每种选中的类型生成文件，写入后输出摘要。

## 六、转换规则

### 变量与引用

| 类型 | tokens 输出 | 引用写法 | 文件 |
| --- | --- | --- | --- |
| css | `:root { --color-primary: #1677ff; }` | `var(--color-primary)` | `variables.css` + `components.css` |
| scss | `$color-primary: #1677ff;` | `$color-primary` | `_variables.scss` + `_components.scss` |
| less | `@color-primary: #1677ff;` | `@color-primary` | `variables.less` + `components.less` |
| stylus | `color-primary = #1677ff` | `color-primary` | `variables.styl` + `components.styl` |

token 名由 `分组-名称` 展平（`color.primary` → `color-primary`；`z-index.modal` → `z-index-modal`）。一个值中的每处 `ref:` 都要替换，如 `0 ref:control.padding-x-lg` → `0 var(--control-padding-x-lg)`。

### 扩充主题输出

- css：`[data-theme='dark'] { --color-primary: ...; }`，只输出该主题相对默认的覆盖项。
- scss / less / stylus：编译期变量不能运行时切换。默认只生成当前选定主题的值；用户要求多主题时，为每个主题单独生成 `variables.<主题>.<后缀>`，并向用户说明运行时切换仅 css 变量支持。

### 元素选择器与状态映射

类名使用 `.c-` 前缀（如 `.c-button`），避免与 UI 库冲突；用户可指定其他前缀或沿用 UI 库类名。

| 模版键 | 输出 |
| --- | --- |
| `base` | 元素自身选择器 |
| `sizes.sm` | `.c-button--sm` |
| `variants.primary` | `.c-button--primary` |
| `hover` | `&:hover:not(:disabled)` |
| `active` | `&:active:not(:disabled)` |
| `focus` | `&:focus-visible` |
| `disabled` | `&:disabled, &.is-disabled` |
| `loading` | `&.is-loading` |
| `readonly` / `error` / `warning` / `success` | `&[readonly]`、`&.is-error`、`&.is-warning`、`&.is-success` |
| `checked` / `indeterminate` | `&:checked`、`&:indeterminate` 或 `&.is-checked`、`&.is-indeterminate` |
| `selected` | `&.is-selected` |
| `placeholder` | `&::placeholder` |
| 子部件（`dropdown`、`option`、`header`） | `.c-select__dropdown`、`.c-select__option`、`.c-card__header`（BEM 的 `__`） |

- less / scss / stylus 使用嵌套写法，嵌套不超过 3 层；css 使用展开选择器。
- 缩进 4 空格；Vue 组件内使用时样式加 `scoped`；不写死 API 地址、token。
- 元数据键按第二节说明映射（如 checkbox 的 `mark-color` 写入 `::after` 的 `border-color`）。
- 模版中没有的元素不要臆造；用户需要时在 S3 先添加到样式中再转换。
- 项目使用 Element Plus、Ant Design Vue 等 UI 库时，仅提示可把 token 映射为其主题变量，不自动修改 UI 库配置。

### 校验

生成后逐项自检：

- 所有 `ref:` 已替换，无残留。
- 变量名在目标语法中合法，无重名。
- 文件语法完整（括号闭合、分号规则符合目标语法）。
- 每个选中的类型都已生成文件。

## 七、输出摘要（中文）

- 使用的基底：默认 / 扩充主题名 / 自定义 json 名。
- 自定义覆盖清单与差异度；是否保存了自定义 json 及路径。
- 选择的样式文件类型与输出文件路径。
- 校验结果、遗留确认项。

## 八、完成标准

- 展示过默认样式，并取得用户对最终样式的明确确认。
- 差异度 > 50% 时已保存自定义 json；≤ 50% 时未生成多余文件。
- 已询问样式文件类型（含多选与自定义输入），并按选择生成。
- 生成文件无残留 `ref:`，语法合法。
- 未修改 `templates/css-config.default.json` 与 `templates/themes/` 内的预置文件（用户要改默认模版时需单独确认）。
- 未执行 git commit。

## 九、错误处理

| 情况 | 处理 |
| --- | --- |
| 模版或自定义 json 不是合法 JSON | 报告文件与位置，不覆盖原文件 |
| `ref:` 指向不存在或循环 | 指出路径，让用户修正 |
| 自定义 json 同名已存在 | 询问覆盖或改名 |
| 目标样式文件已存在 | 询问覆盖或合并，不静默覆盖 |
| 用户选择的类型无转换规则 | 说明原因，让用户改选 |
| 未检测到样式目录 | 询问输出目录 |

## 十、版本历史

- v1.0 ~ v1.4（2026-11-24 ~ 2026-11-25）：多 profile、脚本生成、Vite 插件、语义层（已废弃）。
- v2.0（2026-12-03）：完全重写。只保留一套标准 CSS 模版（含各元素全部状态）与扩充主题；增加展示确认、自定义覆盖、差异度 >50% 保存自定义 json、样式文件类型多选提问；移除脚本、Vite 插件与 setTheme。
