# 产品介绍

## InfraFrontier 能做什么

InfraFrontier 帮助团队安排 AI 基础设施项目的任务顺序、明确责任人，并核对变更的验收证据。命令行工具在本地运行，生成可离线浏览的看板和报告。

各项目可自行定义组件布局、任务依赖和测试环境。例如，编译器团队可对照参考实现验证优化，推理服务团队可通过请求回放评估准入策略。使用托管工程流程时，团队还可以记录契约版本，在独立的 Git 工作树中执行任务，并要求提交与该版本对应的测试结果。

## 从哪里开始

| 目标 | 推荐入口 |
|---|---|
| 查看项目进展 | [示例看板](../../../examples/transfer/reports/index.html#kanban)和[示例周报](../../../examples/transfer/reports/weekly.html)使用模拟数据。 |
| 安排团队任务 | [运行规划试点](quick-start.md#运行规划试点)，创建待办列表并查看下一批可并行的任务。 |
| 体验评审流程 | [运行本地工程示例](quick-start.md#运行完整的本地工程示例)，查看 Git 变更、检查结果和发布记录。 |
| 评估系统架构 | 对照[设计方案](../../design/InfraFrontier.html#part15)与[实现状态](../../design/implementation-status.md)。 |

## 两种工作方式

| 能力 | 规划试点 | 托管工程 |
|---|---|---|
| 项目初始化 | 直接创建任务或加载异步搬运示例 | 在 Git 项目中导入已审定的基线 |
| 工作分派 | 为外部执行者预留任务 | 分配限定范围的工作树，也可运行指定命令 |
| 验收 | 记录版本、证据引用和评审人姓名 | 检查角色密钥、版本关联和归档产物 |
| 中断恢复 | 检查中断的任务并重新排队 | 检查保存的进度，由负责人确认后回收过期租约 |
| 交付 | 跟踪已验收工作 | 记录集成、发布和回退决策 |

两种流程分别使用独立的项目根目录。协调端在 `.project/project.yaml` 中保存状态，报告写入 `.project/reports/`。同一项目的执行者须通过同一个协调目录领取任务。

## 读懂示例看板

[异步搬运快照](../../../examples/transfer/reports/index.html)中，**11 项任务已有 3 项通过验收**。T04 等待评审，T05 正在运行，D-07 阻塞 T08 和依赖它的工作。当前没有其他就绪任务，可以先评审 T04 或处理待决的契约问题。

新建示例的初始进度为 **0/11**。T01 验收后，如果有两个可用的智能体名额，调度器将推荐 T02 和 T03。[设计指南第 21 节](../../design/InfraFrontier.html#part21)解释了排序原因。

## 查阅设计文档

双语设计指南包含工程依据、目标架构和案例。请在[用户手册](user-manual.md)中查找实际命令，在[实现状态](../../design/implementation-status.md)中区分现有功能与待接入的系统。

| 设计问题 | 相关章节 |
|---|---|
| 如何划分系统边界？ | [架构视图](../../design/InfraFrontier.html#part03)与[基础设施分层](../../design/InfraFrontier.html#part04) |
| 如何从需求推导验收任务？ | [任务拆解](../../design/InfraFrontier.html#part06A)、[证据追溯](../../design/InfraFrontier.html#part06B)与[变更管理](../../design/InfraFrontier.html#part06D) |
| 示例：异步传输有哪些约束？ | [异步搬运](../../design/InfraFrontier.html#part07)与[验收测试](../../design/InfraFrontier.html#part19) |
| 谁可以批准变更？ | [职责划分](../../design/InfraFrontier.html#part15)与[自主权限](../../design/InfraFrontier.html#part17) |
| 如何衡量试点效果？ | [试点指标](../../design/InfraFrontier.html#part13)与[推广计划](../../design/InfraFrontier.html#part20) |

## v4.0 已交付功能

[系统架构](architecture.md)说明工作进程、协调器与外部服务的边界。团队可以规划共享资源、导入经评审的指导、绑定 CI 证据、记录预发布回执并演练恢复。[资格报告](qualification.md)列出缺失证据，参考项目十项条件中仍缺七项。版本演进见[升级指南](development.md)。

## v4.1 · 工程制品管理

[工程制品管理](artifacts.md) · 登记 Markdown 文档、比较历史快照并归档。已有项目需显式迁移。

## v4.2 · 人工评审手册

[人工评审手册](reviews.md) · 独立评审人可讨论指定快照、请求修改并共同批准修订。已有登记记录无需迁移。

## v4.3 · 本机评审控制台

[本机评审控制台](console.md) · 可选本机控制台支持认证审批和评审历史，原有离线报告保持只读。

## v4.4 · 需求工程

[需求工程](requirements.md) · 独立分支管理需求，审核结构化字段并导出规格。登记后的执行需求变更须匹配评审。

## v4.5 · 架构治理

[架构治理](architecture-review.md) · 验证组件和架构决定，检查覆盖并生成图。原有架构命令仍单独检查导入。

## v4.6 · 详细设计

[详细设计](design.md) · 评审高层设计、接口与详细设计，将批准输入绑定到任务。已有任务可逐项启用。

## v4.7 · 追踪与影响分析

[追踪与影响分析](traceability.md) · 追踪声明的关系，比较修订并使下游批准失效。集成前解决制品暂停项。
