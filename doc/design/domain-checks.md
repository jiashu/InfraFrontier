# Domain checks in v2.4

A managed requirement can bind each check ID to a validator. Add a `validators` mapping next to its `checks`. In the independently reviewed collection plan, give the corresponding check the identical mapping under singular `validator`. Keep reference values in the trusted contract. The command must exit successfully and print one JSON object without any other stdout or stderr. A plain exit-code check continues to work when no validator is configured.

For a simulator check called `reference`, the requirement fragment is

```yaml
checks: {reference: simulator}
validators:
  reference: {kind: numeric, expected: [0, 2, 3], atol: 0.0001, rtol: 0.00001}
```

The matching check entry in the CI plan is

```yaml
reference:
  environment: simulator
  argv: [python3, -I, /trusted/runner.py]
  validator: {kind: numeric, expected: [0, 2, 3], atol: 0.0001, rtol: 0.00001}
```

The runner prints `{"values":[0,2,3]}`. The existing [managed workflow](../user/en/managed-workflow.html) describes the rest of the plan. Collection validates before publishing the manifest. Attestation and integration read the digest-verified log, check the revision, check ID and run ID, then recompute the result using the approved rule. Use a requirement change for new tolerances. Multiple requirements referring to the same check must agree on any specified validator.

| Kind | Required plan parameters | Output and acceptance |
|---|---|---|
| numeric | expected | Flat finite numbers in values. Each absolute error must be at most atol + rtol × absolute reference value. Both tolerances default to zero. |
| ir | allowed_ops | String inputs, topologically ordered nodes with id, op and inputs, and a result ID. Each value is defined once and before use. Optional required_ops must appear. |
| lifetime | buffers | Events with buffer and op. Each allocate starts an interval. Acquire and release operations use a reader ID. Free requires no outstanding readers. All intervals must close and the number of distinct buffers must match. |
| collective | ranks, epochs | One event per rank per epoch, both zero-based. Each rank must advance in order. Cross-rank interleavings are allowed. |
| benchmark | workload, unit, min_samples, maximum | Output contains workload, unit and nonnegative measurements. The median must meet the maximum. The existing requirement-level benchmark policy also applies. |
| hardware | device, driver | Matching device and driver strings plus a literal true passed field. The trusted runner must establish provenance. |

See [sample rules and outputs](../../examples/domain-checks.yaml) and [negative tests](../../tests/test_validators.py). These are structural and finite checks. They do not establish general liveness, compiler equivalence or device authenticity. Only use reviewed programs with independent CI.

## PyPTO shape pilot

Run `python3 -m evaluations.pypto_shapes /path/to/pypto` against a trusted local checkout. The command reads a single committed Python module from HEAD into a temporary Git project, checks 128 bounds across four data types and applies an explicit local repair if the known fallback is present. It then collects, attests and reviews the result with simulated roles and discards the project. The original checkout stays untouched. The [recorded result](../../evaluations/pypto-shapes.json) describes only this sampled module. No model or accelerator is involved.
