# Isolated onboarding

## Prepare a local repository

Keep the configuration outside the repository. Inspection reports the committed revision, dirty state, and profile suggestions based on directory names. Only committed content enters the copy. Review trusted repositories and input files before installation.

```sh
./infrafrontier project inspect ../sample
./infrafrontier project init-config ../sample project.yaml
./infrafrontier project validate project.yaml
./infrafrontier project preview project.yaml
./infrafrontier project onboard project.yaml "$FINGERPRINT"
./infrafrontier --root managed/sample project status
```

Set `FINGERPRINT` to the reviewed preview fingerprint. Review the SHA, preserved files, conflicts, templates, destination and input digests. Changes require another preview. The default destination uses the source directory name.

## Configuration

```yaml
version: 1
project: {id: sample, name: Sample, repository: ../sample, revision: HEAD, profile: generic}
workspace: {mode: isolated, destination: managed/sample}
engineering: {baseline: engineering/baseline.yaml, policy: engineering/policy.yaml, workflow: feature}
execution: {runtime: native, configuration: private/runtimes.yaml}
verification: {plans: [checks/unit.yaml]}
resources: {agents: 4, reviewers: 2}
```

Paths resolve from the configuration. Only version, project and workspace sections are required. Use a full policy derived from `policies/default.yaml`. A supplied baseline must pass the managed import and initializes the selected lifecycle. Omit it for a prepared repository awaiting manual baseline import. Counts describe intended staffing. They do not enroll users. Check plans are copied for separate review and never executed during onboarding.

## Custody and recovery

The detached checkout has local coordinator Git settings and no push remote. Existing guidance and templates are preserved. Reserved directories, submodules and unsafe path collisions block installation. Store runtime configuration outside the source with mode 0600. Use environment references for secrets. Runtime selection without configuration only records intent.

Keep `managed/sample.private/owner.key` and input copies private. Overview shows the onboarding snapshot for managed copies. For current task state use `status`. A handled failure removes newly created copies. After interruption inspect both directories and retry into a fresh destination.
