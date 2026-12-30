# Traceability and impact

## Navigate the graph

Edges point from inputs to dependent outputs. Use artifact IDs, task:T01, commit:SHA, evidence:DIGEST, integration:SHA and release:TAG. The console Trace view uses GET `/api/v1/trace`. Select any node, then follow an edge to inspect its neighbors. The original argument-free trace command still returns the managed requirement mapping.

```sh
./infrafrontier --root "$ROOT" trace forward FR-01
./infrafrontier --root "$ROOT" trace backward task:T01
./infrafrontier --root "$ROOT" trace matrix
./infrafrontier --root "$ROOT" trace gaps
./infrafrontier --root "$ROOT" trace export "$OUTPUT"
```

Use a fresh external JSON, CSV or HTML file. Treat exports as private. Gaps include orphans, missing approvals and stale dependency revisions. The graph represents the current cycle with retained release links. For historical review inspect artifact history, review events and archived cycle records.

## Change a reviewed input

```sh
./infrafrontier --root "$ROOT" impact FR-01 1
./infrafrontier --root "$ROOT" impact compare FR-01 1 2
```

Preview before editing revision 1. Compare only after registering revision 2. The comparison shows changed fields and the current dependency closure. Stop affected workers before revising an approved artifact. Registration holds dependent tasks. A rejected revision keeps the hold until a replacement is approved. Approval invalidates downstream reviews, resets affected tasks and clears affected integration evidence. Recreate dependent revisions in dependency order, bind the updated LLD and collect fresh results. Unrelated approvals are preserved. Execution requirements still need their own approved change request.

Older registrations gain graph navigation automatically. Review existing gaps before relying on the graph. Only declared relationships contribute to impact analysis.
