# InfraFrontier change log

## v5.0.1 · Development baseline

Use `python3 dev.py bootstrap` for a dedicated environment, `doctor` for prerequisites and `check` for version consistency, bilingual guide validation and a temporary Pages build. The [roadmap](ROADMAP.md) links each milestone to its acceptance criteria. No project state migration is required. Production qualification remains separate.

## v5.0.0 · Lifecycle readiness

The CLI, authenticated console, API and offline report share a revision-bound view of stage gates, reviewer actions, affected artifacts and integration status. See [Lifecycle orchestration](doc/source/en/lifecycle.md).

The platform milestone combines generic project tests with one human-reviewed InfraFrontier cycle. The cycle closed with all seven stages complete, 14 approved current artifacts, 20 review records and 11 passing evidence checks. A restore drill verified 27 objects. The local exercise did not deploy software. Production qualification remains separate.

### Upgrade from 4.9.4

Use an identified managed project enrolled in a lifecycle. Existing projects can inspect [identity and migration](doc/source/en/isolation.md) before enrollment. Reading readiness does not change the project or approve a gate. Contributors running the complete regression suite need Node.js 18 or later for the console rendering checks.

[Earlier releases](doc/design/releases.md)
