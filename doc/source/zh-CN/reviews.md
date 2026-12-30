# 人工评审手册

## 指派评审人

先[登记制品](artifacts.md)。所有者在仓库外用独立私钥文件登记不同的具名评审人，根据制品类型选择角色。原有任务评审命令保持独立。

| 角色 | 制品类型 |
|---|---|
| requirements-reviewer | 需求与需求规格 |
| architecture-reviewer | architecture, adr |
| design-reviewer | hld, lld, interface |
| verification-reviewer | test-specification, test-case |
| integration-reviewer | integration, release |
| review | implementation |

描述文件可指定 `metadata.reviewers` 必需评审人名单与 `metadata.review_due` 带引号的 ISO 日期。期限用于提示。若 Git 显示名不同，用 `metadata.author` 指定作者账号。协调器拒绝与作者或负责人同名的评审。管理员须核实人员身份并隔离密钥。本地凭据无法排除别名或共享密钥。

```sh
./infrafrontier --root "$ROOT" --owner-key "$OWNER" enroll ann architecture-reviewer "$KEYS/ann"
./infrafrontier --root "$ROOT" --owner-key "$OWNER" enroll bob architecture-reviewer "$KEYS/bob"
./infrafrontier --root "$ROOT" --owner-key "$OWNER" artifact submit ARCH-001 1 ann bob
./infrafrontier --root "$ROOT" --actor-key "$KEYS/ann" reviews pending
```

## 评审指定修订

用返回的评审编号替换 RV-1。查看导出的快照，与上一修订比较。检查需求覆盖、设计备选、组件边界、故障处理和验证条件。新增阻塞评论会清除已有投票。每条阻塞评论需由评论作者解决。

```yaml
text: Explain the ownership invariant for shared buffers.
blocking: true
start: 1
end: 1
```

保存为 `comment.yaml`。文档级评论可省略起止行。用 `reply_to: C1` 回复。仅在问题解决且每名评审人独立检查后执行以下步骤。

```sh
./infrafrontier --root "$ROOT" reviews show RV-1
./infrafrontier --root "$ROOT" artifact export ARCH-001 1
./infrafrontier --root "$ROOT" --actor-key "$KEYS/ann" reviews comment RV-1 comment.yaml
./infrafrontier --root "$ROOT" --actor-key "$KEYS/ann" reviews resolve RV-1 C1
./infrafrontier --root "$ROOT" --actor-key "$KEYS/ann" reviews approve RV-1 1
./infrafrontier --root "$ROOT" --actor-key "$KEYS/bob" reviews approve RV-1 1
```

## 修订与审计

暂缓会保留开放评审。用含非空 `reason` 的 YAML 请求修改，或直接说明理由拒绝，两者均关闭本次提交。提交修正文件、登记下一修订并重新送审。旧评审标为已替代。通过新修订替换已撤销的评审人。密钥泄露后立即轮换。协调器私有状态保留决定、人员、时间和批准摘要。单独批准文档不能授权实现或发布。
