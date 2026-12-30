# 验证工程

## 定义测试

登记正式测试制品后，集成时必须满足项目覆盖条件。准备 test-specification 制品 TS，依赖已批准的 FR-01 具体修订，并设置 `metadata.strategy`。由 verification-reviewer 审批，再提交依赖 TS 的 test-case TC，元数据如下。

```yaml
task: T01
requirement: FR-01
check: contract
environment: simulator
procedure: Copy a bytearray, mutate it and compare the returned value
expected: Independent result equal to the original bytes
```

使用基线规定的任务、检查与环境。基准阈值及硬件规则保留在批准的需求验证器中。记录夹具、反例、容差与资源假设。批准前独立审查步骤。

## 记录执行

证明前批准用例。按现有 [CI 流程](managed-workflow.md) 收集并证明候选证据。CI 角色按用例修订、候选版本和租约登记结果。通过时使用证明清单中的运行编号，失败或跳过时填写观察说明。

```sh
./infrafrontier --root "$ROOT" verification plan FR-01
./infrafrontier --root "$ROOT" --actor-key "$CI_KEY" verification record TC 1 "$SHA" passed "$RUN_ID"
./infrafrontier --root "$ROOT" verification report
```

每组任务、需求与检查计一次。已定义要求当前批准用例，已执行要求全部关联用例通过或失败，已通过要求全部通过。缺失、过期或跳过均阻止完整覆盖。核实执行器实际运行全部声明的用例，共用运行编号本身无法证明这一点。

## 缺陷与复测

查看失败用例与后续观察。拒绝有缺陷的工作，修复后记录新版本和运行。修改已批准测试输入会使关联执行结果失效。控制台 Verification 页读取 GET `/api/v1/verification`。报告区分历史失败与当前状态。未登记正式测试制品的项目保留原证据门禁。
