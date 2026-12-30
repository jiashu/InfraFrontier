# 实战教程

## 从空目录完成本地发布

从安装好 Git 和基础依赖的 InfraFrontier 根目录开始。在同一终端运行前两段。新的临时父目录可避免覆盖旧工作。此示例创建本地 Git 历史和私有测试凭据，角色均为模拟。

```sh
LAB=$(mktemp -d)
IF="$PWD/infrafrontier"
python3 examples/reference/demo.py "$LAB/run"
ROOT="$LAB/run/project"
"$IF" --root "$ROOT" status
"$IF" --root "$ROOT" --json performance
"$IF" --root "$ROOT" release-check
"$IF" --root "$ROOT" dashboard
```

预期 T01 状态为 Done，有一次提交且已验收，本地集成的 ready 为 true。打开输出的 HTML 路径。Trace 中 FR-01 应为版本 2，Releases 中 example 应已关闭。查看[可执行教程](../../../examples/reference/demo.py)了解每步的角色。

```sh
"$IF" --root "$ROOT" --owner-key "$LAB/run/owner" backup "$LAB/archive" > "$LAB/meta.json"
DIGEST=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["manifest_sha256"])' "$LAB/meta.json")
"$IF" restore-check "$LAB/archive" "$DIGEST"
rc=0
"$IF" --root "$ROOT" qualify "$LAB/archive" "$DIGEST" > "$LAB/readiness.json" || rc=$?
test "$rc" = 2
python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert r["checks"]["recovery"] and not r["ready_for_review"]; print(r["missing"])' "$LAB/readiness.json"
```

演练验证临时仓库。资格检查仍应列出七项缺口。对照[关卡定义](qualification.md)。实际备份的摘要应独立保存。检查期间请保持实验目录私有。

## 规划一次 Python 变更

继续使用上述实验目录。此练习创建基线草案，并用两个 Python 文件演示模块归属。它不会向已完成的项目导入计划。

```sh
mkdir -p "$LAB/src/pkg"
printf 'from . import codec\n' > "$LAB/src/pkg/api.py"
printf 'def encode(x): return bytes(x)\n' > "$LAB/src/pkg/codec.py"
python3 - "$LAB/base.yaml" <<'PY'
from pathlib import Path
import sys, yaml
data = yaml.safe_load(Path("examples/reference/baseline.yaml").read_text())
data["tasks"]["T01"].update(title="Implement codec", paths=["pkg/api.py","pkg/codec.py"])
Path(sys.argv[1]).write_text(yaml.safe_dump(data))
PY
"$IF" decompose "$LAB/base.yaml" T01 > "$LAB/split.yaml"
"$IF" --root "$LAB/src" advise imports "$LAB/split.yaml" > "$LAB/proposed.yaml"
cat "$LAB/proposed.yaml"
```

T01-01 现在依赖 T01-02。拆分保留原前置依赖，并将下游对原任务的依赖扩为所有子任务。检查标题、检查项和预算。每个子任务继承一份尝试预算，并须独立满足所分配的需求。必要时拆分契约。静态导入分析无法发现生成代码或动态加载关系。

## 接入 PyPTO 与 Simpler

以下为可选示例，不作为平台发布的必要条件。

使用可信 Git 仓库。将 PYPTO、SIMPLER 指向[记录结果](../../../evaluations/onboarding-summary.json)中对应版本的本地根目录。程序会执行已提交 HEAD 中的 Python 代码，请先审核源码并使用隔离账号。

```sh
git -C "$PYPTO" rev-parse HEAD
git -C "$SIMPLER" rev-parse HEAD
python3 -m evaluations.rehearsal "$PYPTO" "$SIMPLER"
python3 -m evaluations.onboarding "$PYPTO" "$SIMPLER"
```

**PyPTO。** 模块演练修改生成器的副本。完整检出演练保留受保护的测试生成器，在 python/pypto 下新增辅助模块。记录版本的 512 项有限探测中，初始失败 113 项，归一化后全部通过。推广结论前需检查行数保留和列对齐行为。

**Simpler。** 在 python/simpler 中新增诊断序列化模块，针对 16 种异常检查嵌套原因与任务标识。初始失败代表功能尚不存在。请选择包含 python/simpler/errors.py 的仓库。

两种演练均使用临时工作树、确定性工作进程、模拟评审和回滚演练。完整工作树不含子模块内容。实际接入时选择 compiler 或 runtime 配置，检查保护路径，在独立 CI 中定义上游构建并另行验证设备行为。

## 比较原生适配器和 DSH

每次使用新的输出目录。脚本用例需要绑定回环 HTTP 服务的权限，并提供已知答案。真实适配器负责处理响应和提交修改。

```sh
python3 -m pip install -r requirements-dsh.txt
python3 -m evaluations.pilot "$LAB/pair" --matched-pair --case alignment --repeats 1
```

实测前私下复制[模板](../../../examples/runtimes.yaml)。只启用 native 和 dsh，设置相同模型、端点及所需凭据环境变量。以下预检只核对本地配置并输出试验次数。

```sh
python3 -m evaluations.pilot "$LAB/live" --live-config "$CONFIG" --matched-pair --case alignment --repeats 1 --preflight
```

去掉 --preflight 会发出提示、可能产生费用并在本地执行生成代码。仅在已批准配额的隔离环境中操作。检查 trials.jsonl 和 summary.json 中的失败项与令牌覆盖情况。每项仍使用模拟评审。[之前的 72 次试验](../../../evaluations/matched-summary.json)使用固定响应，只衡量适配器集成。
