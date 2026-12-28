# InfraFrontier · Transfer pilot · Simulated example — milestone

Snapshot 17 · 2026-12-28T07:47:57+00:00 · simulated · no hardware results

Accepted 3/11 committed · hours [13, 55]

## Milestones

- M1 Asynchronous transfer · At risk · 3/11 · due 2027-01-31 · T01–T11 accepted with device and performance evidence

  Remaining critical path 33h · T05 → T07 → T08 → T09 → T10 → T11

## Iteration

Week 1 · 3/5 accepted · 21/24h planned · T01, T02, T03, T04, T05

## Next allocation

No ready work. Check pending reviews and blockers.

## Blockers and decisions

- T08 (runtime lead) · Requires T06, Requires T07, Decision D-07

- T09 (simulator lead) · Requires T08

- T10 (hardware lead) · Requires T09

- T11 (performance lead) · Requires T10, Decision D-08

- D-07 Runtime lead · Before T08 · Approve joint completion fallback?

- D-08 Performance lead · Before T11 · Approve p99 measurement contract?

## Capacity and risks

Available {'agents': 1, 'devices': 1, 'reviewers': 0} of {'agents': 2, 'devices': 1, 'reviewers': 1}

- R1 Confirm independent read completion evidence before enabling early reuse.

Baseline T01, T02, T03, T04, T05, T06, T07, T08, T09, T10, T11

Added 

Cancelled 

## Execution

- T01 Define publication and visibility · Done · architecture lead

  demo-T01 · evidence {'contract': 'simulated/T01/contract'} · missing [] · reviewer independent verifier

- T02 Reject invalid traces · Done · simulator lead

  demo-T02 · evidence {'negative': 'simulated/T02/negative'} · missing [] · reviewer independent verifier

- T03 Protect source leases · Done · runtime lead

  demo-T03 · evidence {'leases': 'simulated/T03/leases'} · missing [] · reviewer independent verifier

- T04 Deduplicate notifications · Review · runtime lead

  demo-T04 · evidence {'epochs': 'simulated/T04/epochs'} · missing [] · reviewer pending

- T05 Simulate reordered events · Running · simulator lead

   · evidence {} · missing ['interleavings'] · reviewer pending

- T06 Push completion · Backlog · runtime lead

   · evidence {} · missing ['push'] · reviewer pending

- T07 Pull release · Backlog · runtime lead

   · evidence {} · missing ['pull'] · reviewer pending

- T08 Gate early reuse · Blocked · runtime lead

   · evidence {} · missing ['early', 'fallback'] · reviewer pending

- T09 Randomize interleavings · Blocked · simulator lead

   · evidence {} · missing ['seeds'] · reviewer pending

- T10 Qualify device ordering · Blocked · hardware lead

   · evidence {} · missing ['hardware'] · reviewer pending

- T11 Compare bandwidth and p99 · Blocked · performance lead

   · evidence {} · missing ['benchmark'] · reviewer pending
