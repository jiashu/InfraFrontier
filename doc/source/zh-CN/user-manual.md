# 用户手册

## 规划试点

已有受管项目可直接查看[生命周期就绪度](lifecycle.md)和[人工评审指南](reviews.md)。需要引入现有仓库时，先[预览配置并创建隔离副本](onboarding.md)。

本页命令适用于规划试点。初次使用请先完成[安装](quick-start.md#安装并检查命令行工具)。[托管项目](managed-workflow.md)使用 `dispatch` 或 `run` 分派任务，再用 `attest` 和 `review` 验收。两种流程使用不同目录。

## 创建试点项目

下面创建一个已承诺的里程碑。请使用新项目目录和未被占用的密钥路径，按实际计划替换示例日期。

```sh
./infrafrontier --root work init "Runtime migration"
mv -i work/.project/owner.key "$HOME/.runtime-project-owner.key"
owner_project() {
  ./infrafrontier --root work --owner-key "$HOME/.runtime-project-owner.key" "$@"
}
owner_project milestone M1 '{"goal":"Isolate the runtime","criteria":"Replay passes on both backends","due":"2027-03-31"}'
owner_project capacity devices 1
owner_project task add T01 '{"title":"Record a reference trace","owner":"Alex","milestone":"M1","epic":"Migration","feature":"Replay","phase":"Baseline","hours":3,"checks":["trace"],"paths":["fixtures/runtime"]}'
owner_project task add T02 '{"title":"Compare both backends","owner":"Kai","milestone":"M1","hours":5,"priority":"P0","deps":["T01"],"high":true,"checks":["replay"],"needs":{"agents":1,"devices":1}}'
owner_project commit M1
owner_project iteration W1 '{"tasks":["T01","T02"],"hours":10}'
./infrafrontier --root work plan
```

负责人密钥用于授权受保护的操作。创建项目后立即将其移出工作区，禁止执行者访问。试点依赖可信的本地文件系统。能够直接修改状态文件或工具代码的人可以绕过检查。可借助独立账号、受保护分支和独立 CI 加强控制。试点核对版本和检查项名称，评审人姓名与证据引用由操作者声明。工具不会认证评审人身份、执行硬件测试或核验产物内容。

## 执行试点任务

下面演示一次成功验收。实际工作中请填写被测版本、真实的通过证据和独立评审人。

```sh
./infrafrontier --root work task start T01
./infrafrontier --root work task submit T01 abc123
./infrafrontier --root work task verify T01 '{"revision":"abc123","checks":{"trace":"artifacts/trace.log"}}'
./infrafrontier --root work task review T01 Morgan
./infrafrontier --root work next
```

对高风险任务，独立评审后状态仍为 Review。负责人执行 `owner_project task approve T02` 后才完成验收。发布需要单独授权，InfraFrontier 不执行部署。

| 操作 | 命令前缀后的参数 |
|---|---|
| 查看就绪情况 | `status`、`prioritize`、`next`、`blockers`、`dependencies` |
| 领取一项可执行的任务 | `claim WORKER` |
| 暂停或重新排队 | `task pause ID`、`task resume ID` |
| 设置或解除手动阻塞 | `task block ID --reason "waiting for trace"`、`task unblock ID` |
| 退回修复 | `task reject ID "failure details"` |
| 作废当前任务及下游证据 | `task invalidate ID "revision changed"` |
| 负责人修改任务 | `task priority ID P0`、`task revise ID '{"hours":4}'`、`task cancel ID "reason"` |
| 负责人处理决策 | `decision D1 '{"question":"Approve fallback?","owner":"Kai","due":"Before T02"}'`、`resolve D1 "approved"`、`reopen D1 "new input"` |
| 负责人调整计划 | `capacity devices 2`、`risk R1 "device delay"`、`reschedule M1 2027-04-15` |
| 重新计算与检查 | `replan`、`validate`、`dashboard`、`report daily` |

在试点中，任何非空决策结果都会解除对应限制。如果提案被拒绝，应先阻塞相关任务、修订检查条件，再记录拒绝结果。

全局选项放在子命令之前。使用 `--json` 获取项目快照。领取成功后，`claimed` 字段显示任务编号。任务定义还可包含 `component`、`subtasks`（检查点标签）及 `decisions`（已存在的决策编号）。先添加前置任务。修订任务或重开决策会作废受影响的证据，并在历史中保留旧引用。

## 阅读计划

- 就绪任务依次按继承后的优先级、最早下游截止日期、最长剩余链工时、下游任务数、等待时间和编号排序。P0 最高。未知链长排在已知链长之后。估算按未完成任务的完整工时计算。关键路径仅覆盖本里程碑，不含资源争用。
- 下一批任务会检查设备、智能体名额和写入路径冲突。验证通过时预留评审名额，评审后释放。迭代预算用于比较计划和实际进展，调度仍可选择迭代外的工作。所有执行者在同一目录分别领取任务。试点不会自动启动智能体。托管项目可以使用 `run`。恢复中断任务前先检查现场。
- 仅在所有任务均有估算时统计已验收工时。承诺基线记录当时的任务编号。新增与取消项单独列出，取消项仍计入分母。发布前请核对书面验收标准。
- 报告类型包括 `daily`、`weekly`、`management`、`engineering` 和 `milestone`。日报与周报分别覆盖过去 24 小时和 7 天。刷新时会替换 `.project/reports/` 下的文件，长期存档请另存。
- 在受保护的管理存储中备份 `.project/project.yaml`。工具使用本地文件锁，将当前记录与事件历史一起原子写入。中断后可用 `dashboard` 重建视图。文件锁无法协调不同克隆。共享报告前先检查敏感内容。

## 多项目视图与 GitHub 议题导入

```sh
./infrafrontier portfolio pilot work
./infrafrontier github-issues issues.json M1
python3 -m unittest discover -v
```

前两条命令分别需要已有的 `pilot` 和 `work` 项目，以及已导出的 `issues.json`。多项目视图写入 `portfolio.html`，其中包含本地链接。议题适配器读取 GitHub CLI 导出的 JSON 数组，字段包括 `number,title,state,labels,assignees`。输出是供负责人审核的高风险任务提案。添加前请核实负责人、估算、检查和依赖。工具不会回写 GitHub，也不会自动同步。

规划技能位于 `skills/project-management/`。向智能体提供相应的 SKILL.md 和项目根目录，确保执行者无法读取审批密钥。

## 多项目管理

用 `portfolio` 只读汇总。共享资源规划使用 `fleet plan` 加组合配置文件。核对分配建议和各项目工作进程设置后再执行 `fleet run`。直接分派可能占用组合调度之外的容量。详见[运维手册](operations.md)和[命令参考](cli.md)。
