# Verification and release decisions

For plans with a deployment mapping, export the authorized request and import a matching controller receipt for closure. Follow the [qualification procedure](../source/en/qualification.md) for independent CI, staging, recovery and pilot evidence.

## Evidence chain

| Gate | Required evidence | Failure response |
|---|---|---|
| Candidate | Clean committed changes within approved paths and current input revisions | Repair or reconcile the baseline |
| Managed attestation | CI role, tested SHA, requirement revisions, exact check IDs, matching environments, passing results and archive digests | Reject incomplete, stale or mismatched evidence |
| Review | Independent review role and exact candidate revision, plus owner approval at R3 and R4 | Return for repair or invalidate affected results |
| Integration | Complete accepted scope, candidate ancestry, current integrated SHA and task evidence for that SHA | Recheck the integrated revision |
| Release | Release role, current integration, verified archive and recorded rollout conditions | Withhold authorization until gates pass |

Use [domain checks](domain-checks.md) to bind reviewed measurement rules to approved requirements.

The [check collector](../../pm/checks.py) trusts the reviewed program and checks its exit code. A zero exit code alone cannot distinguish a skipped test. CI must establish that the metadata describes the actual run. [Managed controls](../../pm/engineering.py) verify supplied values and artifacts. A recorded release decision does not operate a deployment. Rollback clears integration authorization.

## Environment selection

All managed changes require evidence for the check set mapped from their approved requirements. R3 and R4 also require owner approval. New policies can require extra environments on R4 tasks. A policy predating `r4_environments` retains its historical R4 hardware requirement. A declared `hardware` check always requires device capacity and device and driver provenance. Configure `capacity.devices` and `needs.devices` explicitly.

## Optional example · asynchronous transfer

The [finite trace checker](../../examples/transfer/protocol.py) distinguishes source read completion from destination visibility. Only the initiator observes completion after both proofs. Early source release requires independent read evidence. A new overwrite also requires closed reader admission, no outstanding readers, drained old writes, retirement and an exclusive writer.

Use the [Pull fixture](../../examples/reference/pull.yaml) and [negative cases](../../tests/test_protocol.py) to review changes. Finite replay cannot establish liveness under arbitrary scheduling or validate a device's physical ordering guarantees. See [protocol rationale](InfraFrontier.html#part07) and [acceptance cases](InfraFrontier.html#part19).

See [operations](operations.md) for reviewed tree composition, archive verification and recovery.
