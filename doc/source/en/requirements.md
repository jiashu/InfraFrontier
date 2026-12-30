# Requirements engineering

## Establish the hierarchy

Create a separate Git worktree for a documents branch at the managed baseline. Only trusted editors should write to this branch. Commit each Markdown source there. Set `source_ref` on its artifact descriptor to keep the execution HEAD fixed. The branch must remain available for source validation.

```sh
git -C "$ROOT" worktree add -b documents "$DOCS"
```

For the reference copy project, commit `docs/FR-01.md` in DOCS and use this descriptor. Copy the complete execution requirement including validators when present. Define business and system requirements separately and link parents with the [dependency list](artifacts.md). Use functional-requirement or non-functional-requirement for leaves.

```yaml
id: FR-01
type: functional-requirement
owner: runtime-lead
title: Independent buffer copy
revision: 1
source: docs/FR-01.md
source_ref: refs/heads/documents
metadata:
  priority: P1
  stakeholders: [runtime-team]
  requirement:
    revision: 1
    owner: runtime-lead
    source: SC-1
    scenario: Copy one byte buffer without aliasing it
    adr: ADR-01
    contract: copy@1
    acceptance: Mutating the source preserves copied bytes
    checks: {contract: simulator}
```

## Draft and review

Use the elicitation skill and a scoped worker task to draft a proposal in an allowed scratch path. Supply scenarios, negative cases and quantitative boundaries. Check the draft manually before moving it to the documents branch. Register and [submit](reviews.md) it to a requirements-reviewer. Compare Specification, Document and Inputs in the console. Confirm measurable criteria, dependencies, affected stakeholders and verification methods.

```sh
./infrafrontier --root "$ROOT" requirements tree
./infrafrontier --root "$ROOT" requirements coverage
./infrafrontier --root "$ROOT" requirements validate
./infrafrontier --root "$ROOT" requirements export-srs "$OUTPUT"
```

OUTPUT must be a new external file. Missing approvals or mismatched execution records block export. The console Requirements tab reads GET `/api/v1/requirements`.

## Controlled changes

Propose a requirement change, review impact, commit the revised document and submit a new artifact revision with metadata matching the proposed requirement. A document revision can advance independently of a requirement revision. Once approved, use `change approve` to bind the reviewed digest to the change and reset affected task evidence in one transaction. Existing unregistered requirements retain the original change path.
