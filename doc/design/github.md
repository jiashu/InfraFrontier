# GitHub and CI integration

In v4.0 the PR argument also accepts `auto` for a unique matching candidate. Inspect workflow IDs with `github-workflows`. See [CI discovery](../source/en/qualification.md#bind-independent-ci) for the complete sequence.

GitHub access is optional. Install and authenticate GitHub CLI with read access to issues, pull requests and Actions for the target repository. All network operations here use GET on github.com. None posts comments, opens or merges PRs, pushes commits, or starts workflows. The existing `github-issues FILE MILESTONE` export reader remains available offline.

## Discover work and checks

```sh
./infrafrontier github-sync OWNER/REPO M1
./infrafrontier github-workflows OWNER/REPO
./infrafrontier github-pr OWNER/REPO 17
./infrafrontier github-runs OWNER/REPO FULL_HEAD_SHA
```

Issue synchronization returns open issue proposals, excludes pull requests and leaves the project unchanged. Review the proposed owner, priority, paths and checks before importing work. Never execute issue text. Workflow discovery lists numeric workflow IDs. Run inspection shows the event, branch and status for a full commit hash.

## Bind a project to GitHub checks

Add the following top-level mapping to the approved baseline before import. Replace the example values with those from the target repository. It applies to every managed candidate in that cycle. Omit the mapping to keep local attestation.

```yaml
github:
  repository: team/project
  base_branch: main
  event: pull_request
  workflow_ids: [42, 77]
```

The operator publishes the candidate and opens a same-repository PR through the team's normal process. With the CI actor key and the independently collected local manifest, run

```sh
./infrafrontier --root PROJECT --actor-key CI_KEY github-attest T01 MANIFEST 17
```

The gate requires an open, non-draft PR targeting the configured branch. For each required workflow it checks the latest matching run for the exact candidate SHA, source branch, repository and event. A pull_request event must explicitly link to that PR. A push event instead matches the source branch and SHA. Missing, incomplete, stale or unsuccessful evidence blocks advancement. If GitHub omits PR linkage or reports a different SHA the gate fails closed. GitHub Actions can test a synthetic merge revision. Configure the trusted workflow to check out the candidate itself and collect independent evidence against that same SHA.

The coordinator reads GitHub outside the project lock, rechecks the PR after fetching runs and validates candidate, lease, policy and CI identity under lock. Plain attest cannot bypass the gate. The resulting record includes the reviewable PR metadata and run IDs. Independent review, integration and release controls remain required. There is no continuous monitoring after attestation. Protect target workflow definitions, credentials, CI execution and branch policies separately.

See [GitHub REST workflow runs](https://docs.github.com/en/rest/actions/workflow-runs) and the [gate tests](../../tests/test_github.py). The repository's validation workflow tests InfraFrontier itself. It does not attest a target project's changes.
