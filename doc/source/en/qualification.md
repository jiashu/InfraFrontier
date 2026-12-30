# Release qualification

## Read the report

In v5.0.0, `qualify` checks ten production conditions. Inspect `missing`, `health_faults`, `integration_reason`, `revision` and `metrics` together. Exit 0 means ready for review, 2 means incomplete evidence on a valid invocation and 1 indicates a command or data error. Approval and deployment remain external.

The human-reviewed self-management cycle used revision `d28de2a2`. With its matching archive, `qualify` confirmed health, integration and recovery. Seven gates remain open for that cycle. Independent workflow evidence, hardware checks, benchmarks, a full upstream build, a live runtime comparison, measured pilot results and a closed staging receipt are still required. Evaluate each target project against its own integration and evidence.

The first two commands check local health and release conditions. The third omits the restore drill. The fourth uses a private archive directory and its manifest SHA-256 digest to verify recovery. Supply the measured pilot file as well to evaluate live comparison and pilot targets. Platform release CI cannot establish independent workflow evidence for a target project.

```sh
./infrafrontier --root "$ROOT" health
./infrafrontier --root "$ROOT" release-check
./infrafrontier --root "$ROOT" qualify
./infrafrontier --root "$ROOT" qualify "$ARCHIVE" "$DIGEST"
```

| Gate | Required record |
|---|---|
| `health` | Healthy coordinator assessment |
| `integration` | Current release check passes |
| `independent_workflows` | Integration with GitHub policy configured. Inspect actual workflow provenance separately. |
| `hardware`, `benchmark` | Integrated checks match approved validator rules and environments for both kinds |
| `upstream_build` | Manifest includes `upstream-build`. Verify actual build coverage in CI. |
| `staging_receipt` | Closed staging release with closed receipt for this integration |
| `recovery` | Archive replays the revision and matches current state bytes |
| `live_comparison` | Matched live native and DSH summary |
| `pilot_targets` | Measured candidate passes the scorecard |

## Bind independent CI

Before baselining, discover workflow IDs for the target repository. Replace the example values in the baseline. Arrange independent runners and protected branches. GitHub commands read metadata. Operators publish the candidate and open the pull request.

```yaml
github:
  repository: team/project
  base_branch: main
  event: pull_request
  workflow_ids: [42, 77]
```

```sh
./infrafrontier github-workflows "$REPO"
./infrafrontier github-pr "$REPO" "$NUMBER"
./infrafrontier github-runs "$REPO" "$FULL_SHA"
./infrafrontier --root "$ROOT" --actor-key "$KEYS/verifier" github-attest T01 candidate.json auto
```

Use the CI actor key and the candidate manifest from the [managed workflow](managed-workflow.md). Automatic selection needs one open, non-draft, same-repository PR matching the candidate SHA and base. Resolve ambiguity explicitly with a PR number. Check the latest matching run of each required workflow before repeating attestation. Repeat review after changes.

## Staging handoff

After integration add this mapping to a reviewed release plan with revision, scenario, monitoring, stop and rollback instructions. Replace the digest with the immutable artifact identity. Use the enrolled release key.

```yaml
deployment:
  environment: staging
  artifact: "sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
```

```sh
./infrafrontier --root "$ROOT" --actor-key "$KEYS/operator" release "$TAG" plan.yaml
./infrafrontier --root "$ROOT" --actor-key "$KEYS/operator" deployment-export "$TAG"
```

Send the exported request through an authenticated channel. The controller executes the rollout and returns JSON with exactly `request_id`, `status` (`closed` or `rolled_back`), `run_id` and `observation`. Match the request ID, verify the run and record the result. A mapped rollout requires a receipt for closure. Record rollback only after external recovery.

```sh
./infrafrontier --root "$ROOT" --actor-key "$KEYS/operator" deployment-result "$TAG" receipt.json
```

## Recovery drill

Use a new private directory outside the project after the rollout ends, with HEAD at a verified integration. Store the manifest digest independently. The unencrypted archive includes Git history for the revision, coordinator state and current evidence. Protect it as sensitive material. Keep separate recovery plans for keys, other refs, pending worktrees, historical evidence and logs.

```sh
./infrafrontier --root "$ROOT" --owner-key "$OWNER" backup "$ARCHIVE"
./infrafrontier restore-check "$ARCHIVE" "$DIGEST"
./infrafrontier --root "$ROOT" qualify "$ARCHIVE" "$DIGEST"
```

Set DIGEST from the trusted backup record. The drill verifies an isolated bare repository and leaves the active project intact. Recreate the archive after any state change, including receipt import. On a mismatch, preserve the original for inspection.

## Measured pilot

Start with the [scorecard structure](../../../evaluations/simulated.yaml). Discard all example measurements. Set `measured: true`, `revision` to the integrated SHA and `baseline` and `candidate` to different keys in `cohorts`. Use matching workload and real hardware, positive engineering_days and human_minutes, and integer attempts ≥ accepted > 0. Match candidate counts to the current cycle.

Record checks, reviews, faults and recovery as integer pairs [passed, total]. The candidate needs complete coverage with positive denominators and zero critical, unauthorized and regressions counts. Human minutes per acceptance must fall by at least 30% and acceptances per engineering day rise by at least 20%.

Embed the [live comparison](tutorials.md) summary as `live_comparison`. Require `scripted: false`, `matched_pair: true`, identical model names, equal positive attempts for native and DSH, an acceptance for each and usage for every trial. Retain provider logs and independently review the measurements. The [evaluator](../../../pm/qualification.py) checks supplied records and cannot authenticate the underlying experiments.

```sh
./infrafrontier --root "$ROOT" qualify "$ARCHIVE" "$DIGEST" "$PILOT"
```
