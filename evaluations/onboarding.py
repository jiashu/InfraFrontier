"""Exercise managed changes against complete local Git trees in disposable clones."""
import argparse
import json
from pathlib import Path
import tempfile

from .pypto_shapes import SOURCE, shape_probe, run_case
from .rehearsal import PATCH as ERROR_PATCH, PROBE as ERROR_PROBE

HELPER = "python/pypto/aligned_shape.py"
IMPLEMENTATION = """def aligned_shape(shape, width):
    rows, cols = shape
    return rows, cols if cols * width % 32 == 0 else 1
"""
PATCH = f"""
from pathlib import Path
import subprocess
with Path({HELPER!r}).open("x") as output:
    output.write({IMPLEMENTATION!r})
subprocess.run(["git","add",{HELPER!r}],check=True)
subprocess.run(["git","commit","-qm","Normalize unaligned fallback shapes"],check=True)
"""
SHAPES = shape_probe(SOURCE,HELPER)


def onboard(pypto,simpler):
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        shape = run_case(pypto,Path(a),source_path=SOURCE,input_file=SOURCE,edit=HELPER,
            profile="compiler",title="Normalize fallback shapes",contract="alignment@1",
            acceptance="Preserve rows and aligned columns across 512 shape probes",
            cases=512,probe_code=SHAPES,patch=PATCH,full=True)
        source = "python/simpler/errors.py"
        diagnostics = run_case(simpler,Path(b),source_path=source,input_file=source,
            edit="python/simpler/diagnostic.py",profile="runtime",title="Export Simpler diagnostics",
            contract="diagnostics@1",acceptance="Preserve causes and task IDs for 16 exceptions",
            cases=16,probe_code=ERROR_PROBE.replace("src/","python/simpler/"),
            patch=ERROR_PATCH.replace("src/","python/simpler/"),full=True)
        return dict(pypto=shape,simpler=diagnostics)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pypto",type=Path)
    parser.add_argument("simpler",type=Path)
    args = parser.parse_args()
    results = onboard(args.pypto,args.simpler)
    print(json.dumps(results,indent=2))
    if not all(r.get("closed") and r["local_checks"] and not r["failures_after"] for r in results.values()):
        raise SystemExit("Incomplete full checkout rehearsal")
