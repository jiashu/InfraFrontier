# 项目标识与规模

## 绑定协调器

项目别名可以重复。新协调器生成独立的 `project_id`。隔离接入自动要求新的候选与集成任务清单和检查日志头包含匹配标识。直接 `init` 在所有者迁移前仍支持旧式无标识证据。冲突的标识始终会被拒绝。

```sh
./infrafrontier --root "$ROOT" project identity
./infrafrontier --root "$ROOT" --owner-key "$OWNER" project migrate "$FINGERPRINT"
./infrafrontier --root "$ROOT" collect "$TREE" "$PLAN" "$EVIDENCE"
./infrafrontier --root "$ROOT" restore-check "$ARCHIVE" "$DIGEST"
```

迁移前备份证据、完成活动任务并核对标识指纹。单向更新保留历史证据并记录原状态摘要。新证据使用相同协调器采集。Git 工作树也可识别所属协调器。独立克隆需要明确指定根目录。嵌套任务清单须绑定同一项目。项目标识仅用于区分记录，不能证明运行人身份。请分开保管 CI、所有者及审核密钥。

指定已初始化根目录时恢复检查会拒绝其他项目的备份。请在中立目录独立校验历史归档。复制协调器状态也会复制其标识。独立项目应重新接入。迁移已有场景后请重新运行。

## 复现测量

```sh
python3 -m qualification.scale
python3 -m qualification.scale google-chrome
```

浏览器选项需要 Playwright 和 Chrome。合成负载包含三个项目，每个项目有 1,000 条文档元数据、500 条需求、500 项任务和 5,000 条边。五个审核会话并发读取概览。macOS Python 3.12 样本中，每项目状态占 469,547 字节，进程峰值为 174,489,600 字节，三个图共耗时 0.003 秒，生成三个看板共耗时 0.019 秒。并发读取耗时 2.47–3.16 秒。持续集成单独测量浏览器耗时。数据来自合成元数据，未包含大型附件、模型调用和生产流量。

可移植性检查在 Linux Python 3.10 上覆盖接入、标识、归档及人工审核暂停。目录测试涵盖 Python、C++、CMake、嵌套包、文档和工具路径，仅检查仓库处理，不构建各语言工具链。
