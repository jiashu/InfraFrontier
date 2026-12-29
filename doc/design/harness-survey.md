# AI engineering harnesses surveyed

This research informed the adapter decision. See the [current architecture](../source/en/architecture.md) and [implementation matrix](implementation-status.md) for shipped behavior and validation limits.

29 December 2026 · Source review for InfraFrontier

## What to choose

For an existing engineering coordinator, the most useful question is **which decisions will the new framework own?** A coding agent chooses the next tool call. A scheduler chooses which issue may run. A verifier decides whether the result meets a contract. Each can persist state, retry and report success, with different meanings.

For InfraFrontier, start with **DeepSeek Harness** for configurable workers, **Pi** for a small extensible comparison, and **mini-SWE-agent** as a minimal baseline. Include **Codex** or **Claude Agent SDK** if one already serves as the team’s usual worker. Prioritize **OpenHands** when disposable remote workspaces are the primary requirement. Study **Symphony** before changing scheduling. Use **Harbor** to compare complete attempts and a domain-specific verifier for hardware claims.

This is a qualitative comparison of first-party documentation, repositories and local code. It covers representative architectures, including adjacent tools that teams often call harnesses. No products were benchmarked. Links track upstream development. Pin releases, prompts and tool configurations before reproducing a comparison.

| Decision | Unit of state | Candidate frameworks | What counts as success |
|---|---|---|---|
| How does the model act? | Step, turn, session | dsh, Pi, Codex, Claude, OpenCode | Worker produces a candidate change |
| How do we build a custom application? | Graph, conversation, handoff | Deep Agents, LangGraph, Agents SDK, OpenHands | Application reaches a defined outcome |
| Which work proceeds? | Issue, dependency, lease | Symphony, InfraFrontier | Eligible work reaches a reviewable state |
| How should engineers work? | Specification, plan, skill | Spec Kit, Superpowers | Requirements and procedures are explicit |
| Did it work? | Trial, score, artifact | Harbor, Inspect, KernelBench | Independent checks support the claim |

## DeepSeek Harness in detail

