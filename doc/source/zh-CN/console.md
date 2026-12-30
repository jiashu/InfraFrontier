# 本机评审控制台

## 启动会话

已启用生命周期的项目可在登录后选择 **Readiness**，查看阶段、阻塞项和相关修订。按[生命周期指南](lifecycle.md)核对当前版本，通过评审界面提交决定。离线报告不能提交审批。

在可信协调器账号下将可选依赖安装到命令行环境，准备含有[开放评审](reviews.md)的托管项目。

```sh
python3 -m pip install -r requirements.txt -r requirements-console.txt
./infrafrontier --root "$ROOT" serve --port 8765
```

在本机打开 http://127.0.0.1:8765/，输入已登记的评审人密钥内容。切勿在 GitHub Pages 输入密钥。用 Ctrl+C 停止服务。端口仅供本机使用。控制台使用可信工作站上的回环 HTTP。请勿远程转发或共享浏览器配置。

## 浏览器评审

```text
My reviews → Artifact → Document / Diff / Inputs
           → Comment / Block → Resolve
           → Approve revision / Request changes / Defer / Reject
```

先核对修订号与摘要。文档按纯文本显示，差异视图对比上一修订。批准前解决自己的阻塞评论，最后一票完成批准。All reviews 包含已关闭评审，Artifacts 显示历次快照，Tasks 展示依赖与证据，Overview 展示集成与发布，Audit 显示评审记录。人员登记、送审和逐行评论通过命令行完成。

切换账号前先退出。会话持续 15 分钟，刷新页面后重新登录。冲突可能表示评审有变化、输入漂移或操作未授权。刷新并检查最新状态。离线仪表盘需另行生成，不包含会话或审批控件。

## 本地接口

接口前缀为 `/api/v1/`。POST 需要准确的浏览器 Origin 与 application/json 类型。向 session 提交 key 字段，返回 user、csrf 和 HttpOnly SameSite=Strict Cookie。之后请求携带 Cookie 与值为 csrf 的 X-Review-Token。退出后服务端会话关闭。仅有效评审角色可访问，可查看项目文档并操作自己负责的评审。

```text
POST session | logout
GET  project | artifacts | reviews | audit
GET  artifacts/{id} | artifacts/{id}/revisions/{revision}
GET  reviews/{id}
POST reviews/{id}/comments
POST reviews/{id}/decisions
```

写入请求含 action、data、sha256 和 version。使用评审摘要及当前事件数。评论操作为 comment 或 resolve。决定操作为 approve、request-changes、reject 或 defer。data 包含评论字段、comment 对应的评论编号、批准用 revision 或其他决定的 reason。403 检查身份与来源，409 检查输入与状态。
