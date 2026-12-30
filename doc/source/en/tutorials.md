# Practical tutorials

## A local release from an empty directory

Start in the InfraFrontier checkout with Git and the base dependencies installed. Run the first two blocks in one shell. A new temporary parent avoids overwriting older work. The example creates local Git history and private test credentials. It simulates all roles.

```sh
LAB=$(mktemp -d)
IF="$PWD/infrafrontier"
python3 examples/reference/demo.py "$LAB/run"
ROOT="$LAB/run/project"
"$IF" --root "$ROOT" status
"$IF" --root "$ROOT" --json performance
"$IF" --root "$ROOT" release-check
"$IF" --root "$ROOT" dashboard
```

Expect T01 in Done, one submitted and accepted attempt, and ready set to true for the local integration. Open the printed HTML path. Trace should show FR-01 at revision 2. In Releases, check that example is closed. Follow [the executable tutorial](../../../examples/reference/demo.py) to see which role performed each transition.

```sh
"$IF" --root "$ROOT" --owner-key "$LAB/run/owner" backup "$LAB/archive" > "$LAB/meta.json"
DIGEST=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["manifest_sha256"])' "$LAB/meta.json")
"$IF" restore-check "$LAB/archive" "$DIGEST"
rc=0
"$IF" --root "$ROOT" qualify "$LAB/archive" "$DIGEST" > "$LAB/readiness.json" || rc=$?
test "$rc" = 2
python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert r["checks"]["recovery"] and not r["ready_for_review"]; print(r["missing"])' "$LAB/readiness.json"
```

The drill verifies a temporary repository. Qualification should still identify seven gaps. Compare the [gate definitions](qualification.md). Preserve the digest separately for a real backup. Keep the lab private while inspecting it.

## Plan a Python change

Continue in the lab. This exercise creates a proposed baseline and two Python files under separate write scopes. It never imports the plan into the completed project.

```sh
mkdir -p "$LAB/src/pkg"
printf 'from . import codec\n' > "$LAB/src/pkg/api.py"
printf 'def encode(x): return bytes(x)\n' > "$LAB/src/pkg/codec.py"
python3 - "$LAB/base.yaml" <<'PY'
from pathlib import Path
import sys, yaml
data = yaml.safe_load(Path("examples/reference/baseline.yaml").read_text())
data["tasks"]["T01"].update(title="Implement codec", paths=["pkg/api.py","pkg/codec.py"])
Path(sys.argv[1]).write_text(yaml.safe_dump(data))
PY
"$IF" decompose "$LAB/base.yaml" T01 > "$LAB/split.yaml"
"$IF" --root "$LAB/src" advise imports "$LAB/split.yaml" > "$LAB/proposed.yaml"
cat "$LAB/proposed.yaml"
```

T01-01 now depends on T01-02. The proposal keeps incoming dependencies and expands references to the original task to include all children. Review titles, checks and budgets. Each child inherits an attempt budget and must independently pass the requirements assigned to it. Split contracts where needed. Static imports cannot reveal generated code or dynamic loading.

## PyPTO and Simpler onboarding

These optional examples have no role in platform release approval.

Use trusted Git checkouts. Set PYPTO and SIMPLER to local roots at the revisions in [the recorded run](../../../evaluations/onboarding-summary.json). The programs execute Python from committed HEAD. Inspect source and use an isolated account.

```sh
git -C "$PYPTO" rev-parse HEAD
git -C "$SIMPLER" rev-parse HEAD
python3 -m evaluations.rehearsal "$PYPTO" "$SIMPLER"
python3 -m evaluations.onboarding "$PYPTO" "$SIMPLER"
```

**PyPTO.** The module rehearsal modifies a copy of the generator. The full checkout rehearsal keeps the protected test generator intact and adds a helper in python/pypto. For the recorded input, 113 of 512 bounded probes initially failed and zero failed after normalization. Check row preservation and aligned column behavior before generalizing the result.

**Simpler.** The exercise adds a diagnostic serializer under python/simpler and checks nested error causes and task identifiers across 16 exception classes. The initial failures reflect a missing feature. Use the repository containing python/simpler/errors.py.

Both runs use disposable trees, deterministic workers, simulated reviewers and a rollback drill. The full trees omit submodule contents. For a real adoption, use the compiler or runtime profile, review protected paths, define upstream builds in independent CI and separately validate device behavior.

## Compare native and DSH

Use a fresh output directory per run. The scripted case requires permission to bind a loopback HTTP server and supplies a known solution. Real adapters process the response and submit changes.

```sh
python3 -m pip install -r requirements-dsh.txt
python3 -m evaluations.pilot "$LAB/pair" --matched-pair --case alignment --repeats 1
```

For a live run, prepare a private copy of [the template](../../../examples/runtimes.yaml). Enable only native and dsh, configure identical model and base URL, and set the specified credential variable. The following preflight checks local settings and reports the number of trials.

```sh
python3 -m evaluations.pilot "$LAB/live" --live-config "$CONFIG" --matched-pair --case alignment --repeats 1 --preflight
```

Removing --preflight sends prompts, incurs possible charges and executes generated code locally. Only proceed on an isolated host with approved quotas. Inspect trials.jsonl and summary.json, including failures and token coverage. Each case still uses simulated review. The [earlier 72 trials](../../../evaluations/matched-summary.json) used fixtures. They measure adapter integration only.