**DSH, dsh and DeepSeek Harness refer to one project here.** The [official repository](https://github.com/deepseek-ai/deepseek-harness) identifies `dsh` as the launcher. The project uses the MIT license and labels itself a developer preview with expected compatibility breaks. A model accessed via an API and a harness that drives its tools are separate experimental variables.

The [architecture guide](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/architecture.md) describes several unusually useful design choices.

| Mechanism | How it works | Consequence for an engineering team |
|---|---|---|
| Cordis plugins | Named profiles compose services. Ordered patches customize the application. | Version the resolved profile and plugins alongside the model. Two runs with the same model may have different capabilities. |
| SDK launch | TypeScript resolves a matching dsh runtime. Python can launch a packaged runtime with the SDK profile. | A Python adapter can fit the existing worker process. Test the packaged runtime on each target platform. |
| Turn lifecycle | A turn can contain several steps. Each step covers a model request and its tool calls. | Record step usage separately from task attempts. A single lease can pay for many calls. |
| Event history | Model inputs are recorded or derived from recorded events. Projections reconstruct views. Sessions can fork at turn boundaries. | Diagnose context loss and compare branches. Reconstructing context cannot reproduce an external device state or guarantee identical model output. |
| Execution providers | Filesystem and process operations share an execution environment. Sandbox backends can wrap process launches. | A remote compiler, shell and language server should see one checkout. Verify the resulting revision independently. |
| Delegation | Subagent providers implement delegation. Optional Agent Teams adds a task board. | Keep child tasks inside one parent attempt unless the coordinator explicitly creates separate leases. |

**Example.** A compiler engineer asks for an optimization with unchanged numerical behavior. The coordinator assigns one revision and worktree. A dsh worker investigates the relevant pass, runs focused tests and proposes a patch. A separate runner rebuilds from the proposed revision and compares outputs against a reference. The session explains why the change was made. The runner supplies the acceptance evidence. Resuming the session after a crash first requires reconciling the checkout and outstanding device jobs.

**Adoption risks.** Profile changes can alter behavior without changing the prompt. Logs may contain source, tool output or sensitive context. Use a restricted runtime home, review installed plugins, limit artifact access and exercise cancellation before unattended use. The project's [safety notice](https://github.com/deepseek-ai/deepseek-harness/blob/master/SAFETY.md) explicitly warns about the limits of sandbox and approval controls. Test upgrades against saved sessions and representative failure cases.

## Coding workers and extensible agent hosts

The final column gives a selection criterion or a question to test. It is an engineering assessment.

| Project | Integration and distinctive capability | When to choose it or what to verify |
|---|---|---|
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/architecture.md) | Profile-driven runtime, plugin services, event history, Python and TypeScript clients | Choose for replacing core services. Budget for preview changes. |
| [Pi](https://github.com/badlogic/pi-mono/tree/main/packages/coding-agent) | TypeScript extensions, SDK, RPC and JSON output | Good for a thin worker with an explicit tool set. Inventory any extensions needed for parity. |
| [Codex](https://developers.openai.com/codex/app-server/) | App Server exposes threads, turns, streamed items and approval requests | Strong for an interactive controller. Correlate requests and responses across disconnects. |
| [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview) | Python and TypeScript drive Claude Code with tools, permissions, sessions and hooks | Good for embedding familiar Claude Code behavior. Define how unattended approvals terminate or escalate. |
| [OpenCode](https://opencode.ai/docs/server/) | HTTP server with an OpenAPI surface for sessions and operations | Useful for a shared service or custom UI. Check route stability and session isolation. |
| [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) | Python, TypeScript and REST with local or ephemeral Docker and Kubernetes workspaces | Good for a worker fleet. Account for image startup, repository transfer and cleanup. |
| [Goose](https://github.com/block/goose) | ACP client integration and configurable distributions | Useful for packaging an organization’s standard agent and extensions. |
| [Aider](https://aider.chat/docs/repomap.html) | Repository map selects code structure for limited model context | Study for large-repository editing. Test on generated code and cross-language references. |
| [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) | Minimal shell-based interaction loop | A useful control for measuring the incremental benefit of richer tools. Restrict the shell externally. |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | Cross-session recall, memory and reusable learned skills | Useful for recurring work. Freeze memory or reset it between independent trials. |
| [Gemini CLI](https://github.com/google-gemini/gemini-cli) | Extension and MCP support | Check enterprise access. Upstream explicitly cautions against using it to benchmark newer Gemini models. |

**Where the trade-off appears.** If a custom compiler diagnostic tool is the only extension, Pi or an existing agent with a tool connector may suffice. If the filesystem, subprocess environment and session behavior all need replacement, evaluate dsh. If the problem is allocating and tearing down hundreds of environments, compare the OpenHands workspace lifecycle first.

## Building an application around agents

| Framework | What it supplies | Main design decision left to you |
|---|---|---|
| [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) | Planning, filesystem context and subagents in a prebuilt harness | Choose storage, tool access and delegation boundaries. Deep Agents is distinct from DeepSeek Harness. |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | Stateful graph execution, persistence, streaming and human intervention | Define nodes, transitions and which side effects are safe to retry. |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | Agents, tools, handoffs, tracing and sandbox integrations | Decide which agent owns each result and how the application verifies it. |
| [Google ADK](https://github.com/google/adk-python) | Modular agents, tools and multi-agent composition | Decide which steps follow fixed workflow logic and which use model judgment. |
| [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) | Python and .NET agents and workflows | Useful for mixed-language application teams. Define shared state and integration contracts. |

Use a graph when the next action depends on an explicit condition such as a failed numerical test or missing reviewer. Use an agent loop when the next action depends on open-ended investigation. A graph can invoke a coding harness as one node. Assign retry ownership once so three graph retries and three worker retries do not silently become nine attempts.

## Managing work across sessions

| Reference | Mechanism worth studying | Limit to account for |
|---|---|---|
| [OpenAI Symphony](https://github.com/openai/symphony/blob/main/SPEC.md) | Tracker-driven dispatch, issue workspaces, reconciliation and repository-owned WORKFLOW.md | A run can end at handoff. Agree on one authority for claims and retries. |
| [GitHub Spec Kit](https://github.com/github/spec-kit) | Structured processes and reusable templates for specifications and implementation | A changed spec needs explicit invalidation of affected work. |
| [Superpowers](https://github.com/obra/superpowers) | Composable development skills covering design, planning, implementation and review | Verify compliance independently when a step is mandatory. |
| [Anthropic autonomous coding example](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding) | An initializer prepares durable work for later coding sessions | Useful reference implementation. Test whether a fresh session can detect stale progress records. |
| [autoresearch](https://github.com/karpathy/autoresearch) | Repeated fixed-duration training experiments with a keep or discard decision | Effective for a narrow metric. Protect held-out workloads and check for regressions outside the target. |

Three interoperability mechanisms solve different problems. [AGENTS.md](https://github.com/agentsmd/agents.md) carries repository guidance. [MCP](https://modelcontextprotocol.io/docs/getting-started/intro) connects applications to tools and data. [ACP](https://agentclientprotocol.com/overview/introduction) connects editors and agents. An engineering coordinator still needs explicit semantics for task ownership, cancellation, revision identity and acceptance.

## Evaluation and optimization

| Framework | What a trial measures | Application |
|---|---|---|
| [Harbor](https://github.com/harbor-framework/harbor) | Agent performance on tasks in provisioned environments | Compare complete workers on identical repository tasks. |
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) | Model or agent behavior through evaluation tasks and scoring | Design custom behavioral evaluations and analyze failures. |
| [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | Model performance on standardized tasks | Establish a model baseline. Repository editing and recovery require separate tests. |
| [Verifiers](https://github.com/PrimeIntellect-ai/verifiers) | Environment rollouts and reward signals for evaluation or training | Useful when a repeatable verifier can provide optimization feedback. Keep final tests separate. |
| [KernelBench](https://github.com/ScalingIntelligence/KernelBench) | Generated kernel correctness against reference operations and execution speed | A model for domain-specific verification. Add target hardware, representative shapes and tolerances. |

A benchmark score describes a particular model, harness, environment, budget and scoring rule. Compare the same model across harnesses where supported. When products mandate different models, report the comparison as complete systems. Avoid attributing the difference to orchestration alone.

## Applying the survey to InfraFrontier

The [implementation status](implementation-status.md) documents existing planning, dependency controls, worktrees, leases, checks, review and release records. Hardware execution, calibration and protected target CI depend on the project. The closest upstream comparison for task coordination is Symphony. The closest candidates for executing an assigned task are the coding workers above.

The [worker implementation](../../pm/worker.py) dispatches a lease, starts an explicit command in the worktree and passes task and requirement JSON through `INFRAFRONTIER_TASK`. It captures combined output, kills the local process group on timeout or interruption and checkpoints a successful exit. L1 returns control to the owner. Other paths invoke the finish action. The [verification guide](verification.md) covers subsequent evidence and review.

### Proposed adapter contract

1. **Start.** Read the existing task JSON. Record the actual starting commit, harness and model versions, profile digest and coordinator attempt identity. The current JSON contains task and requirements. Supply any extra lease metadata explicitly.
2. **Authenticate.** The environment allowlist omits ordinary provider API key variables and retains HOME. Use a scoped credential mechanism and a dedicated runtime home. Check that unrelated personal settings and sessions are inaccessible.
3. **Run.** Launch one worker per attempt. Translate approvals into explicit handoffs or denials. Bound child work by the parent deadline. Keep the coordinator authoritative for resource leases.
4. **Collect.** Return a candidate revision or patch digest, session reference, usage, changed paths, test claims and termination reason. Store sensitive logs separately. A worker exit code describes execution only.
5. **Recover.** Before retrying, inspect the worktree and reconcile remote job IDs. A local process-group kill may leave a remote GPU job running. Reuse a session only if the task, requirements, revision and environment still match.
6. **Verify.** Rebuild the candidate independently. Bind results to its revision, test configuration and environment. Invalidate evidence if any required input changes. Keep review and release decisions outside the worker.

### Pilot that can change the decision

Start with 12 tasks, three per row, and three independent attempts per task. Three workers yield 108 attempts. This is a screening exercise with limited statistical power. Start with inexpensive checks and reserve device time for candidates that pass correctness gates.

| Task family | Example | Independent test |
|---|---|---|
| Repository navigation | Repair a compiler pass spanning several files | Held-out regression plus unrelated pass tests |
| Protocol correctness | Fix cancellation during buffer reuse | Deterministic event traces and negative cases. Report finite coverage explicitly. |
| Performance | Optimize a kernel for several shapes | Reference outputs, matched baseline, warmups and repeated device timings |
| Recovery | Interrupt a run after submitting a device job | Resume without duplicate submission, stale evidence or orphaned resources |

Freeze starting commits, tools, model settings where comparable, context policy, deadlines and cost ceilings. Randomize worker order within each task. Reset shared caches or record their state. Separate queue, provisioning, inference and device time. Include failures and timeouts in totals.

- **Primary outcome** — independently accepted attempts divided by all assigned attempts. Also report distinct tasks solved at least once.
- **Efficiency** — total model and compute cost per accepted change, median time to acceptance, tail latency, accelerator minutes and reviewer minutes. Report zero acceptances explicitly.
- **Reliability** — duplicate jobs, failed cancellations, out-of-scope edits, invalid evidence, manual interventions and false claims of completion.
- **Hardware quality** — compare only correct outputs on matched hardware and software. Report variation across repetitions and per-shape regressions alongside aggregate speedup.

Disqualify configurations that can accept stale evidence or lose control of remote jobs until corrected. Among the remaining candidates, prefer the simplest one that meets the team’s acceptance and cost targets. If dsh improves recovery or tool integration, retain its adapter. If the small baseline performs comparably, keep the simpler deployment. If most failures are environmental, improve provisioning and verification before adding another orchestration framework.
