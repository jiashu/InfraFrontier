# InfraFrontier design index

For v5.0.0 start with [architecture](../source/en/architecture.md) · [系统架构](../source/zh-CN/architecture.md) and [qualification](../source/en/qualification.md) · [资格检查](../source/zh-CN/qualification.md).

Start with [implementation status](implementation-status.md) to identify what the checkout implements. The following Markdown files describe current behavior and point to code, tests and the relevant sections of the [bilingual design reference](InfraFrontier.html). The reference also includes proposed integrations and research context.

| Question | Read | Verify |
|---|---|---|
| How do I inspect blockers across lifecycle stages? | [Readiness and review evidence](../source/en/lifecycle.md) | [Readiness tests](../../tests/test_readiness.py) |
| How do I coordinate projects and qualify a revision? | [Release history and qualification guide](releases.md) | [Qualification tests](../../tests/test_qualification.py) |
| Where does state live and which fields are authoritative? | [Architecture](architecture.md) | [CLI](../../infrafrontier), [snapshot model](../../pm/model.py) |
| What makes work eligible, and how does a worker recover? | [Execution](execution.md) | [Task actions](../../pm/actions.py), [managed controls](../../pm/engineering.py) |
| How are remote devices reserved? | [SSH workers](remote.md) | [Protocol tests](../../tests/test_remote.py) |
| How does GitHub gate candidates? | [GitHub and CI](github.md) | [Gate tests](../../tests/test_github.py) |
| How do I split proposed work and evaluate runtime outcomes? | [Planning and evaluation](improvement.md) | [Workflow tests](../../tests/test_improvement.py) |
| Which runtime should execute a task? | [Runtime decision](runtimes.md) and [survey](harness-survey.md) | [Adapter tests](../../tests/test_runtimes.py) |
| How are measurements validated? | [Domain checks](domain-checks.md) | [Validator tests](../../tests/test_validators.py) |
| What proves acceptance, integration and release? | [Verification](verification.md) | [Evidence tests](../../tests/test_controls.py), [workflow tests](../../tests/test_engineering.py) |
| How do I check coordinator health and release readiness? | [Operations](operations.md) | [Gate tests](../../tests/test_operations.py) |
| Which capabilities still require another system? | [Implementation status](implementation-status.md) | [Test workflow](../../.github/workflows/validate.yml) |

For user-facing procedures see the [English manual](../user/en/user-manual.html) or [中文用户手册](../user/zh-CN/user-manual.html). Keep command syntax and examples in the user documentation.
