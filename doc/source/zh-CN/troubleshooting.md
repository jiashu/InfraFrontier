# 故障排查

## 常见问题

| 现象 | 排查方法 |
|---|---|
| 没有就绪任务 | 查看 `status`、`dependencies` 和 `blockers`。核对里程碑承诺、决策、资源和写入路径。 |
| 看板进度过期 | 在同一项目根目录下运行 `dashboard`，重新打开输出的文件。 |
| 执行者意外停止 | 先检查工作树和日志。有租约的任务按[托管恢复流程](managed-workflow.html#dispatch-and-recovery)处理。 |
| 证据被拒绝 | 对照当前追溯记录，核对 SHA、需求版本、检查项名称、环境、产物路径和摘要。 |
| 示例目录已存在 | 保留旧目录供检查，选择一个新目录。 |

## 恢复看板

如果状态写入成功但报告生成失败，请先核对状态再重试。将 PATH 替换成项目根目录，打开最后输出的路径。

```sh
./infrafrontier --root PATH status
./infrafrontier --root PATH validate
./infrafrontier --root PATH dashboard
```

## 解除任务阻塞

一般的前置依赖等待会使任务停留在 Backlog。若状态为 Blocked，请用 `blockers` 查看具体原因。决策交由相应负责人处理。发生资源冲突时，等待运行中的任务释放资源。`task unblock ID` 只能解除手动阻塞。

## 恢复托管执行者

如果原执行者仍可能写入文件，请勿再次分派。按[分派和恢复](managed-workflow.html#dispatch-and-recovery)操作，确认交接无误后再处理原工作树。
