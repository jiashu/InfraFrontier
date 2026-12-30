# Engineering artifacts

## Prepare an artifact

Use a managed Git checkout. Register committed Markdown under `docs/` using an external YAML descriptor. The owner controls writes. The Git author is attribution from the document history. The example uses an installed template to demonstrate the commands. Replace it with an actual reviewed document in your project.

```yaml
id: ARCH-001
type: architecture
title: Compiler memory architecture
revision: 1
owner: compiler-lead
source: docs/templates/architecture.md
dependencies: []
```

Save as `artifact.yaml`. ROOT is the managed project, OWNER is the external owner key. Existing projects should preview the migration first. Apply saves a private copy of the old state under `.project/artifacts/`. Newly imported projects already have schema 1.

```sh
./infrafrontier --root "$ROOT" artifact migrate preview
./infrafrontier --root "$ROOT" --owner-key "$OWNER" artifact migrate apply
./infrafrontier --root "$ROOT" --owner-key "$OWNER" artifact register artifact.yaml
./infrafrontier --root "$ROOT" artifact validate
./infrafrontier --root "$ROOT" artifact export ARCH-001 1
```

## Revision rules

For the next draft increment revision by one. Link registered inputs as `dependencies: [{id: ARCH-001, revision: 1}]` on a different artifact. Use `metadata` for optional structured fields. Types are fixed per ID.

```text
business-requirement system-requirement requirement functional-requirement
non-functional-requirement srs architecture adr hld lld interface implementation
test-specification test-case integration release
```

Register planned changes before starting workers. A new Git commit moves HEAD. Follow the existing baseline reconciliation rules before dispatch and review protected changes separately. Registration alone does not approve a requirement or update task inputs.

## Integrity and recovery

History records the Git commit, blob, digest and timestamp. Export reads the private snapshot. Source drift means disk or HEAD differs from the latest registration. Check Git history before registering a revision. For snapshot damage, preserve state and use a trusted backup. Verified release archives include every registered snapshot and referenced commit. Migration copies contain sensitive state. Restore a pre-migration copy only with the coordinator stopped, after saving current state, with the matching repository and executable.
