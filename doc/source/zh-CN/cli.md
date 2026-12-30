# 命令行参考

## 调用方式

请从工具仓库根目录运行。示例使用 POSIX shell。表格中的大写词代表要提供的值，方括号表示可选参数。全局选项置于命令之前。除非另有说明，路径相对于调用目录。

```sh
./infrafrontier --version
./infrafrontier --help
./infrafrontier --root "$ROOT" --json status
```

| 选项 | 作用 |
|---|---|
| `--port NUMBER` | 本机控制台端口，默认 8765。 |
| `--root PATH` | 协调器目录，默认当前目录。对 portfolio 指定输出目录。 |
| `--json` | 输出结构化结果。状态变更通常返回带 result 的快照。工作进程命令返回各自的结果。 |
| `--owner-key FILE` | 负责人凭据。文件应保存在仓库外。 |
| `--actor-key FILE` | 使用当前步骤所需的 CI、评审或发布凭据。 |
| `--runtime NAME` | 为 run 或 run-ready 选择 native、dsh、codex 或 ssh。 |
| `--reason TEXT` | 用该文本代替位置参数中的操作说明。 |
| `--demo` | init 时载入模拟搬运计划。 |
| `--environment NAME` | collect 至少要有一个匹配项。hardware-test 对应 hardware，其他选项为 simulator 和 benchmark。 |

退出码 0 表示命令成功，1 通常表示操作或验证错误。2 可能表示参数错误、health、release-check 或 qualify 未通过，或 coordinate run、fleet run 中的工作进程失败。请检查标准错误和 JSON。空批次有效。分派成功不代表验收通过。

## 初始化与项目视图

| 语法 | 行为 |
|---|---|
| `init [TITLE]` | 创建 .project 和私有 owner.key，仅执行一次。 |
| `bootstrap [PROFILE]` | 负责人在导入基线前安装项目输入。默认为 generic。 |
| `baseline FILE` | 负责人向空项目导入完整托管计划。 |
| `cycle TAG FILE` | 负责人归档已关闭的发布周期，在集成 HEAD 导入新基线。 |
| `workflow NAME` | 打印工作流提纲。可用名称为 bootstrap、greenfield、brownfield、feature、bugfix、optimization。 |
| `status` | 查看任务状态和原因。JSON 包含项目视图。 |
| `plan` | 显示任务排序与里程碑路径。 |
| `prioritize` | 显示优先队列，不分配任务。 |
| `next [local/remote]` | 显示可并行批次，可按执行位置筛选。 |
| `blockers` | 列出受阻任务和原因。 |
| `dependencies` | 列出前置依赖和等待原因。 |
| `validate` | 重算并验证项目快照。 |
| `replan` | 重新规划并生成报告。 |
| `dashboard` | 重新生成离线仪表盘并输出路径。托管项目包含健康与性能信息。 |
| `report KIND` | 重新生成报告。可选 daily、weekly、milestone、management 或 engineering。 |
| `reconcile OLD_BASE_SHA` | 所有者确认已评审的 HEAD 变动并重置任务。先处理工作进程和待决变更。 |
| `trace` | 返回托管需求映射和待完成任务。 |
| `architecture` | 按静态导入规则检查当前 Git 版本。 |

## 计划与决策

| 语法 | 行为 |
|---|---|
| `milestone ID JSON` | 试点负责人添加目标、标准和截止日期。 |
| `commit MILESTONE` | 试点负责人将非空里程碑纳入计划，不改变 Git。 |
| `iteration ID JSON` | 负责人设置任务列表及迭代小时预算。 |
| `capacity POOL COUNT` | 负责人调整资源容量。托管远程池取自清单。 |
| `risk ID TEXT` | 负责人记录风险。 |
| `reschedule MILESTONE DATE` | 负责人设置 ISO 格式日期。 |
| `decision ID JSON` | 试点负责人创建问题，包含负责人和期限字段。 |
| `resolve ID TEXT` | 试点负责人解决决策。任意非空回答均解除关卡。 |
| `reopen ID REASON` | 负责人重启决策并使相关结果失效。 |
| `decide ID REV OUTCOME REASON` | 托管负责人针对当前决策版本执行 approve、reject 或 defer。 |
| `change propose ID FILE` | 提出需求变更。使用相同参数的 amend 更新待审提案。 |
| `change approve ID REV` | 负责人批准指定提案版本，也可用 reject 或 withdraw。 |
| `claim WORKER` | 领取首个兼容试点任务，不启动进程。 |
| `task ACTION ID [VALUE]` | 参见下表。托管项目有额外状态限制。 |

