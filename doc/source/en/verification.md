# Verification engineering

## Specify a test

Registering formal test artifacts enables mandatory coverage at integration for the project. Prepare a test-specification artifact TS with the exact approved FR-01 dependency and a `metadata.strategy` description. Use a verification-reviewer. Approve it before submitting test-case TC with dependency TS and the following metadata.

```yaml
task: T01
requirement: FR-01
check: contract
environment: simulator
procedure: Copy a bytearray, mutate it and compare the returned value
expected: Independent result equal to the original bytes
```

Use the exact task, check and environment from the baseline. Keep benchmark thresholds and hardware rules in the approved requirement validators. Document fixtures, negative examples, tolerances and resource assumptions. Inspect procedures independently before approval.

## Record execution

Approve cases before attestation. Use the existing [CI workflow](managed-workflow.md) to collect and attest candidate evidence. A CI actor then records a case result against its exact revision, candidate and lease. For a pass use the run ID from the attested manifest. For failed or skipped use an observation.

```sh
./infrafrontier --root "$ROOT" verification plan FR-01
./infrafrontier --root "$ROOT" --actor-key "$CI_KEY" verification record TC 1 "$SHA" passed "$RUN_ID"
./infrafrontier --root "$ROOT" verification report
```

Each required task, requirement and check combination counts once. Specified needs a current approved case. Executed requires all mapped cases to have passed or failed. Passed requires all to pass. Missing, stale or skipped cases prevent complete coverage. Verify that the actual runner exercised every claimed case. A shared run ID alone cannot establish that fact.

## Defects and retests

Inspect defects for failed cases and their subsequent observations. Reject faulty work, fix the issue and record the new revision and run. Changing an approved test input invalidates linked execution results. The Verification console reads GET `/api/v1/verification`. Reports preserve historical failures separately from current status. Projects without formal test artifacts retain existing evidence gates.
