# Human review handbook

## Assign reviewers

Start with a registered [artifact](artifacts.md). The owner enrolls independent named accounts with separate private key files outside the checkout. Choose reviewers by artifact type. The original task review command remains separate.

| Role | Artifact types |
|---|---|
| requirements-reviewer | Requirements and SRS |
| architecture-reviewer | architecture, adr |
| design-reviewer | hld, lld, interface |
| verification-reviewer | test-specification, test-case |
| integration-reviewer | integration, release |
| review | implementation |

Optionally set `metadata.reviewers` to a list of required names and `metadata.review_due` to a quoted ISO date on the descriptor. The deadline is advisory. Set `metadata.author` to the author account if Git uses another display name. The coordinator rejects matching author or owner names. Administrators must verify identities and keep keys separate. Local capabilities cannot rule out aliases or shared credentials.

```sh
./infrafrontier --root "$ROOT" --owner-key "$OWNER" enroll ann architecture-reviewer "$KEYS/ann"
./infrafrontier --root "$ROOT" --owner-key "$OWNER" enroll bob architecture-reviewer "$KEYS/bob"
./infrafrontier --root "$ROOT" --owner-key "$OWNER" artifact submit ARCH-001 1 ann bob
./infrafrontier --root "$ROOT" --actor-key "$KEYS/ann" reviews pending
```

## Review the exact revision

Use the returned review ID in place of RV-1. Inspect the exported snapshot and compare the previous revision when available. Check requirement coverage, design alternatives, component boundaries, failure modes and verification criteria. A new blocking comment clears prior votes. The thread author must resolve each blocking comment.

```yaml
text: Explain the ownership invariant for shared buffers.
blocking: true
start: 1
end: 1
```

Save as `comment.yaml`. Omit both line fields for a document comment. Add `reply_to: C1` to reply. Use the following steps only after the question has been addressed and each reviewer has examined the document independently.

```sh
./infrafrontier --root "$ROOT" reviews show RV-1
./infrafrontier --root "$ROOT" artifact export ARCH-001 1
./infrafrontier --root "$ROOT" --actor-key "$KEYS/ann" reviews comment RV-1 comment.yaml
./infrafrontier --root "$ROOT" --actor-key "$KEYS/ann" reviews resolve RV-1 C1
./infrafrontier --root "$ROOT" --actor-key "$KEYS/ann" reviews approve RV-1 1
./infrafrontier --root "$ROOT" --actor-key "$KEYS/bob" reviews approve RV-1 1
```

## Revision and audit

Defer to leave the review open. Request changes using a YAML file with a nonempty `reason` or reject with an inline explanation. Both close the current submission. Commit the correction, register the next revision and submit it again. The prior review becomes superseded. Replace retired reviewers in a fresh revision. Rotate compromised keys immediately. Review events preserve decisions, actors, timestamps and approval digests in private coordinator state. Document approval alone cannot authorize implementation or release.