## 工作进程与恢复

| 语法 | 行为 |
|---|---|
| `dispatch TASK WORKER [NODE]` | 创建租约和独立工作树，远程任务须使用分配的节点。 |
| `run TASK WORKER [-- PROGRAM ARG...]` | 在租约内启动具名运行时或指定程序。 |
| `run-ready` | 使用同一运行时执行兼容队列。 |
| `coordinate plan` | 预检所有已配置路由并预览首批任务。 |
| `coordinate run` | 重新规划并限量分派。失败或 L1 移交后停止新领取。 |
| `runtime list` | 列出适配器及能力。doctor NAME 检查安装情况。 |
| `runtime gpu-inventory NODE` | 对照基线检查远程 NVIDIA 清单，不预留设备。 |
| `runtime inspect TASK` | 查看尝试日志。history TASK 查看周期事件，diagnose TASK 查看恢复建议。 |
| `checkpoint TASK LEASE NOTE [snapshot]` | 记录进度。使用 snapshot 保存限定范围内的补丁。 |
| `finish TASK LEASE [commit-scoped]` | 提交已有变更或由协调器提交范围内的修改。L1 需负责人。 |
| `recover TASK REASON` | 负责人确认进程停止后暂停运行中的租约。 |
| `handoff TASK LEASE NOTE [DIGEST]` | 负责人为下次尝试排队安排已审核草稿。摘要选择暂停时保存的快照。 |
| `discard-handoff TASK LEASE` | 负责人移除待办任务的待移交补丁。 |
| `apply-recovery FILE` | 负责人根据当前状态摘要应用已审阅的仪表盘请求。 |

## 规划辅助与项目组合

| 语法 | 行为 |
|---|---|
| `decompose BASELINE TASK` | 按独立路径拆分子任务并输出基线提案。 |
| `advise imports BASELINE` | 分析指定导入根目录下明确列出的 Python 文件并推断依赖。 |
| `advise notes REQUIREMENT DIRECTORY QUERY` | 按关键词匹配对符合契约的本地说明包排序。 |
| `guidance REQUIREMENT REV FILE` | 负责人保存说明，传入单个短横线可删除。 |
| `guidance-export REQUIREMENT` | 负责人导出单个私有 JSON 包。 |
| `guidance-import REQUIREMENT REV FILE DIGEST` | 负责人在验证契约及载荷后替换说明。 |
| `portfolio ROOT...` | 写入 portfolio.html 并返回 JSON 概览。 |
| `fleet plan FILE` | 计算共享容量、依赖阻塞及建议任务。 |
| `fleet run FILE` | 执行一次显式项目组合分配，受各项目限制。 |
| `fleet status FILE` | 显示项目摘要及最近的启动日志。 |
| `remote-worker [inventory]` | SSH 工作端入口。读取标准输入协议或返回 GPU 清单。 |

## 验证与 GitHub

| 语法 | 行为 |
|---|---|
| `collect CHECKOUT PLAN OUTPUT` | 在干净的指定版本运行可信检查，在工作树外创建清单。 |
| `attest TASK MANIFEST` | 无 GitHub 关卡时，由 CI 核验候选证据。 |
| `github-attest TASK MANIFEST PR` | CI 额外核验工作流。传入 PR 编号或 auto。 |
| `review TASK SHA` | 独立评审员验收已验证版本。高风险任务还需负责人批准。 |
| `integrate FILE` | CI 在 HEAD 核验已评审的文件树和集成清单。 |
| `github-issues FILE MILESTONE` | 将导出的问题转换成待审提案。 |
| `github-sync REPO MILESTONE` | 查询开放问题并生成提案，不修改远端。 |
| `github-pr REPO NUMBER` | 查询拉取请求。REPO 格式为 OWNER/REPO。 |
| `github-runs REPO SHA` | 按完整提交号查询运行记录。 |
| `github-workflows REPO` | 列出工作流编号、路径和状态。 |
| `protocol FILE` | 回放可选的搬运协议轨迹。 |

## 运维与发布

