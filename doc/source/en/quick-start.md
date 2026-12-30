# Quick start

## Choose a workflow

Run commands from the InfraFrontier checkout. Use a new project directory for each walkthrough. The examples assume a POSIX shell on macOS or Linux.

| Goal | Begin with | Expected result |
|---|---|---|
| Explore the Kanban without installing anything | [Sample dashboard](../../../examples/transfer/reports/index.html#kanban) | An offline snapshot with three accepted tasks |
| Onboard an existing repository | [Preview and isolate](onboarding.md) | A managed copy after reviewing the pinned revision and configuration |
| Find pending reviews | [Lifecycle readiness](lifecycle.md) | Blockers, roles and artifact revisions for an enrolled project |
| Run the project planner | [Planning pilot](quick-start.md#try-the-planning-pilot) | A new 11-task backlog with T01 ready |
| Run a complete local engineering example | [Reference cycle](quick-start.md#reproduce-a-complete-local-cycle) | A Git change, evidence archive and simulated release |
| Manage a real Git project | [Managed setup](managed-workflow.md#start-a-managed-project) | A reviewed baseline, scoped worktrees and role keys |

## Install and check the CLI

Use Python 3.10 or later and Git. Run these commands once per checkout.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
./infrafrontier --help
```

Use `--root PATH` to choose a coordinator directory. Omitting it selects the current directory. Keep private keys outside the shared workspace. The [managed workflow trust boundary](managed-workflow.md#trust-boundary) explains what the local controls enforce.

## Try the planning pilot

Use Python 3.10+ on macOS or Linux with Git and PyYAML. From the InfraFrontier directory, run the following in a fresh location.

```sh
./infrafrontier --root pilot init --demo
./infrafrontier --root pilot plan
./infrafrontier --root pilot next
./infrafrontier --root pilot claim worker-1
./infrafrontier --root pilot status
./infrafrontier --root pilot report weekly
./infrafrontier --root pilot dashboard
```

Open the printed dashboard path in a browser. Reload after updates. The demo starts at T01 so you can run the entire scenario. Use a separate directory for a real project.

## Reproduce a complete local cycle

From the InfraFrontier checkout with Python 3.10+, Git and PyYAML installed, choose a directory that does not exist.

```sh
python3 examples/reference/demo.py /tmp/infrafrontier-example
```

The example creates a new Git repository, installs the runtime profile, approves a change from FR-01@1 to FR-01@2, runs a scoped worker, executes two byte-copy tests, rechecks the integrated revision and records release closure. It leaves the results in `project/.project/reports/index.html` under the chosen directory. Inspect the [baseline](../../../examples/reference/baseline.yaml), [proposal](../../../examples/reference/change.yaml) and [executable walkthrough](../../../examples/reference/demo.py) for concrete command arguments. One process plays all roles in this example. It contacts no external services.

## Continue after the demo

Confirm the executable with `./infrafrontier --version`. Follow the [practical tutorials](tutorials.md) to create and verify an archive, interpret the seven missing gates and propose a task split. For a real project, review the [configuration](configuration.md) before importing a baseline.
