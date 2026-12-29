# 托管工程流程

## 托管工程

托管模式适用于本地 Git 仓库中按版本管理的工程任务。只需要安排项目进度时，可先[体验规划试点](quick-start.md#运行规划试点)。两个流程使用不同的根目录。导入托管基线后，任务分派、评审和验收遵循托管规则。

## 信任边界

协调端及其文件系统必须可信。Git 工作树分离工作文件，但共享仓库元数据、钩子和主机权限，无法隔离恶意进程。仅用 `run` 和 `collect` 执行经过审查的程序。对不可信变更，请使用独立沙箱或隔离的 CI 执行环境，禁止访问协调状态、密钥、私有文件和发布凭据。策略文件与验证程序应由执行者以外的角色维护。密钥验证仅能证明持有相应的本地权限。能直接写入状态文件或命令行程序的人可以绕过这些控制。

GitHub 导入结果仅供提案。随仓库提供的 CI 工作流测试 InfraFrontier 自身。目标项目的 CI 须提供独立证据。InfraFrontier 记录审批、上线和回退决策，生产环境操作由发布人员负责。

## 初始化托管项目

选用已初始化 Git 的新协调目录。将 `.project/` 和产物归档一起备份到执行者无权访问的持久存储中。所有命令使用同一协调目录。请勿提交日志、密钥、工作树和报告。如需对管理状态进行版本控制，请另行保存。向活动源码分支提交管理文件会改变基线。

```sh
IF="$PWD/infrafrontier"
ROOT=/path/to/project
KEYS=/private/path/outside/project
mkdir -m 700 "$KEYS"
"$IF" --root "$ROOT" init "My AI infrastructure project"
mv "$ROOT/.project/owner.key" "$KEYS/owner"
manage_project() {
  "$IF" --root "$ROOT" --owner-key "$KEYS/owner" "$@"
}
manage_project bootstrap generic
```

将 ROOT 与 KEYS 替换为实际路径。不指定配置时默认使用 `generic`。其他可选配置包括 serving、framework、compiler、runtime、driver、simulator、kernel 和 collectives。初始化保留已有文件。检查项目配置、策略、模板、技能和输入锁文件。如果有意修改输入，请在负责人审核下更新 `.engineering/inputs.lock.yaml` 中对应的 SHA-256。导入基线前先提交已安装的文件。InfraFrontier 本身应放在独立的仓库副本中。

```sh
manage_project baseline /path/to/reviewed-baseline.yaml
manage_project enroll verifier ci "$KEYS/verifier"
manage_project enroll reviewer review "$KEYS/reviewer"
manage_project enroll operator release "$KEYS/operator"
"$IF" --root "$ROOT" trace
"$IF" --root "$ROOT" plan
```

将各角色密钥分别私下交给相应保管人。每个密钥路径必须是新路径，备份单独保管。后续命令示例中的密钥路径应改为对应操作者保管的实际路径。`manage_project` 仅用于负责人操作。执行者只需访问任务契约和分配的工作树。

## 基线与计划

使用稳定编号。基线文件包含需求、里程碑和任务，还可包含决策和容量设置。参阅[纯软件推理服务示例](../../../examples/serving/baseline.yaml)，了解如何定义预发布环境资源池。下文的编号仅用于演示，请替换为实际基线中的编号。

- 每项需求包含数字版本、负责人、来源、场景、架构决策记录、契约、验收文本以及检查项与环境的映射。所有关联任务都会继承该需求的全部检查。范围不同的需求应拆开。数值越小越好的基准测试须指定已批准的负载、样本数、单位和上限。
- 任务关联需求和里程碑。可选字段包括 deps、decisions、component、phase、epic、feature、priority、subtasks、hours、needs、risk、autonomy 和 budget。写入路径相对目标仓库，仅可在批准的范围内提交源码变更。
- R3、R4 独立评审后还须负责人批准。策略字段 `r4_environments` 指定 R4 额外必需的验证环境。缺少该字段的旧策略仍要求硬件验证。若检查面向硬件，须在基线中声明 `capacity.devices` 并在任务中声明 `needs.devices`。策略定义受保护路径和关键路径。Python 架构检查器执行静态导入规则。动态加载和其他语言需要项目专用检查。
- L0 禁止分派，L1 需要可信负责人处理提交，L2 允许本地候选提交。L3、L4 不会自动合并或部署。项目策略限制任务权限，默认上限为 L2。
- 使用 `workflow greenfield`、`workflow brownfield`、`workflow feature`、`workflow bugfix`、`workflow optimization` 或 `workflow bootstrap` 查看步骤。分派前运行 `next`。托管项目通过 `dispatch` 或 `run` 分派，试点才使用 `claim`。
- 负责人可用 `iteration ID JSON`、`capacity NAME COUNT`、`task priority ID P0`、`risk ID TEXT` 和 `reschedule M1 YYYY-MM-DD` 安排工作。迭代预算用于约束计划。

## 决策与变更管理

基线决策需要问题、负责人和期限。用 `manage_project decide D1 1 approve "rationale"` 批准，也可将 `approve` 换为 `reject` 或 `defer`。拒绝后保持阻塞并递增决策版本。重开决策会作废受影响的结果。托管项目禁用试点的自由文本决策命令。

对已有需求运行 `change propose CR1 proposal.yaml`。提案包含需求编号、下一版完整定义、理由及回退方案。待决提案会阻塞受影响的任务和下游工作。先安全回收运行中的任务。用 `change amend CR1 replacement.yaml` 递增提案版本。负责人可执行 `change approve CR1 2`、`change reject CR1 2` 或 `change withdraw CR1 2`。批准时复核基线、重置相关结果并推导新检查项。拒绝时保留原需求，独立任务可继续。

## 分派和恢复

```sh
"$IF" --root "$ROOT" --json dispatch T01 worker-1
"$IF" --root "$ROOT" checkpoint T01 LEASE_ID "reproducer and remaining work"
"$IF" --root "$ROOT" finish T01 LEASE_ID
```

分派会创建分离 HEAD 的 Git 工作树，并合入已验收的依赖提交。查看返回的路径、基线、输入提交和过期时间。将 LEASE_ID 替换为实际租约编号。在全部候选评审完成前，保持协调端 HEAD 位于原基线。结束任务前，在工作树中仅提交预期文件。工作树未清理、修改受保护文件或租约过期都会阻止提交。依赖合并冲突须手动解决，重试前请检查保留的工作树。

也可以对就绪任务运行一次 `run T01 worker-1 -- EXECUTABLE ARG...`。进程从 `INFRAFRONTIER_TASK` 读取 JSON 格式的任务，在分配的工作树中运行，L2 下应自行提交工作。输出写入本地执行日志。命令使用当前账号权限，工具不会自动选择编码服务。

失败后检查 `status`、日志和工作树。租约过期后禁止提交，资源仍保持预留，直至人工确认执行者已经停止。负责人依次执行 `recover T01 "observations"` 和 `task resume T01`，然后重新分派。每次尝试都会新建工作树，请从旧路径手动恢复有用改动。尝试次数受预算限制。外部变更推进了基线时，先审核新版本，再用 `reconcile OLD_FULL_SHA` 协调。此操作会使所有当前任务结果失效。工作树和产物会保留供检查。

### 具名运行时

在可信的本地项目中，将 InfraFrontier 仓库的 `examples/runtimes.yaml` 复制到 `$ROOT/.project/runtimes.yaml`。启用前先审核服务地址和检查程序，仅为选定的运行时设置 `enabled: true`。通过父进程环境变量提供凭据。DSH 需要在同一 Python 环境中执行 `python3 -m pip install -r requirements-dsh.txt`。Codex 需要安装并登录 CLI。原生适配器仅使用 Python 标准库。

```sh
"$IF" runtime list
"$IF" --root "$ROOT" runtime doctor native
"$IF" --root "$ROOT" --runtime native run T01 worker-1
"$IF" --root "$ROOT" runtime inspect T01
"$IF" --root "$ROOT" --runtime dsh run-ready
```

以上命令分别演示独立操作。`run-ready` 在并行名额空出时重新检查任务就绪状态。遇到失败或 L1 移交时停止领取新任务，等待正在执行的任务完成。可显式指定运行时，也可设置 `default_runtime`。`--` 后的命令仍使用原有的程序执行方式，不能同时指定 `--runtime`。

具名智能体保留未提交的修改。L2 及以上由协调器检查路径、生成本地提交并按既有流程送验。L1 必须由负责人接手。发生失败时，请先检查执行记录和保留的工作树，再由负责人恢复任务。新尝试使用新的租约和会话。

模型服务会收到任务及仓库上下文。工作树共享 Git 元数据，程序使用当前账号权限。请将凭据及独立评审系统与执行环境隔离。SDK 历史可能包含敏感源码和工具输出，请限制对 `.project/artifacts/runtimes/` 的访问。

### 协调多个运行时

将以下字段合并到私有 runtimes.yaml 的 execution 部分。分别启用对应的运行时，并将任务编号替换为当前基线中的任务。

```yaml
execution:
  routes: {T01: native, T02: dsh}
  max_parallel_tasks: 2
  max_tasks_per_run: 4
  checkpoint_seconds: 120
```

分派前可为指定版本的需求保存经审核的说明。将文件参数换成单个短横线即可删除说明。具名工作进程可能将内容发给外部服务，请勿包含密钥等敏感信息。

```sh
manage_project guidance FR-01 1 ./reviewed-note.txt
"$IF" --root "$ROOT" coordinate plan
"$IF" --root "$ROOT" coordinate run
"$IF" --root "$ROOT" runtime diagnose T01
```

plan 预览下一批任务。run 重新检查就绪条件，只分派已配置的任务。遇到失败或需要负责人接手时停止领取新任务。仍须独立验证和评审。正数间隔为本地具名工作进程启用定期快照，设为零即可关闭。恢复前请检查保存的摘要和补丁。详见[协调和恢复](../../design/execution.md)。

### 审阅拆分提案和运行结果

导入基线之前，可按独立写入路径将任务拆分为多个子任务。请选择新的输出文件名。负责人导入前应检查每个子任务的依赖、继承的检查项和预算。

```sh
"$IF" decompose baseline.yaml T01 > proposed.yaml
```

以私有文件导出一条有效说明。导入前请审阅内容并核实来源。将 TARGET 和 TARGET_OWNER 分别设为目标项目和负责人密钥路径。替换目标需求编号、版本及 REVIEWED_SHA256，使用已审阅的载荷摘要。导入将替换该需求的现有说明。

```sh
umask 077
manage_project guidance-export FR-01 > guidance.json
"$IF" --root "$TARGET" --owner-key "$TARGET_OWNER" guidance-import FR-02 1 guidance.json REVIEWED_SHA256
```

如需自适应选择，请将以下字段合并到私有运行时配置中。在两个候选运行时均积累足够的匹配结果之前，默认选择第一个。分派前请阅读[指标说明](../../design/improvement.md)并查看计划。

```yaml
execution:
  routes: {T01: [native, dsh]}
  minimum_outcomes: 3
```

```sh
"$IF" --root "$ROOT" --json performance
"$IF" --root "$ROOT" coordinate plan
```

### 将工作移交至新尝试

使用 snapshot 选项保存当前范围内的修改，包括未被忽略的新文件。请使用返回的快照摘要。恢复前，负责人须确认工作进程已停止并检查副作用。以下命令演示保存检查点以及之后的重启操作。

```sh
"$IF" --root "$ROOT" checkpoint T01 LEASE_ID "partial implementation" snapshot
"$IF" --root "$ROOT" runtime history T01
manage_project recover T01 "worker stopped and side effects inspected"
manage_project handoff T01 LEASE_ID "preserve copy semantics and handle empty inputs" SNAPSHOT_SHA256
"$IF" --root "$ROOT" --runtime native run T01 worker-2
```

省略摘要时，系统会采集已停止工作树的当前内容。移交后，任务重新排队，无需再执行 `task resume`。负责人可以使用密钥执行 `discard-handoff TASK LEASE_ID`，取消待恢复的移交。在验证或评审阶段，不带摘要的移交会将干净且版本一致的候选提交退回修复，清除原有验收证据。负责人备注将提供给下一位执行者，请勿写入密钥。

原生运行时可在 `runtimes.native.checks` 配置可信命令，在 `repair_checks` 列出检查名，将 `max_repairs` 设为较小的正整数以允许失败后继续修复。若修复次数为零，配置的检查失败时停止执行。通过本地检查后仍需独立 CI 验证。检查失败的输出可能发送给模型。

### 远程执行与 GitHub

使用 [SSH 工作节点](../../design/remote.md)时，请在已批准的基线中声明节点，并单独配置远端执行程序。使用 `next remote` 预览可执行的远程任务。连接中断时，请先确认远程进程已经停止，再恢复租约。

[GitHub 集成](../../design/github.md)为可选功能。议题同步只产生提案。基线配置了 GitHub 策略的项目需要 CI 角色提供匹配的 Actions 运行记录和独立证据清单。

## 离线仪表盘

生成仪表盘并打开命令输出的 HTML 文件。Dependencies 可聚焦单个任务或显示里程碑关键路径。Performance 可比较当前周期的验收率、执行耗时、从分派到验收的耗时和令牌用量。更新后重新运行此命令。

```sh
"$IF" --root "$ROOT" dashboard
```

在 Recovery 中准备请求之前，请确认工作进程已停止并检查其副作用。下载 JSON 文件，核对任务、租约、操作和备注，将 REQUEST_FILE 设为文件路径。请勿在浏览器中输入密钥。

```sh
manage_project apply-recovery "$REQUEST_FILE"
"$IF" --root "$ROOT" dashboard
```

重新加载生成的页面。恢复操作会将任务暂停。若要复用已保存的草稿，请检查补丁后使用新的移交请求重复上述步骤。过期的请求需要重新生成。详见[离线操作指南](../../design/operations.md)。

## 运行检查

使用 health 检查协调器故障，使用 metrics 导出 Prometheus 指标。集成后运行 release-check 核验本地证据。检查未通过时退出码为 2。发布授权和实际部署须分别执行。权限设置和恢复步骤见[运维指南](../../design/operations.md)。

```sh
"$IF" --root "$ROOT" health
"$IF" --root "$ROOT" metrics
"$IF" --root "$ROOT" release-check
```

如果已配置 NVIDIA 工作节点，请在调度前核对[远程设备清单](../../design/remote.md)。将 lab 替换为基线中的节点名。检查不会改变任务队列。

```sh
"$IF" --root "$ROOT" runtime gpu-inventory lab
```

## 独立验证证据

恢复前可用 `runtime diagnose TASK` 对照当前租约、工作树和最近事件。该命令无法确认进程是否停止。

使用[领域检查](../../design/domain-checks.md)时，请在已批准的需求中为检查项指定验证规则，并在采集计划中使用同一规则。检查程序只输出一个 JSON 对象，协调器在签认结果时会再次验证。

使用干净的仓库副本，将审核过的检查计划放在副本之外。下面以 CI 契约检查为例，请按项目实际情况替换检查名、环境、版本和命令。运行 `collect CHECKOUT PLAN OUTPUT` 执行参数数组中的命令、保留日志并生成新清单。检查失败时必须返回非零退出码。退出码为零时，执行器无法判断测试是否被跳过。检查计划属于可信的可执行输入，切勿直接执行来自工作进程或议题的计划。

```yaml
revision: "FULL_GIT_SHA"
requirements: {FR-01: 1}
checks:
  contract:
    environment: ci
    argv: [python3, -m, unittest, tests.test_contract]
    seconds: 120
```

为输出选择新路径。例如将 CHECKOUT 指向干净的候选目录，运行 `"$IF" collect "$CHECKOUT" plan.yaml candidate.json`。外部清单的每项检查须包含环境、运行编号、值为 pass 的结果、可读的产物路径和 SHA-256。硬件检查需要设备与驱动标识。基准检查需要负载、单位、样本数和实测值。独立 CI 须确认元数据与实际运行一致。协调端核对所声明的值和归档完整性。

```sh
"$IF" --root "$ROOT" --actor-key "$KEYS/verifier" attest T01 candidate.json
"$IF" --root "$ROOT" --actor-key "$KEYS/reviewer" review T01 FULL_GIT_SHA
```

R3 和 R4 还要求负责人运行 `task approve T01 FULL_GIT_SHA`。验收前可用 `task reject T01 "reason"` 退回，验收后可用 `task invalidate T01 "reason"` 作废结果。

## 集成与发布

在目标仓库合并已评审提交，保留提交祖先关系。在集成后的 SHA 上重跑所需检查。集成文件包含 `revision` 和 `tasks`，后者将各任务编号映射到该 SHA 的完整证据清单。协调端应能访问证据文件。

```sh
"$IF" --root "$ROOT" --actor-key "$KEYS/verifier" integrate integrated.json
"$IF" --root "$ROOT" --actor-key "$KEYS/operator" release v1 rollout.yaml
"$IF" --root "$ROOT" --actor-key "$KEYS/operator" close v1 "observations"
```

上线文件需指定 revision、值为 pass 的 scenario、rollback、monitor 和 stop。若操作者执行了回退，应使用 `rollback v1 "observations"` 记录结果。回退会清除当前集成授权，再次发布前须重新验证集成版本。保留集成证据，并查看 `.project/reports/trace.json` 中的追溯索引。托管看板提供 Trace（追溯）、Changes（变更）、Workers（执行者）和 Releases（发布）视图。

## 评估

```sh
make test
./infrafrontier scorecard evaluations/simulated.yaml
```

可选示例命令 `make example-transfer` 重放异步搬运轨迹，与项目验证相互独立。评分表对比负载和执行环境一致的组别。请用实测数据替换模拟计数。评分达标不能授权发布。

## 开始下一周期

协调端 HEAD 处于已集成版本且发布已关闭后，负责人可执行 `cycle RELEASE_ID NEXT_BASELINE.yaml`。系统归档上一周期的需求、任务、变更、决策和里程碑，保留角色注册表、发布历史与审计事件。新周期针对当前 Git 版本导入完整且已审核的基线。尚未关闭或已回退的发布不能用于启动新周期。

## 生产环境资格检查

请分别执行以下命令。初次检查会列出缺失的证据。完成集成并关闭预发布环境的发布记录后，在项目外选择新的私有备份目录。独立保存返回的清单摘要。最终评审时提供实测数据。退出码 2 表示证据不足，报告不能授权部署。详见[版本指南](../../design/releases.md)。

```sh
"$IF" --root "$ROOT" qualify
manage_project backup "$ARCHIVE"
"$IF" restore-check "$ARCHIVE" "$MANIFEST_SHA256"
"$IF" --root "$ROOT" qualify "$ARCHIVE" "$MANIFEST_SHA256" "$MEASURED_PILOT"
```

## 外部发布与密钥保管

前面的 `close` 示例适用于未配置部署映射的计划。配置映射时请遵循[预发布交接与恢复演练](qualification.md)。先验证控制器回执再登记。角色密钥轮换、撤销和工作进程恢复详见[运维手册](operations.md)。