| 语法 | 行为 |
|---|---|
| `enroll NAME ROLE FILE` | 负责人创建 ci、review、release 或[文档评审](reviews.md)凭据。 |
| `rotate NAME NEW_FILE` | 负责人更换密钥，使用新的外部路径。 |
| `revoke NAME REASON` | 负责人永久停用角色名称。 |
| `health` | 检查协调器故障及本地发布条件。 |
| `metrics` | 输出 Prometheus 文本。JSON 模式返回健康报告。 |
| `performance` | 汇总当前周期结果、耗时和令牌覆盖率。 |
| `scorecard FILE` | 比较条件匹配的工程样本组。 |
| `release-check` | 在本地复核集成版本、审批与证据归档。 |
| `release TAG PLAN` | 发布角色记录一次上线授权。 |
| `deployment-export TAG` | 发布角色输出当前控制器请求。 |
| `deployment-result TAG FILE` | 发布角色登记关闭或回滚回执。 |
| `close TAG OBSERVATION` | 发布角色关闭无部署映射的上线记录。 |
| `rollback TAG OBSERVATION` | 发布角色记录外部回滚并使就绪状态失效。 |
| `backup NEW_DIRECTORY` | 负责人在项目外归档当前已验证集成。 |
| `restore-check DIRECTORY DIGEST` | 在临时裸仓库验证备份。 |
| `qualify [DIRECTORY DIGEST [PILOT]]` | 列出证据缺口并评估人工评审就绪状态。 |

## 任务操作

| 语法 | 行为 |
|---|---|
| `task add ID JSON` | 试点负责人创建任务。使用 revise 在同一里程碑内更新。 |
| `task revise ID JSON` | 试点负责人在同一里程碑内更新字段。 |
| `task start ID [WORKER]` | 启动已就绪的试点任务。使用 task pause ID 暂停。 |
| `task pause ID` | 暂停正在执行的试点任务。 |
| `task resume ID` | 将暂停任务放回待办队列。托管项目需负责人。 |
| `task submit ID REVISION` | 试点工作进程提交版本。 |
| `task verify ID JSON` | 试点记录版本和检查映射。 |
| `task review ID NAME` | 试点登记独立评审人。 |
| `task approve ID [SHA]` | 负责人验收已评审的高风险任务。托管项目须提供准确提交号。 |
| `task reject ID REASON` | 从验证或评审退回任务。托管项目需负责人。 |
| `task invalidate ID REASON` | 使结果与下游工作失效。托管项目需负责人。 |
| `task cancel ID REASON` | 试点负责人取消任务。 |
| `task block ID REASON` | 设置暂停原因，用 task unblock ID 解除。托管项目需负责人。 |
| `task unblock ID` | 解除手动阻塞，托管项目需负责人。 |
| `task priority ID PRIORITY` | 负责人设置 P0 至 P3 优先级。 |

## 工程制品管理

| 命令 | 说明 |
|---|---|
| `artifact migrate preview` | 预览迁移。 |
| `artifact migrate apply` | 所有者初始化登记表。 |
| `artifact register FILE` | 所有者登记草稿。 |
| `artifact list` | 列出最新修订。 |
| `artifact show ID` | 查看元数据。 |
| `artifact revise ID FILE` | 所有者追加修订。 |
| `artifact history ID` | 列出修订历史。 |
| `artifact diff ID REV1 REV2` | 比较文档快照。 |
| `artifact validate` | 检查快照、引用与当前来源。 |
| `artifact export ID REV` | 输出指定修订文档。 |

## 人工评审手册

| 命令 | 说明 |
|---|---|
| `artifact submit ID REV [NAMES...]` | 所有者提交草稿。 |
| `reviews pending` | 列出开放评审，可按角色密钥筛选。 |
| `reviews show REVIEW` | 查看评论和投票。 |
| `reviews history ID` | 查看制品评审历史。 |
| `reviews comment REVIEW FILE` | 添加评论或回复。 |
| `reviews resolve REVIEW COMMENT` | 解决自己的评论。 |
| `reviews approve REVIEW REV` | 批准指定修订。 |
| `reviews request-changes REVIEW FILE` | 请求修改并关闭。 |
| `reviews reject REVIEW REASON` | 拒绝本次修订。 |
| `reviews defer REVIEW REASON` | 记录暂缓。 |

## 本机评审控制台

