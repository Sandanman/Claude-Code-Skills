# 全局技能注册表（主技能索引）v1.3

> 本文件是主技能索引，仅列所有已注册的主 Skill 及其基本信息。
> 原子技能详情请查看 `.claude/skills/orchestrator/atomic_skills_register.md`。

version: 1.8
说明：
1. 本索引供 Reasoner（orchestrator）读取，用于意图匹配
2. 原子技能详情在 `atomic_skills_register.md` 中，按主技能分组
3. 新增/删除/修改主技能时，同步更新本索引和 `atomic_skills_register.md`
4. 未注册的主技能不允许被 orchestrator 选择和执行

---

## 主技能索引

```yaml
- name: orchestrator
  desc: 统一任务编排入口 — Skill 文件存在即可使用（完整安装检查仅在安装/同步后按需执行）；负责意图识别、Skill 匹配、任务生成、执行控制、缺失能力 Harness 探索、结果校验和任务归档
  path: .claude/skills/orchestrator/SKILL.md
  core_ability: 意图识别、上下文感知、多 Skill 组合、DAG 任务生成、断点恢复、Harness 缺失能力探索、结果校验和归档
  match_keywords: [所有意图]
  status: 启用
  is_reasoner: true
  note: 统一执行轻量和完整任务编排流程

- name: code-generator
  desc: 根据需求文档或需求描述生成符合项目规范的前端与服务端代码，支持多种输入形式并自动适配项目技术栈，生成后实际执行测试并按 ac_id / assertion 核对
  path: .claude/skills/code-generator/SKILL.md
  core_ability: 需求理解、技术栈检测（含服务端栈与数据层）、代码结构设计、前端与服务端代码生成、模块整合、测试实际执行验证、文档更新
  match_keywords: 根据需求写代码, 实现这个功能, 生成代码, 写一个函数, 实现这个模块, 按照需求文档开发, 帮我实现
  status: 启用

- name: code-optimizer
  desc: 系统化地优化代码，基于代码质量分析识别改进点，提供可执行的优化方案，并应用修改以提升代码质量、性能和可维护性（v2.0，整合性能优化+冗余检测）
  path: .claude/skills/code-optimizer/SKILL.md
  core_ability: 静态代码质量分析、代码模式识别、性能分析、冗余检测、优化建议、自动化代码重构、优化验证、文档维护
  match_keywords: 优化代码, 重构代码, 更好的实现方式, 性能优化, 提高代码质量, 改进这个函数, 简化这段代码, 消除代码重复, 检查代码冗余, 检测重复代码, 找出死代码, 清理未使用代码, 冗余导入, 代码重复率
  status: 启用

- name: code-style-generator
  desc: 自动检测项目代码规范，生成个人代码习惯文档 CODE_STYLE.md
  path: .claude/skills/code-style-generator/SKILL.md
  core_ability: 检测配置文件、扫描代码推断规范、生成代码风格文档
  match_keywords: 生成代码习惯文档, 创建代码风格规范, 生成CODE_STYLE, 检测代码规范, 代码规范文档
  status: 启用

- name: cheers
  desc: 首次将 Claude Code Skills 引入项目时的初始化 skill。依次执行：检测/生成 CLAUDE.md → 扫描项目信息 → 生成项目代码风格 → 生成个人代码习惯，最终在 CLAUDE.md 中写入代码生成优先级说明（个人风格优先，项目规范兜底）。支持多 Skill 协同执行。
  path: .claude/skills/cheers/SKILL.md
  core_ability: CLAUDE.md 检测/生成、项目信息扫描、代码风格生成、个人习惯收集、CLAUDE.md 合并更新
  match_keywords: 初始化项目, 设置项目, 首次配置, 项目引导, cheers, 首次使用, 欢迎使用
  status: 启用

- name: bug-solver
  desc: 系统化地解决应用程序中的bug，通过7个原子Skill协同工作，从问题识别到修复验证，完整记录和追溯整个debug过程
  path: .claude/skills/bug-solver/SKILL.md
  core_ability: 问题分类(Bug Triage)、问题识别、代码分析、根因定位、安全修复、修复验证、测试建议
  match_keywords: 解决bug, 修复错误, 调试问题, 定位问题, debug, bug修复, 错误分析
  status: 启用

- name: personal-code-habits-generator
  desc: 从人的角度主动询问用户，生成个人代码习惯文档 CODE_STYLE_PERSONAL.md。与 code-style-generator（从代码推断）不同，本 skill 通过主动询问用户来收集个人开发习惯，适合新环境或系统化整理个人习惯。
  path: .claude/skills/personal-code-habits-generator/SKILL.md
  core_ability: 对话式习惯收集、分批次提问、CODE_STYLE_PERSONAL.md 生成、用户确认与补充
  match_keywords: 生成我的代码习惯, 生成个人代码规范, 我习惯怎么写代码, 记录我的开发习惯, 我的编码偏好, 生成代码风格, 个人代码习惯
  status: 启用

- name: scan-object-info
  desc: 智能扫描并分析前端项目的各种技术信息（框架、UI库、状态管理、请求方案、配置文件、项目结构、路由方案、环境变量等）
  path: .claude/skills/scan-object-info/SKILL.md
  core_ability: 智能意图识别、精准技能选择、依赖关系分析、结构化输出、错误处理、技术栈全面扫描
  match_keywords: 扫描项目, 分析项目, 项目信息, 技术栈, 项目结构, 配置文件, 依赖分析, 框架识别, UI库, 状态管理, 请求方案, 路由方案, 环境变量
  status: 启用

- name: requirement-generator
  desc: 将用户自然语言需求转化为标准化、可执行的机器需求文档（requirements.json），支持多模态输入；按 server / frontend / shared 分层拆分（服务端按数据模块），测试用例带 ac_id 与可执行 assertion 作为代码完成度标准
  path: .claude/skills/requirement-generator/SKILL.md
  core_ability: 多模态需求输入、分层需求拆分（服务端按数据模块 / 前端按页面）、数据实体与接口契约设计、AC 结构化、测试用例生成（ac_id + assertion）、REST API规格设计、需求质量评估
  match_keywords: 需求分析, 需求文档, 功能规格, 将需求标准化, 需求转化为规格
  status: 启用

- name: performance-optimizer
  desc: "[已合并至 code-optimizer v2.0] 专注于前端性能优化，通过性能分析、基准测试生成和优化验证，系统化地提升应用性能（首屏加载、渲染性能、资源体积等）。功能已整合进 code-optimizer，无需单独使用。"
  path: .claude/skills/code-optimizer/SKILL.md
  core_ability: 性能数据分析、基准测试生成、优化方案设计、优化方案应用、优化效果验证
  match_keywords: 性能优化, 首屏加载优化, 渲染性能, 资源体积, 加载速度优化, Web Vitals, Lighthouse
  status: 已合并

- name: security-scanner
  desc: 系统化地扫描前端项目中的安全漏洞，包括XSS、CSRF、依赖漏洞、敏感信息泄露等，提供修复建议
  path: .claude/skills/security-scanner/SKILL.md
  core_ability: 漏洞扫描、依赖安全检查、敏感信息检测、安全报告生成、修复建议
  match_keywords: 安全扫描, 安全漏洞, XSS, CSRF, 依赖安全, 敏感信息检测, 安全审计
  status: 启用

- name: test-generator
  desc: 根据现有代码或需求生成单元/集成/E2E 测试用例，并实际执行测试、返回结构化失败日志；支持 Vitest、Jest、Playwright，是 AI 自验证闭环的测试执行入口
  path: .claude/skills/test-generator/SKILL.md
  core_ability: 测试用例设计、测试代码生成、测试框架适配、测试实际执行与失败日志采集、测试覆盖分析
  match_keywords: 生成测试, 测试用例, 单元测试, 集成测试, E2E测试, 添加测试, 测试覆盖, 运行测试, 执行测试
  status: 启用

- name: code-review
  desc: 对代码改动做结构化 AI Review：校验是否符合需求与功能、是否符合项目语言框架规范、是否存在语法/编译/类型错误，并在发现问题后自主修复与复验，输出 Review 报告与准入结论
  path: .claude/skills/code-review/SKILL.md
  core_ability: 改动收集、需求符合性核对、框架与规范检查、语法/类型/编译实际执行、问题分级、自主修复与复验、准入判定
  match_keywords: 代码review, 代码审查, 审查改动, review代码, 检查PR, 能否合入, 代码评审, code review, 评审代码
  status: 启用

- name: skill-analyzer
  desc: 系统化地解读和分析任意 Skill 的 SKILL.md 文件，生成结构化的分析报告（功能说明、执行流程、输出结果、架构设计、思维方式、优缺点分析、使用建议）。当用户要求"解读"、"分析"、"理解"某个 Skill 时触发。
  path: .claude/skills/skill-analyzer/SKILL.md
  core_ability: 8维度 Skill 分析、功能解读、执行流程解析、架构设计推断、优缺点评估、文档生成
  match_keywords: 解读Skill, 分析Skill, 理解Skill, 解读架构, 分析设计, Skill分析报告, 解读文档
  status: 启用

- name: doc-generator
  desc: 自动生成代码文档，包括API文档、README、组件文档、变更日志等，支持多种格式（Markdown、API文档、TypeDoc、JSDoc）
  path: .claude/skills/doc-generator/SKILL.md
  core_ability: API文档生成、README生成、组件文档生成、变更日志生成、文档格式转换
  match_keywords: 生成文档, API文档, README, 组件文档, 变更日志, 文档更新, 生成注释
  status: 启用

- name: skill-creator-orchestrator
  desc: 创建新 Skill 或定制、扩展已有 Skill，依据项目编排规则同步 Skill 文件、主技能注册表和 slash command，并完成一致性校验
  path: .claude/skills/skill-creator-orchestrator/SKILL.md
  core_ability: Skill 需求分析、Skill 创建、已有 Skill 更新、原子 Skill 依赖设计、注册同步、结构校验
  match_keywords: 新增Skill, 创建Skill, 创建技能, 修改Skill, 定制Skill, 扩展Skill, 修改SKILL.md, Skill注册, 添加slash command
  status: 启用

- name: claude-code-skills-release-manager
  desc: 仅针对当前 Claude-Code-Skills 项目管理版本文档与版本归档，协调版本管理和 ZIP 归档两个原子 Skill
  path: .claude/skills/claude-code-skills-release-manager/SKILL.md
  core_ability: 版本文档管理、版本号校验、修改描述生成、项目资源归档、ZIP 生成和归档校验
  match_keywords: Claude Code Skills版本, 本项目版本, 更新 VERSION.md, Claude Code Skills归档, 本项目归档, 生成 Skills ZIP, 发布版本
  status: 启用

- name: git-assistant
  desc: 智能 Git 操作助手，支持 commit 生成、分支管理、历史分析、冲突解决、Stash 操作、版本管理、提交规范检查，以及 PR 创建、Required Check 读取与合入判定
  path: .claude/skills/git-assistant/SKILL.md
  core_ability: 意图识别与路由、Git 命令生成、PR 创建与门禁判定、保护分支管控
  match_keywords: 提交, commit, 分支, branch, 冲突, conflict, stash, 历史, history, blame, tag, 版本, merge, rebase, git操作, PR, pull request, 合并请求, 门禁, required check
  status: 启用

- name: deploy-helper
  desc: 辅助部署操作，支持Docker配置、CI/CD流水线生成、环境配置、部署脚本生成，适配主流平台（Vercel、Netlify、Docker）
  path: .claude/skills/deploy-helper/SKILL.md
  core_ability: Docker配置生成、CI/CD流水线生成、环境配置、部署脚本生成、部署验证
  match_keywords: 部署, Docker, CI/CD, 环境配置, 部署脚本, Vercel, Netlify, 自动化部署
  status: 启用

- name: code-structure-analyzer
  desc: 读取项目中某个页面、业务模块或流程的代码，分析整体流程、逻辑、关键节点、重要变量和依赖关系，在同目录下生成以分析对象命名的 md 文档
  path: .claude/skills/code-structure-analyzer/SKILL.md
  core_ability: 代码结构扫描、流程逻辑分析、关键节点识别、变量/依赖提取、依赖关系图生成、文档自动生成
  match_keywords: 分析代码结构, 代码结构分析, 生成流程图, 流程分析, 提取依赖关系, 依赖分析, 关键节点识别, 节点分析, 变量提取, 状态变量分析
  status: 启用

- name: product-designer
  desc: 将用户简单的需求描述扩展为完整的产品模块设计方案，替代产品经理工作。75%围绕需求本身，25%合理发散，不确定部分必须向用户提问而非臆想（v1.0 初始版）
  path: .claude/skills/product-designer/SKILL.md
  core_ability: 需求澄清与范围确认、角色矩阵设计、功能树设计、数据实体设计、API接口设计、验收条件设计、非功能需求识别、产品模块文档输出
  match_keywords: 设计产品模块, 扩展需求, 产品功能设计, 用户故事, 功能规格, 产品模块, 模块设计, 功能点设计, 需求扩展, 产品方案
  status: 启用

- name: project-cloud-map
  desc: 读取项目当前代码快照或指定文件，生成并增量维护 Mermaid 项目云图；支持 project/file 范围与 generate/supplement/record-change/analyze 操作，已有云图时优先在主文件关系图补充详细子项，云图生成到被分析的目录下，仅在必要时使用该目录下的 cloud-map/ 子文档，涉及业务代码变更时必须先列候选方案并等待确认
  path: .claude/skills/project-cloud-map/SKILL.md
  core_ability: scope/operation 识别、项目与文件级快照分析、页面/入口/函数关系建模、主图—详细子项映射、代码/业务双置信度、Markdown/Mermaid 输出、增量维护、Fast/Durable Path 路由和分级校验
  match_keywords: 项目云图, 文件云图, 项目地图, 页面关系, 模块关系, 函数调用关系, 补充云图, 完善云图, 细化云图, 更新云图, 云图增量维护, 新功能加入云图, 变更记录
  status: 启用

- name: project-planner
  desc: 基于迭代周期规划项目目标，生成每日工作内容与项目进度追踪，支持多项目分组管理和超期预警，具备历史速度学习能力动态调整估算精度
  path: .claude/skills/project-planner/SKILL.md
  core_ability: 迭代周期规划、目标→任务双向拆解、每日工作生成、进度追踪、超期预警、历史速度学习、动态估算调整、多项目分组、日报/周报/仪表盘输出
  match_keywords: 项目规划, 迭代计划, 每周目标, 每日工作, 任务规划, 项目进度, 进度追踪, 超期预警, 里程碑, 甘特图, 任务分配, sprint计划, 每日计划, 工作内容, 多项目
  status: 启用
- name: page-layout-designer
  desc: 通过分阶段提问递归设计前端页面布局、组件、交互/弹层、状态、响应式和视觉规范，输出可供 AI 代码生成的 Markdown 与 JSON 页面文档
  path: .claude/skills/page-layout-designer/SKILL.md
  core_ability: 页面范围澄清、布局树递归拆分、组件映射、交互与弹层规格、页面状态、响应式行为、视觉 Token、Markdown/JSON 文档生成与一致性校验
  match_keywords: 页面布局设计, 设计页面, 页面设计文档, 前端页面原型, 页面结构设计, UI布局, 页面交互设计, 生成页面规格, 生成页面布局文档
  status: 启用
- name: daily-report
  desc: 生成并维护桌面月度日报 ~/Desktop/日报/YYYY年MM月.md（Markdown）；月文件含 # 标题并按周分组，每周附周报表格、月末附月报表格（均按项目/终端分段，周报每项目20～60字，月报每项目20～80字）；默认整理今日工作，支持指定日期补写，同日重复执行追加去重，其他终端会话由自带 scan_sessions.py 脚本扫描（严格 mtime 预筛 + 增量索引 + 按仓库分组输出），多终端并发写入时项目优先分组、非项目按工作目录分组，并加锁保证不互相覆盖，兼容迁移旧版 .txt；v1.6 起拆分为渐进式披露结构（SKILL.md + references/）
  path: .claude/skills/daily-report/SKILL.md
  core_ability: 日期解析与校验、内容来源整理（用户输入/当前会话/批量 git 提交/任务归档/其他终端会话取证）、脚本化会话扫描（mtime 预筛 + 增量索引 + 仓库聚合分组 + 噪声过滤）、按需加载参考文档（格式/周划分/周月报/写入/预热）、周块行区间定位（locate_week.py）、项目与工作目录分组、周分组与日期升序插入、追加去重、周报与月报分段与联动刷新、旧格式迁移、多终端加锁原子写入、读回校验
  match_keywords: 日报, 今日日报, 输出日报, 生成日报, 补写日报, 指定日期日报, 工作总结, 桌面周报, 桌面月报, 本周周报, 本月月报, 生成周报, 生成月报
  status: 启用
- name: css-config-generator
  desc: 提供标准 CSS 样式模版（含各元素基础、尺寸、变体与全部状态）和扩充主题（对默认主题添加或覆盖）；展示样式让用户确认或自定义覆盖，差异超过 50% 时保存自定义 json，并按用户选择的样式文件类型（less、scss、原生 css 等）生成样式文件
  path: .claude/skills/css-config-generator/SKILL.md
  core_ability: 标准样式模版展示、扩充主题叠加、自定义覆盖、差异度计算与自定义 json 保存、样式文件类型多选提问、按项目语法转换生成
  match_keywords: 全局样式, 全局样式配置, 样式模版, 样式配置, 设计token, design tokens, 主题色配置, 圆角边距配置, 扩充主题, 暗色主题, 自定义样式, 生成样式文件, less变量, scss变量, 换肤变量
  status: 启用
```

---

## 主技能统计（v2.1）

| 类别 | 数量 |
|------|------|
| 总主技能数 | 25 |
| Reasoner（调度器） | 1（orchestrator）|
| 功能主技能 | 24 |
| 已合并条目（不计入） | 1（performance-optimizer）|

---

## 维护说明

- 添加新主技能 → 更新本索引 + 在 `atomic_skills_register.md` 添加原子技能
- 调整匹配关键词 → 修改本索引对应条目
- 原子技能详情 → 查看 `atomic_skills_register.md`

---

**版本**: 2.1
**最后更新**: 2026-12-07