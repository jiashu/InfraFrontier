# Detailed design

## Design contracts

Use [artifact descriptors](artifacts.md) and a design-reviewer. The following YAML fragments are metadata templates for the runtime component. First register an HLD with a direct dependency on the approved [architecture](architecture-review.md). Describe responsibility, interactions, capacity and failure boundaries in the document.

```yaml
component: runtime
interactions: Client requests an independent copy
```

Register an interface artifact referencing that HLD. Each operation needs a unique name and explicit parameter, return and error semantics.

```yaml
component: runtime
operations:
  - name: copy
    parameters: bytearray
    returns: independent bytes
    errors: MemoryError on allocation failure
```

Register an LLD referencing the same HLD and its interface. Describe state transitions, resource ownership, ordering, negative cases and complexity in the Markdown.

```yaml
component: runtime
algorithm: Construct bytes directly from the input
data: Caller owns input and result
states: Requested to allocated or failed
sequence: Allocate, populate, return
failure: Propagate MemoryError
verification: Mutate original and compare copy
paths: [src/copy.py]
```

## Bind a task

Approve each input in order. Propose tasks from LLD L. Manually assign task identity, milestone, owner and estimates in a reviewed baseline. The proposal's design_id is for binding after import. On the reference runtime project bind T01 directly.

```sh
./infrafrontier --root "$ROOT" design propose-tasks L
./infrafrontier --root "$ROOT" --owner-key "$OWNER" design bind T01 L
./infrafrontier --root "$ROOT" design coverage
./infrafrontier --root "$ROOT" design validate
```

Only backlog tasks can be bound. Match component, requirements and exact path entries. Workers receive the bound revision, digest, specification and operations. Recheck bindings after a revision. The console Design page uses GET `/api/v1/design`. Existing unbound tasks continue in legacy mode unless a lifecycle policy requires a design.

## Compatibility review

Compare two interface revisions. Removed operations or changed parameter, return or error descriptions are flagged. Added operations are listed separately. This conservative textual comparison requires human review of behavioral and binary compatibility. Reject outdated implementations and revise the LLD when contracts change.