| 命令 | 说明 |
|---|---|
| `serve [--port NUMBER]` | 启动仅限本机的认证评审服务。 |

## 需求工程

| 命令 | 说明 |
|---|---|
| `requirements list` | 列出分类文档。 |
| `requirements tree` | 显示父级关联。 |
| `requirements validate` | 检查批准和匹配情况。 |
| `requirements coverage` | 查看文档和任务缺口。 |
| `requirements impact ID` | 列出后代与受影响任务。 |
| `requirements export-srs FILE` | 生成已批准的规格。 |

## 架构治理

| 命令 | 说明 |
|---|---|
| `architecture list` | 查看模型与架构决定。 |
| `architecture diagram ID` | 生成 Mermaid 图。 |
| `architecture coverage` | 查找缺口和无效模型。 |
| `architecture validate` | 检查已批准模型。 |
| `architecture conformance` | 检查模型与 Python 导入。 |

## 详细设计

| 命令 | 说明 |
|---|---|
| `design list` | 查看当前设计。 |
| `design validate` | 要求完整的已批准绑定。 |
| `design coverage` | 报告缺口与错误。 |
| `design interfaces ID` | 查看关联操作。 |
| `design compatibility ID REV1 REV2` | 比较接口契约。 |
| `design propose-tasks ID` | 起草实现范围。 |
| `design bind TASK ID` | 所有者将任务绑定到批准的 LLD。 |

## 追踪与影响分析

| 命令 | 说明 |
|---|---|
| `trace forward ID` | 列出下游节点。 |
| `trace backward ID` | 列出上游节点。 |
| `trace matrix` | 列出需求对应输出。 |
| `trace gaps` | 检查过期或孤立记录。 |
| `trace export FILE` | 导出图关系。 |
| `impact ID REV` | 预览当前修订影响。 |
| `impact compare ID REV1 REV2` | 比较修订及当前影响范围。 |

## 验证工程

| 命令 | 说明 |
|---|---|
| `verification plan ID` | 查看需求验证计划。 |
| `verification cases` | 列出用例。 |
| `verification record CASE REV SHA OUTCOME NOTE` | CI 登记 passed、failed 或 skipped。 |
| `verification coverage` | 统计检查覆盖。 |
| `verification gaps` | 查找未完成映射。 |
| `verification defects` | 查看失败与复测。 |
| `verification report` | 查看就绪状态和历史。 |

## 生命周期编排

| 命令 | 说明 |
|---|---|
| `lifecycle init PROFILE` | 所有者固定内置或 YAML 配置。 |
| `lifecycle status` | 显示配置与进度。 |
| `lifecycle validate` | 校验结构和摘要。 |
| `lifecycle gates` | 重新计算阶段就绪状态。 |
| `lifecycle readiness` | 读取阶段、阻塞项及版本快照。 |
| `lifecycle readiness export FILE` | 在项目外创建只读 HTML 报告。 |
| `lifecycle advance STAGE` | 所有者记录当前阶段证明。 |
| `lifecycle except STAGE KIND REASON` | 所有者记录可选例外。 |
| `lifecycle history` | 查看推进历史。 |

## 项目独立性

| 命令 | 说明 |
|---|---|
| `assessment [ARCHIVE DIGEST]` | 查看任意托管项目的生命周期证据。 |

## 隔离接入

| 命令 | 说明 |
|---|---|
| `project inspect REPO` | 检查已提交源码 |
| `project init-config REPO FILE` | 生成草案 |
| `project validate FILE` | 校验输入 |
| `project preview FILE` | 审核指纹 |
| `project onboard FILE FINGERPRINT` | 安装隔离副本 |
| `project status` | 显示接入记录 |

## 鉴定场景

| 命令 | 说明 |
|---|---|
| `scenario validate FILE` | 校验计划 |
| `scenario preview FILE` | 查看输入 |
| `scenario run FILE OUTPUT` | 启动 |
| `scenario status OUTPUT` | 读取状态 |
| `scenario resume OUTPUT [ARCHIVE DIGEST]` | 继续 |
| `scenario report OUTPUT` | 生成报告 |
| `scenario compare LEFT RIGHT` | 比较缺口 |

## 项目标识与规模

| 命令 | 说明 |
|---|---|
| `project identity` | 查看标识和迁移指纹 |
| `project migrate FINGERPRINT` | 所有者启用证据绑定 |
