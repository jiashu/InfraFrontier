# User manual

## Choose a workflow

Run commands from the InfraFrontier checkout. Use a new project directory for each walkthrough. The examples assume a POSIX shell on macOS or Linux.

| Goal | Begin with | Expected result |
|---|---|---|
| Explore the Kanban without installing anything | [Sample dashboard](../examples/transfer/reports/index.html#kanban) | An offline snapshot with three accepted tasks |
| Run the project planner | [Planning pilot](user-manual.html#try-the-planning-pilot) | A new 11-task backlog with T01 ready |
| Run a complete local engineering example | [Reference cycle](user-manual.html#reproduce-a-complete-local-cycle) | A Git change, evidence archive and simulated release |
| Manage a real Git project | [Managed setup](user-manual.html#start-a-managed-project) | A reviewed baseline, scoped worktrees and role keys |

## Install and check the CLI

Use Python 3.10 or later and Git. Run these commands once per checkout.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
./infrafrontier --help
```

Use `--root PATH` to choose a coordinator directory. Omitting it selects the current directory. Keep private keys outside the shared workspace. The [managed workflow trust boundary](user-manual.html#trust-boundary) explains what the local controls enforce.

## Planning pilot

The following commands apply to pilot projects. In a managed project use `dispatch` or `run`, then `attest` and `review`. Keep the two examples in separate directories.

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

## Create a pilot project

The example below creates one committed milestone. Use a fresh project directory and an unused private key path. Replace the example date with your target date.

```sh
./infrafrontier --root work init "Runtime migration"
mv -i work/.project/owner.key "$HOME/.runtime-project-owner.key"
owner_project() {
  ./infrafrontier --root work --owner-key "$HOME/.runtime-project-owner.key" "$@"
}
owner_project milestone M1 '{"goal":"Isolate the runtime","criteria":"Replay passes on both backends","due":"2027-03-31"}'
owner_project task add T01 '{"title":"Record a reference trace","owner":"Alex","milestone":"M1","epic":"Migration","feature":"Replay","phase":"Baseline","hours":3,"checks":["trace"],"paths":["fixtures/runtime"]}'
owner_project task add T02 '{"title":"Compare both backends","owner":"Kai","milestone":"M1","hours":5,"priority":"P0","deps":["T01"],"high":true,"checks":["replay"],"needs":{"agents":1,"devices":1}}'
owner_project commit M1
owner_project iteration W1 '{"tasks":["T01","T02"],"hours":10}'
./infrafrontier --root work plan
```

An owner key authorizes protected CLI changes. Move it out of the project immediately and keep it inaccessible to workers. The pilot assumes a trusted local filesystem. Anyone able to edit the state or InfraFrontier code can bypass these checks. Use separate accounts, protected branches and independent CI for stronger controls. Reviewer names and evidence references are attestations. The CLI checks revision and required check names. It does not authenticate reviewers, run hardware tests or independently verify artifact contents.

## Execute a pilot task

The following values illustrate a passing run. Use the actual tested revision, passing artifacts and independent reviewer for project work.

```sh
./infrafrontier --root work task start T01
./infrafrontier --root work task submit T01 abc123
./infrafrontier --root work task verify T01 '{"revision":"abc123","checks":{"trace":"artifacts/trace.log"}}'
./infrafrontier --root work task review T01 Morgan
./infrafrontier --root work next
```

For a high-risk task, the independent review leaves the task in Review until the owner runs `owner_project task approve T02`. Acceptance is distinct from release authorization. InfraFrontier never deploys.

| Operation | Arguments after the command prefix |
|---|---|
| Check readiness | `status`, `prioritize`, `next`, `blockers`, `dependencies` |
| Pick and reserve a compatible task | `claim WORKER` |
| Pause or return to the queue | `task pause ID`, `task resume ID` |
| Record a manual blocker | `task block ID --reason "waiting for trace"`, `task unblock ID` |
| Return for repair | `task reject ID "failure details"` |
| Reopen stale results and descendants | `task invalidate ID "revision changed"` |
| Owner edits | `task priority ID P0`, `task revise ID '{"hours":4}'`, `task cancel ID "reason"` |
| Owner decisions | `decision D1 '{"question":"Approve fallback?","owner":"Kai","due":"Before T02"}'`, `resolve D1 "approved"`, `reopen D1 "new input"` |
| Owner planning | `capacity devices 2`, `risk R1 "device delay"`, `reschedule M1 2027-04-15` |
| Recompute and inspect | `replan`, `validate`, `dashboard`, `report daily` |

In the pilot, any nonempty decision resolution clears its gate. If a proposal is rejected, block dependent tasks and revise their checks before recording the rejection.

Add global options before the command. Use `--json` on project commands for the full snapshot. The response from `claim` also includes the `claimed` task ID. Task definitions also accept `component`, `subtasks` (checkpoint labels), and `decisions` (IDs of existing gates). Add prerequisites first. Revising a task or reopening a decision discards affected current evidence and retains the old references in history.

## Read the plan

- The queue ranks committed ready work by inherited P0–P3 priority, earliest downstream deadline, longest remaining chain, downstream count, waiting timestamp and ID. P0 is most urgent. Unknown chain lengths sort after known lengths. Estimates cover whole unfinished tasks. Critical paths are per milestone and exclude resource contention.
- The next batch checks device and agent capacity plus overlapping write paths. Review slots are allocated on verification and freed after review. A weekly iteration is a budgeted commitment for comparison, not an exclusive queue. Claims reserve work for external workers. Run a separate claim per worker against the same directory. In the pilot, claims do not launch agents. Managed projects can use the explicit run command. Inspect abandoned work before pausing and resuming it.
- Accepted effort uses complete estimates only. The baseline records task IDs at commitment. Added scope and cancellations appear separately. Cancelled tasks remain in the denominator. Check the written acceptance criteria before release.
- Use `report` with `daily`, `weekly`, `management`, `engineering` or `milestone`. Daily and weekly activity cover the preceding 24 hours and seven days. Generated files under `.project/reports/` are replaced on refresh. Archive dated reports separately if needed.
- Back up `.project/project.yaml` in protected administrative storage. It combines current records and append-only event history for atomic replacement under a local file lock. Run `dashboard` to rebuild views after interruption. Use one shared working directory for concurrent claims. Locks do not coordinate independent clones. Review reports for sensitive details before sharing.

## Portfolio and GitHub issue imports

```sh
./infrafrontier portfolio pilot work
./infrafrontier github-issues issues.json M1
python3 -m unittest discover -v
```

The portfolio writes `portfolio.html` with local links. The issue adapter accepts a JSON array exported with GitHub CLI fields `number,title,state,labels,assignees`. It outputs proposed tasks for owner review, defaults to high risk, and never writes to GitHub. Set owners, estimates, checks and dependencies before adding proposals. There is no automatic synchronization.

Planning procedures live under `skills/project-management/`. Point your agent to the relevant SKILL.md and the selected project root. Keep approval keys outside worker access.

## Troubleshooting

| Symptom | What to check |
|---|---|
| No work is ready | Run `status`, `dependencies` and `blockers`. Check milestone commitment, decisions, resources and overlapping paths. |
| Board shows old progress | Run `dashboard` on the same project root and reload the printed file. |
| Worker stopped unexpectedly | Inspect its worktree and logs first. Follow [managed recovery](user-manual.html#dispatch-and-recovery) for leased work. |
| Evidence is rejected | Compare the submitted SHA, requirement revisions, check names, environments, artifact paths and digests with the current trace. |
| Demo directory exists | Choose a fresh directory. Keep the previous run for inspection. |
