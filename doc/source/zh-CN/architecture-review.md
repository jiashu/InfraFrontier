# 架构治理

## 准备架构基线

从[已批准需求](requirements.md)开始。先登记类型为 `adr` 的 ADR-01。元数据需要文本 context、decision、consequences 以及非空文本列表 alternatives。在正文记录成本和理由。由 architecture-reviewer 评审决定，批准后再提交模型。

将以下片段加入编号 A、类型 `architecture` 的描述文件。每项执行需求所引用的 ADR 都要由该模型覆盖。

```yaml
dependencies:
  - {id: FR-01, revision: 1}
  - {id: ADR-01, revision: 1}
metadata:
  context: Independent storage for the runtime
  components:
    - {id: client, responsibility: Request a copy}
    - {id: buffer, responsibility: Own bytes, interfaces: [copy]}
  edges:
    - {from: client, to: buffer}
  forbidden:
    - {from: buffer, to: client}
  requirements: [FR-01]
  decisions: [ADR-01]
```

组件编号必须唯一，依赖边须组成有向无环图。评审输入、接口归属、禁用方向、性能与恢复权衡。已批准修订及其精确依赖构成架构基线。旧版非结构化文档仍可读取，需登记结构化修订才能计入覆盖。

## 检查符合性

```sh
./infrafrontier --root "$ROOT" architecture diagram A
./infrafrontier --root "$ROOT" architecture coverage
./infrafrontier --root "$ROOT" architecture validate
./infrafrontier --root "$ROOT" architecture conformance
```

用 Mermaid 渲染图。控制台 Architecture 页通过 GET `/api/v1/architecture` 显示组件、依赖和缺口。validate 要求完整有效的批准模型，conformance 额外执行现有 Python 静态导入检查。在可信策略中单独配置 forbidden_imports。模型边表达设计意图。动态导入、运行时调用和其他语言需独立验证。ADR 修订后下游模型须更新并重新批准。
