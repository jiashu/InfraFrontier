# Contributor guide

## Bootstrap a checkout

Use a clean Git checkout with Python 3.10+, Git and Node.js 18+. Bootstrap creates or reuses a dedicated .venv at the repository root and installs pinned direct development dependencies. Keep project data elsewhere.

```sh
python3 dev.py bootstrap
.venv/bin/python dev.py doctor
.venv/bin/python dev.py check
.venv/bin/python dev.py test
```

The check command validates release metadata, bilingual examples, links and a temporary Pages site. The test command also runs the regression suite. For optional coverage install the DSH SDK separately and set IF_BROWSER to the Chrome executable. Use `.venv/bin/python dev.py browser` for the browser rerun. Inspect skipped cases. These commands never push, sign or deploy.

## Code map

Follow one managed task from CLI dispatch through the [architecture](architecture.md) and [managed workflow](managed-workflow.md). Keep project mutation inside the coordinator and treat runtime output as input to verification.

| Area | Entry point | Regression test |
|---|---|---|
| State and scheduling | [model](../../../pm/model.py) | [planning](../../../tests/test_harness.py) |
| Managed gates | [engineering](../../../pm/engineering.py) | [lifecycle](../../../tests/test_engineering.py) |
| Execution | [worker](../../../pm/worker.py) | [coordination](../../../tests/test_coordination.py) |
| Adapters | [registry](../../../runtimes/registry.py) | [adapters](../../../tests/test_adapters.py) |
| Evidence | [validators](../../../pm/validators.py) | [domain tests](../../../tests/test_validators.py) |
| Recovery | [archive](../../../pm/archive.py) | [drills](../../../tests/test_archive.py) |
| Lifecycle readiness | [Snapshot](../../../pm/readiness.py) | [Views and permissions](../../../tests/test_readiness.py) |
| Production qualification | [Qualification](../../../pm/qualification.py) | [Gates](../../../tests/test_qualification.py) |

## Add an adapter

1. Implement [Adapter](../../../runtimes/base.py). Validate options, binaries and credential availability in `preflight(options)` before claiming resources. Keep secrets out of serialized settings, prompts and diagnostics.
2. Implement `execute(context, options, emit)`. Use `context.workspace` and the scoped assignment in `context.prompt()`. Leave allowed edits uncommitted. Return `RuntimeResult(outcome, reason, session, usage)` with completed, failed or handoff. Report measured usage and a safe diagnostic.
3. Register the adapter in `ADAPTERS`. Review CLI selection, configuration validation, [child serialization](../../../runtimes/child.py), [supervision](../../../runtimes/supervisor.py) and [performance accounting](../../../pm/performance.py) for explicit runtime lists. Include behavior-changing options in routing comparisons.
4. Test missing configuration, cancellation, timeout, partial logs, scope violations and interrupted recovery with a deterministic fixture. Check that stale results cannot advance a new lease. L1 leaves submission to the owner. At L2 the coordinator can commit scoped changes.

## Extend verification

Define a stable check name, environment and evidence contract. Bind the approved rule to the baseline. Test a passing artifact, missing or malformed fields, wrong revision, wrong device, invalid numeric values and changed thresholds. Follow evidence through independent attestation, integration, release recheck and archive replay. Update qualification explicitly if a new gate is required. Document which assertions still require outside inspection.

## Test and document

Use a disposable checkout and virtual environment with Python 3.10+, Git and Node.js 18 or later. Run from the repository root. Some integration tests bind a loopback socket. Record environment failures and skipped optional tests separately from passing assertions.

```sh
node --version
python3 -m pip install -r requirements.txt -r requirements-console.txt playwright mistune==3.2.0
python3 -m unittest tests.test_archive tests.test_qualification
make test
python3 doc/build.py
python3 doc/build.py --check
```

Install `requirements-dsh.txt` for SDK cases and set `IF_BROWSER` to a working Chrome executable for browser coverage. Review [CI](../../../.github/workflows/validate.yml) for separate runtime-pair and dashboard jobs. Edit both translations in `doc/source`, keep commands identical, regenerate HTML and commit the outputs. Preserve existing section links when changing headings.

## Upgrade from v3.4

Test a private copy first. Retain the old executable, protected state and repository together. Review active leases and resolve pending rollouts before changing policy. Validate the project and compare health and release evidence before enabling new integrations.

- v3.5 introduces fleet planning. v3.6 adds planning advice and optional pricing. Review proposals before changing the baseline.
- v3.7 adds distributed dispatch. Compare fleet plans against physical resources and existing direct workers.
- v3.8 adds CI discovery and deployment receipts. v3.9 adds identity maintenance and recovery drills. Test these with isolated credentials and staging infrastructure.
- v4.0 adds [qualification](qualification.md). Collect missing evidence and record independent approval. See the [version history](../../design/releases.md) for adoption details.
- v4.1–v4.8 introduced versioned artifacts, review, the console and engineering verification. Back up existing records and check [artifact migration](artifacts.md).
- v4.9–v4.9.4 added [lifecycle profiles](lifecycle.md), [isolated onboarding](onboarding.md), [scenarios](scenarios.md) and [project identity](isolation.md). Check identity and enrollment conditions first.
- v5.0.0 adds `lifecycle readiness` for enrolled projects. Upgrading cannot advance a stage or grant approval.

## Readiness regression tests

Use Node.js 18 or later for console rendering checks. `python3 -m unittest tests.test_readiness -v`
