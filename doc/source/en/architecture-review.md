# Architecture governance

## Prepare the baseline

Start with [approved requirements](requirements.md). First register ADR-01 with type `adr`. Its metadata needs context, decision and consequences as text plus alternatives as a nonempty list of descriptions. Record the cost and rationale in the Markdown. Assign an architecture-reviewer and approve the decision before submitting the model.

Add this fragment to an `architecture` descriptor for A. Each execution requirement must reference an ADR covered by that model.

```yaml
dependencies:
  - {id: FR-01, revision: 1}
  - {id: ADR-01, revision: 1}
metadata:
  context: Independent storage for the runtime
  components:
    - {id: client, responsibility: Request a copy}
    - {id: buffer, responsibility: Own bytes, interfaces: [copy]}
  edges:
    - {from: client, to: buffer}
  forbidden:
    - {from: buffer, to: client}
  requirements: [FR-01]
  decisions: [ADR-01]
```

Component IDs must be unique. Directed edges describe dependencies and must form an acyclic graph. Review inputs, interface ownership, forbidden directions, performance and recovery trade-offs. The approved revision and its exact dependencies form the architecture baseline. Earlier unstructured documents remain readable. Register a structured revision to qualify for coverage.

## Inspect conformance

```sh
./infrafrontier --root "$ROOT" architecture diagram A
./infrafrontier --root "$ROOT" architecture coverage
./infrafrontier --root "$ROOT" architecture validate
./infrafrontier --root "$ROOT" architecture conformance
```

Render diagram output with Mermaid. The Architecture console tab shows components, dependencies and gaps via GET `/api/v1/architecture`. Validate requires complete current approved models. Conformance also runs the existing Python static import checks. Configure forbidden_imports independently in the trusted policy. Model edges describe intent. Dynamic imports, runtime calls and other languages require independent verification. A new ADR revision makes dependent architecture coverage stale until a revised model is approved.
