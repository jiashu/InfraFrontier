# Project identity and scale

## Bind a coordinator

A project alias can repeat. New coordinators generate an independent opaque `project_id`. Isolated onboarding automatically requires matching IDs in new candidate and integration task manifests and check log headers. Direct `init` keeps support for older unlabelled evidence until the owner migrates. A supplied conflicting ID is always rejected.

```sh
./infrafrontier --root "$ROOT" project identity
./infrafrontier --root "$ROOT" --owner-key "$OWNER" project migrate "$FINGERPRINT"
./infrafrontier --root "$ROOT" collect "$TREE" "$PLAN" "$EVIDENCE"
./infrafrontier --root "$ROOT" restore-check "$ARCHIVE" "$DIGEST"
```

Back up existing evidence, finish active work and review the identity fingerprint before migration. The one-way update preserves historical evidence and records the previous state digest. Collect new evidence with the matching coordinator. Checkouts registered as Git worktrees also identify their coordinator. An independent clone needs the explicit root. Bind each nested task manifest to the same project. A project ID distinguishes records and provides no proof of who ran a check. Keep CI, owner and reviewer keys private and separate.

Restore checks under an initialized root reject another project's backup. Use a neutral directory to verify historical archives in isolation. Copying coordinator state duplicates its identity. Onboard a fresh repository for a distinct project. After migrating a pre-existing scenario, start a new run.

## Reproduce measurements

```sh
python3 -m qualification.scale
python3 -m qualification.scale google-chrome
```

The browser option requires Playwright and Chrome. The synthetic workload creates three projects with 1,000 document metadata records, 500 requirements, 500 tasks and 5,000 edges each. Five review sessions read project overviews concurrently. A macOS Python 3.12 sample used 469,547 state bytes per project, 174,489,600 peak process bytes, 0.003 seconds for all three graphs and 0.019 seconds for all dashboard renders. Concurrent reads took 2.47–3.16 seconds. Browser timing is measured separately in CI. These are observations on generated metadata, without large attachments, model calls or production traffic.

Portability checks exercise onboarding, identity, archives and human-mode pause on Python 3.10 Linux. Layout tests include Python, C++, CMake, nested packages, documentation and harness paths. They check repository handling without building each language toolchain.
