# Lifecycle orchestration

## Enroll a cycle

Managed projects opt in with an owner key while all tasks are in the backlog. Enrollment freezes a validated profile and its digest for this cycle. Keep the current profile with the project records. At the next cycle the owner can enroll a new profile. Existing unenrolled projects keep their previous process.

```sh
./infrafrontier --root "$ROOT" --owner-key "$OWNER" lifecycle init feature
./infrafrontier --root "$ROOT" lifecycle validate
./infrafrontier --root "$ROOT" lifecycle gates
./infrafrontier --root "$ROOT" lifecycle status
```

Greenfield, brownfield, feature, migration and optimization use all seven stages. Bugfix and research omit architecture and design. Use lowercase names. The original workflow command provides advisory outlines. Profiles govern execution. The console Lifecycle page reads GET `/api/v1/lifecycle`.

## Operate each gate

| Stage | Before owner advancement |
|---|---|
| requirements | Match [approved requirements](requirements.md) to the baseline. |
| architecture | Cover requirements with approved [models and decisions](architecture-review.md). |
| design | Review the HLD, interfaces and LLD. [Bind every task](design.md). |
| planning | Resolve decisions and inspect paths, owners, risk and budgets. Advancing enables dispatch. |
| implementation | Finish tasks, independently attest candidates and obtain code approvals. |
| verification | Record passing [case results](verification.md) for every check. Advancing enables CI integration. |
| integration | Merge, rerun CI, integrate and obtain approval of an integration artifact with metadata.revision equal to the integrated Git SHA. |

Approve test specifications and cases before candidate attestation. Use a separate documentation branch for the final integration artifact. Review the readiness report before authorizing an external rollout. Release keys remain separate.

```sh
./infrafrontier --root "$ROOT" --owner-key "$OWNER" lifecycle advance requirements
./infrafrontier --root "$ROOT" lifecycle history
```

Repeat advance using each ready stage ID. A blocked stage displays its missing input. A changed proof requires renewed advancement. Recheck the graph after resolving comments or revising upstream inputs. Earlier history remains available.

## Customize a profile

Supply a reviewed YAML path instead of a built-in name. This compact profile permits independent preparation of additional documents while retaining mandatory gates. For a full workflow insert architecture and design before planning and update depends_on accordingly.

```yaml
name: reviewed-fix
version: 1
stages:
  - id: requirements
    approval_roles: [requirements-reviewer]
    optional: [srs]
  - id: planning
    depends_on: [requirements]
  - id: implementation
    depends_on: [planning]
  - id: verification
    depends_on: [implementation]
    require_all_checks: true
  - id: integration
    depends_on: [verification]
    required_artifacts: [integration]
```

Additional required_artifacts supplement stage defaults. Only explicitly optional inputs can receive a documented owner exception. Mandatory verification remains enforced. Unknown stages, cycles and missing core dependencies fail validation.

## Inspect readiness and review evidence

Use a managed project with [project identity](isolation.md) and an enrolled lifecycle. Set REPORT to a new file in a trusted directory outside the project. Avoid symbolic links.

```sh
./infrafrontier --root "$ROOT" lifecycle readiness
./infrafrontier --root "$ROOT" lifecycle readiness export "$REPORT"
```

1. Sign in and select **Readiness**, or use an authenticated session for `GET /api/v1/lifecycle/readiness`. Inspect blockers in stage order. Check the role, suggested action, artifact ID, revision and review ID. Some viewers cannot see other users’ assignments.
2. For a pending design review, open the referenced revision, inspect requirement coverage and related changes, then record the decision through the [review workflow](reviews.md). Refresh to check the gate. Reading or exporting cannot approve or advance it.
3. Compare project ID, baseline, HEAD, state digest and evidence digest under `snapshot` in `readiness@1`. Timestamps may differ. If the snapshot keeps changing, retry after writes finish. For persistent errors check identity, enrollment and destination. Treat failed reads as inconclusive.
4. Local CLI access follows filesystem permissions. Restrict the detailed HTML to authorized readers and recheck live revisions before approval. Distinguish `integration.ready` from `integration.accepted`. Unknown values cannot establish approval. Production status here is always `unknown`. Run [qualify](qualification.md) separately.
