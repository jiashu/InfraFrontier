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
