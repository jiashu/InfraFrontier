# 配置参考

## 应编辑哪个文件

以[参考基线](../../../examples/reference/baseline.yaml)、[默认策略](../../../policies/default.yaml)、[运行时示例](../../../examples/runtimes.yaml)和[项目组合文件](../../../examples/portfolio.yaml)为起点。工具与目标项目应分开存放。下文描述 v5.0.0 实际读取的输入。

| 文件 | 生命周期 |
|---|---|
| `.engineering/project.yaml` | 已安装的项目配置，提供组件默认值和推荐实践。 |
| `.engineering/policy.yaml` | 导入前设置，负责人审核后与输入锁一起提交。 |
| `.engineering/inputs.lock.yaml` | 将每个已安装路径映射到 SHA-256。先审核预期修改，再更新对应摘要。 |
| 基线 YAML | baseline 或 cycle 读取的外部审核输入。只编辑原文件不会改变已导入状态。 |
| `.project/runtimes.yaml` | 启动前读取的私有执行配置，不应纳入 Git。 |
| `.project/project.yaml` | 由命令行维护。需求修订通过变更管理处理，新基线通过 cycle 导入。 |

## 最小完整基线

在项目外保存为 baseline.yaml。为日期和设备编号加引号，避免 YAML 转换类型。编号应以字母或数字开头，仅使用字母、数字、点、下划线或短横线。

```yaml
milestones:
  M1: {goal: "Isolate a copy", criteria: "Mutation test passes", due: "2027-06-30"}
requirements:
  FR-01:
    revision: 1
    owner: runtime-lead
    source: SC-1
    scenario: Copy a byte buffer
    adr: ADR-01
    contract: copy@1
    acceptance: Mutating the source preserves copied bytes
    checks: {contract: simulator}
tasks:
  T01:
    title: Implement independent copy
    owner: implementer
    milestone: M1
    requirements: [FR-01]
    paths: [src/copy.py]
    risk: R2
    hours: 2
```

每项需求都要关联任务。任务继承关联需求的全部检查。同名检查的环境及验证规则必须一致。任务负责人不得兼任独立角色。托管里程碑导入后即纳入计划。

| 可选字段 | 含义与限制 |
|---|---|
| `priority`, `deps`, `decisions` | 默认 P1，无前置任务和决策关卡。依赖须无环。决策需要 question、owner、due。 |
| `component`, `epic`, `feature`, `phase`, `subtasks` | 用于报告和提示上下文。子任务标签不会产生可单独调度的任务。 |
| `hours`, `budget` | 工时为正整数。默认可尝试 3 次，每次 45 分钟。均不可超过策略限制。 |
| `risk`, `autonomy` | 默认 R2 和 L2。R3、R4 独立评审后还需负责人批准。实际自主级别取任务与策略中的较低值。 |
| `needs`, `node` | 默认一个智能体。资源需求为已声明池内的正整数。硬件任务必须申请设备。node 指定 SSH 节点。 |
| `capacity`, `nodes`, `github` | 顶层定义资源池、节点清单和可选的 PR 策略。默认两个智能体和一个评审名额。 |

## 策略与检查计划

通用策略的自主级别上限为 L2，最多尝试三次，单次上限 90 分钟。L0 只允许查看。L1 需要负责人提交。更高等级也不会自动合并或部署。顶层受保护路径包括测试、文档、基准与协调器输入。关键前缀要求 R4。可按路径前缀设置 forbidden_imports 检查指定 Python 导入。当前默认 r4_environments 为空，缺少该键的旧策略要求 R4 使用硬件验证。

collect 计划包含精确提交、需求版本和检查项。每项需要环境和非空 argv 列表。默认超时为 300 秒。使用验证器时，在检查项内重复已批准的规则。只输出一个 JSON 对象，标准输出和错误输出均不要混入诊断文本。参见[六类输入输出示例](../../../examples/domain-checks.yaml)。

| 验证器 | 观测数据 |
|---|---|
| numeric | values 向量与 expected 等长，容差为 atol 加 rtol 乘参考值的绝对值。 |
| ir | 图输入、节点和结果，检查允许与必需的算子。 |
| lifetime | 按序记录分配、获取、释放和回收事件。 |
| collective | 各 rank 在每个声明轮次的进度。 |
| benchmark | 工作负载、单位和原始样本。需求还需 benchmark 的 workload、samples、unit 和 maximum。 |
| hardware | 设备和驱动精确匹配，passed 为 true。另行核验数据来源。 |

## 运行时配置

将[默认停用的模板](../../../examples/runtimes.yaml)复制到协调器目录。只启用已审核的适配器。凭据存入指定环境变量。禁止内联 api_key。TLS 端点不得含凭据、查询字符串或片段。HTTP 仅限回环地址。

| 设置 | 默认值与作用 |
|---|---|
| `default_runtime` | 未设置。显式传入名称，或选取已启用的适配器作为默认值。 |
| `execution.max_parallel_tasks` | 每次调用默认并发 2 个工作进程，仍受项目总容量约束。 |
| `execution.max_tasks_per_run` | coordinate 默认等于并发上限。单次 run-ready 可能执行更多任务。 |
| `execution.routes` | 将任务编号映射到一个适配器或有序列表。预检覆盖每个候选项。 |
| `execution.minimum_outcomes` | 每个候选默认积累 3 次有结论的可比尝试后启用自适应选择。 |
| `execution.checkpoint_seconds` | 0 关闭定期草稿，正整数为具名本地工作进程启用定期保存。 |
| `max_model_calls`, `max_tool_calls`, `max_tokens` | 位于 execution 下，默认值为 40、100 和 64000。执行力度取决于适配器提供的信息。另行设置提供方配额。 |
| `usd_per_million_tokens` | 可选顶层映射，按适配器设置每百万令牌的非负综合价格。令牌数据不完整时无法比较费用。 |

原生适配器与 DSH 需要指定模型，默认读取 DEEPSEEK_API_KEY 环境变量。原生客户端使用支持工具调用及总用量的非流式对话接口。checks 只能包含审核过的 argv 数组。DSH 使用固定版本 SDK、sdk 配置和 workspace-write 模式。Codex 需要已安装并登录的命令行。SSH 使用审核过的主机别名和独立工作端配置。参见[部署与项目组合指南](operations.md)。
