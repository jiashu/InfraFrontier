# Qualification scenarios

## Run a simulation

```sh
./infrafrontier scenario validate examples/scenarios/feature.yaml
./infrafrontier scenario preview examples/scenarios/feature.yaml
./infrafrontier scenario run examples/scenarios/feature.yaml results/one
./infrafrontier scenario status results/one
./infrafrontier scenario resume results/one
./infrafrontier scenario report results/one
./infrafrontier scenario compare results/one results/two
```

Create the second run before comparing. Choose a new private output directory per run. Status 0 indicates success, 1 indicates invalid input and 2 indicates blocked or failed checks. Resume verifies pinned inputs, skips completed checks and preserves terminal results. An interrupted in-flight test requires a fresh output to avoid replaying side effects.

The ten fixtures exercise feature, bugfix, optimization, requirements change, design change, rejection, interruption, integration failure, restore and concurrent projects. A separate plan selects a built-in test. Review the test and plan before pinning the SHA-256 of the exact plan bytes. A checksum identifies content and cannot authenticate its reviewer. No YAML-supplied code runs.

## Human review

Place the scenario next to the [onboarding configuration](onboarding.md), with the managed destination below that directory. Import the referenced baseline during onboarding. Replace the example digest after independent review.

```yaml
version: 1
scenario: {id: release, name: Release review, workflow: feature}
inputs: {project: project.yaml, baseline: baseline.yaml}
requirements: {minimum_tasks: 1, require_traceability: true, require_change_rehearsal: true, require_recovery_drill: true}
verification:
  plans:
    - {id: unit, file: checks.yaml, sha256: REPLACE_AFTER_REVIEW}
acceptance: {required_coverage: 1.0, unresolved_critical_defects: 0, unauthorized_approvals: 0}
review: {mode: human}
```

The separate `checks.yaml` maps tasks to required attested check IDs. Collect and attest results using your reviewed execution plans. The scenario reads managed evidence and never starts arbitrary commands.

```yaml
version: 1
checks: {Filter: [filtering]}
```

Complete the lifecycle and resolve missing gates before signing. The release actor supplies a private key on resume. Supply a backup and its trusted digest together for the recovery check. All three optional requirement flags default to true. Current failed test cases block full coverage. Role checks rely on coordinator records and key custody. A human must independently verify reviewer identity and any external defects.

```sh
./infrafrontier --actor-key "$RELEASE_KEY" scenario resume results/review "$ARCHIVE" "$DIGEST"
```

Keep state, JSON, Markdown and offline HTML reports private. They include local paths and represent a point in time. Reassess changed evidence in a new run. Simulations never count as human sign-off.
