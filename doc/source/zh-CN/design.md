# 详细设计

## 设计契约

使用[制品描述](artifacts.md)与 design-reviewer。以下 YAML 为 runtime 组件元数据模板。首先登记直接依赖已批准[架构](architecture-review.md)的 HLD，正文说明责任、交互、容量和故障边界。

```yaml
component: runtime
interactions: Client requests an independent copy
```

登记引用该 HLD 的接口制品。每个操作需唯一名称及明确的参数、返回和错误语义。

```yaml
component: runtime
operations:
  - name: copy
    parameters: bytearray
    returns: independent bytes
    errors: MemoryError on allocation failure
```

登记引用同一 HLD 及其接口的 LLD。正文描述状态转移、资源归属、执行顺序、反例和复杂度。

```yaml
component: runtime
algorithm: Construct bytes directly from the input
data: Caller owns input and result
states: Requested to allocated or failed
sequence: Allocate, populate, return
failure: Propagate MemoryError
verification: Mutate original and compare copy
paths: [src/copy.py]
```

## 绑定任务

依次批准输入。通过 LLD L 生成任务建议。在基线中人工安排编号、里程碑、负责人及估算。建议中的 design_id 用于导入后绑定。在参考运行时项目可直接绑定 T01。

```sh
./infrafrontier --root "$ROOT" design propose-tasks L
./infrafrontier --root "$ROOT" --owner-key "$OWNER" design bind T01 L
./infrafrontier --root "$ROOT" design coverage
./infrafrontier --root "$ROOT" design validate
```

只有待办任务可绑定，组件、需求和路径条目须匹配。工作进程接收指定修订、摘要、规格和操作定义。修订后重新检查绑定。控制台 Design 页读取 GET `/api/v1/design`。未绑定任务沿用旧流程，除非生命周期策略要求设计。

## 兼容性评审

对比两个接口修订。删除操作、改变参数、返回或错误描述会被标记，新增操作单独列出。该保守文本比较仍需人工审核行为与二进制兼容性。契约变更后拒绝过期实现并更新 LLD。
