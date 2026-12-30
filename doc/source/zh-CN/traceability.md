# 追踪与影响分析

## 浏览关系图

边由输入指向依赖输出。节点使用制品编号、task:T01、commit:SHA、evidence:DIGEST、integration:SHA 和 release:TAG。控制台 Trace 页通过 GET `/api/v1/trace` 获取数据，选择节点并沿边查看邻居。不带参数的 trace 仍返回托管需求映射。

```sh
./infrafrontier --root "$ROOT" trace forward FR-01
./infrafrontier --root "$ROOT" trace backward task:T01
./infrafrontier --root "$ROOT" trace matrix
./infrafrontier --root "$ROOT" trace gaps
./infrafrontier --root "$ROOT" trace export "$OUTPUT"
```

导出到项目外新的 JSON、CSV 或 HTML 文件，按私有资料管理。缺口包括孤立节点、缺少批准和过期依赖。关系图展示当前周期及保留的发布关联。历史核查请查看制品历史、评审事件和周期归档。

## 修改已审核输入

```sh
./infrafrontier --root "$ROOT" impact FR-01 1
./infrafrontier --root "$ROOT" impact compare FR-01 1 2
```

编辑修订 1 前预览，登记修订 2 后再比较。比较显示变化字段与当前依赖闭包。修改已批准制品前停止相关进程。登记后暂停依赖任务，被拒绝时保持暂停直到替代版本获批。批准后下游评审失效、受影响任务重置，相关集成证据清除。按依赖顺序修订下游文档，重新绑定 LLD 并收集新证据。无关批准保留，执行需求仍需单独批准变更请求。

已有登记自动获得图导航。依赖该图前先检查已有缺口。影响分析仅涵盖已声明的关系。
