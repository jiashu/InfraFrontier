# Project independence

## Platform boundary

The coordinator derives project identity, task IDs, requirements and stage order from managed state. Domain rules belong to profiles, reviewed inputs and check plans. CI runs the required suite without optional case studies. The existing module entry points for PyPTO and Simpler delegate to optional examples. No external product approval is required.

v5.0.0 passed generic project tests and completed a human-reviewed InfraFrontier cycle. All seven stages closed with 14 current artifacts approved and 20 review records retained. Optional case studies have independent reviews. [Production qualification](qualification.md) remains separate.

## Try a generic project

From the harness checkout run the two-task filtering and counting example in a new directory. Only Git, Python and the base requirements are needed. All roles are simulated. The sample demonstrates independent task IDs, a dependency, scoped edits, verification and integration.

```sh
LAB=$(mktemp -d)
python3 examples/generic/demo.py "$LAB/records"
./infrafrontier --root "$LAB/records/project" assessment
```

## Read the assessment

The command succeeds when it can report the state. Read evidence_complete and the individual conditions before making a decision. An unenrolled project has no active stages and cannot claim full lifecycle completion. The example passes local integration and has outstanding human and recovery evidence. Supply the private archive and its independently stored digest to replay recovery. A complete record still needs human sign-off. No existing project migration is required for this report.
