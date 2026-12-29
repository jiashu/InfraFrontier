# 项目组合与运维手册

## 协调两个项目

为每个项目准备独立托管目录并按[基线流程](managed-workflow.md#初始化托管项目)初始化。此例假定 compiler/T02 需要 runtime/T01 已验收的结果。在各项目私有 .project/runtimes.yaml 中设置运行时路由。组合文件列出可参与资源分配的任务。

```yaml
projects:
  compiler: ../pypto
  runtime: ../simpler
capacity: {agents: 3, devices: 2}
requires:
  compiler/T02: [runtime/T01]
routes: [compiler/T02, runtime/T01]
```

相对路径以组合文件为基准。运行中和已过期但未收回的租约均计入共享容量，各项目本地限制同时生效。依赖环、重复目录或未知引用将导致验证失败。规划可省略 routes，执行时必须显式指定。

```sh
./infrafrontier --json fleet plan "$PORTFOLIO"
./infrafrontier --json fleet status "$PORTFOLIO"
```

检查 waiting、running、free、batch 和 after_batch。审核目标项目及允许的工作进程后再执行一次分配。

```sh
./infrafrontier --json fleet run "$PORTFOLIO"
./infrafrontier --json fleet status "$PORTFOLIO"
```

运行时任务须达到 Done，编译器任务才能执行。另行传递已批准的源码或制品。上游决策变化时复核下游证据。组合调度不会自动复制提交或使其他项目结果失效。本地预算可能缩小批次。锁冲突可能表示另一次组合调用仍在运行。

各项目将最近启动记录保存在 .project/artifacts/fleet.json。中断后若状态为 dispatching，应先调查。inspect 表示批次报告错误，returned 表示协调器已返回。验收结果以任务状态为准。再次运行使用当前待办和租约。

## 远程工作端与设备预留

在托管基线中定义节点清单，并为已有任务添加 node 和 needs。设备编号采用字符串。共享资源池中每台物理主机只分给一个项目。

```yaml
nodes:
  lab: {slots: 2, devices: ["0", "1"]}
```

```yaml
node: lab
needs: {agents: 1, devices: 1}
```

将以下内容合并到协调器运行时配置。另行核验主机密钥和非交互访问。

```yaml
runtimes:
  ssh:
    enabled: true
    hosts: {lab: lab-worker}
```

在工作端安装同版本工具和 Git，将 infrafrontier 加入 PATH。在 $HOME/.config/infrafrontier/worker.yaml 内配置经过审核的绝对命令路径。

```yaml
node: lab
slots: 2
devices: ["0", "1"]
max_seconds: 1800
command: [/opt/engineering/bin/implement-task]
```

```sh
"$IF" --root "$ROOT" runtime doctor ssh
"$IF" --root "$ROOT" runtime gpu-inventory lab
"$IF" --root "$ROOT" next remote
"$IF" --root "$ROOT" --runtime ssh run T01 worker-1
```

gpu-inventory 仅适用于已安装 nvidia-smi 的 NVIDIA 节点，核验设备顺序及执行槽位，不能证明可用显存或计算成功。SSH 传输索引中的普通文件，排除 .project，每份快照不超过 64 MiB。不支持符号链接及子模块。工作进程获取临时 Git 索引和设备可见性环境变量，不含原始历史。需在工具外落实隔离。断连后独立确认远程进程已停止。

## 复用已审阅的说明

使用源项目负责人密钥导出一条有效说明，写入新的私有文件。仅在可信目录中检索。确认来源并阅读说明后，显式批准载荷摘要。

```sh
umask 077
"$IF" --root "$SOURCE" --owner-key "$SOURCE_OWNER" guidance-export FR-01 > "$LIBRARY/copy.json"
"$IF" --root "$TARGET" advise notes FR-02 "$LIBRARY" "copy aliasing"
"$IF" --root "$TARGET" --owner-key "$TARGET_OWNER" guidance-import FR-02 1 "$LIBRARY/copy.json" "$APPROVED_DIGEST"
```

匹配时忽略负责人、来源和版本。场景、架构决策、验收描述、检查及验证规则仍须一致。排序依据查询词重合程度。导入会替换目标说明。提示和说明中不得包含密钥。

## 角色维护与事件响应

将 .project 权限设为 700，角色文件设为 600。使用调用账号拥有的普通文件。单独备份负责人密钥。轮换替换已登记人员的凭据并保留其角色。撤销会永久停用名称。若须保持服务连续，请先登记独立替代人员。

```sh
manage_project rotate verifier "$KEYS/verifier-new"
manage_project enroll verifier2 ci "$KEYS/verifier2"
manage_project revoke verifier "custodian retired"
"$IF" --root "$ROOT" health
```

上述示例使用[托管初始化](managed-workflow.md#初始化托管项目)中定义的负责人函数。停止使用旧文件。另行调查账号泄露。本地密钥管理无法保护已被控制的主机。保留审计事件并独立复核历史批准。

## 监控与恢复

health 检查运行租约过期、当前证据损坏、尝试日志不可读、缺失角色和共享目录权限。metrics 输出 Prometheus 指标。仅在导出成功后原子替换文件并监控新鲜度。当前周期性能报告与保留日志的时间范围可能不同。轮询会在项目锁内扫描日志和证据，增加频率前先测量影响。

```sh
"$IF" --root "$ROOT" metrics
"$IF" --root "$ROOT" runtime diagnose T01
"$IF" --root "$ROOT" runtime history T01
"$IF" --root "$ROOT" runtime inspect T01
```

确认进程停止，检查副作用，并对照保存的摘要、时间和路径复核修改。周期草稿可能不完整。使用[负责人移交](managed-workflow.md#分派和恢复)或[仪表盘请求](managed-workflow.md#离线仪表盘)。新尝试仍会消耗预算。备份范围见[恢复演练](qualification.md#恢复演练)。
