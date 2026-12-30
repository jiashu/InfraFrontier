# Local review console

## Start a session

For an enrolled project, sign in and select **Readiness** to inspect stages, blockers and referenced revisions. Follow the [lifecycle guide](lifecycle.md) to verify the current revision, then record your decision in the review interface. Offline reports cannot submit decisions.

From a trusted coordinator account install the optional dependencies into the CLI environment. Prepare a managed project with an [open review](reviews.md).

```sh
python3 -m pip install -r requirements.txt -r requirements-console.txt
./infrafrontier --root "$ROOT" serve --port 8765
```

Open http://127.0.0.1:8765/ on this computer. Enter the contents of your enrolled reviewer key. Never enter a key on GitHub Pages. Stop the service with Ctrl+C. Keep this port private. The console uses loopback HTTP for trusted workstations. Avoid remote forwarding and shared browser profiles.

## Review walkthrough

```text
My reviews → Artifact → Document / Diff / Inputs
           → Comment / Block → Resolve
           → Approve revision / Request changes / Defer / Reject
```

Inspect the revision and digest first. Documents appear as plain text for safe inspection. Diff compares the preceding revision. Resolve your blocking comments before approving. The last required vote completes approval. Use All reviews for closed submissions, Artifacts for previous snapshots, Tasks for dependencies and evidence, Overview for integration and releases, and Audit for recorded review actions. Use the CLI for enrollment, submissions and line-specific comments.

Sign out before switching accounts. Sessions expire after 15 minutes and a refresh requires signing in again. A conflict means the review changed, an input drifted or the action is forbidden. Refresh and inspect the latest state. Regenerate the offline dashboard separately. It carries no session or approval controls.

## Local API

Use JSON under `/api/v1/`. POST requests require the precise browser Origin and application/json. POST session with a key field returns user and csrf plus an HttpOnly SameSite=Strict cookie. Subsequent requests need that cookie and X-Review-Token containing csrf. Logout closes the server session. Access is limited to active reviewer roles. Reviewers can inspect project-wide documents and may act on assigned reviews.

```text
POST session | logout
GET  project | artifacts | reviews | audit
GET  artifacts/{id} | artifacts/{id}/revisions/{revision}
GET  reviews/{id}
POST reviews/{id}/comments
POST reviews/{id}/decisions
```

Write bodies contain action, data, sha256 and version. Use the review digest and current event count. Comments accept comment or resolve. Decisions accept approve, request-changes, reject or defer. Data contains the comment fields, comment ID under comment, revision for approval or reason for other decisions. HTTP 403 requires checking identity and origin. HTTP 409 requires checking the inputs and state.
