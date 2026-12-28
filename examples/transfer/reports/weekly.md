# InfraFrontier · Transfer pilot · Simulated example — weekly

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

## Activity since 2026-12-21T07:47:57+00:00

Accepted transitions 3

- 2026-12-28T07:47:57+00:00 init project Transfer pilot · Simulated example

- 2026-12-28T07:47:57+00:00 start T01 

- 2026-12-28T07:47:57+00:00 submit T01 demo-T01

- 2026-12-28T07:47:57+00:00 verify T01 {'revision': 'demo-T01', 'checks': {'contract': 'simulated/T01/contract'}}

- 2026-12-28T07:47:57+00:00 review T01 independent verifier

- 2026-12-28T07:47:57+00:00 start T02 

- 2026-12-28T07:47:57+00:00 submit T02 demo-T02

- 2026-12-28T07:47:57+00:00 verify T02 {'revision': 'demo-T02', 'checks': {'negative': 'simulated/T02/negative'}}

- 2026-12-28T07:47:57+00:00 review T02 independent verifier

- 2026-12-28T07:47:57+00:00 start T03 

- 2026-12-28T07:47:57+00:00 submit T03 demo-T03

- 2026-12-28T07:47:57+00:00 verify T03 {'revision': 'demo-T03', 'checks': {'leases': 'simulated/T03/leases'}}

- 2026-12-28T07:47:57+00:00 review T03 independent verifier

- 2026-12-28T07:47:57+00:00 start T04 

- 2026-12-28T07:47:57+00:00 submit T04 demo-T04

- 2026-12-28T07:47:57+00:00 verify T04 {'revision': 'demo-T04', 'checks': {'epochs': 'simulated/T04/epochs'}}

- 2026-12-28T07:47:57+00:00 start T05 

## Execution

- T01 Define publication and visibility · Done · architecture lead

- T02 Reject invalid traces · Done · simulator lead

- T03 Protect source leases · Done · runtime lead

- T04 Deduplicate notifications · Review · runtime lead

- T05 Simulate reordered events · Running · simulator lead

- T06 Push completion · Backlog · runtime lead

- T07 Pull release · Backlog · runtime lead

- T08 Gate early reuse · Blocked · runtime lead

- T09 Randomize interleavings · Blocked · simulator lead

- T10 Qualify device ordering · Blocked · hardware lead

- T11 Compare bandwidth and p99 · Blocked · performance lead
