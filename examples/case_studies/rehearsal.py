"""Exercise two trusted source modules in temporary repositories. Never deploy."""
import argparse
import json
from pathlib import Path
import tempfile
from .pypto_shapes import pilot, run_case

IMPLEMENTATION = """def diagnostic(error):
    return dict(message=str(error), code=error.code, domain=error.domain,
                severity=error.severity, layer_id=error.layer_id,
                task_key=list(error.task_key) if error.task_key is not None else None,
                causes=[diagnostic(cause) for cause in error.remote_cause])
"""
PATCH = f"""
from pathlib import Path
import subprocess
Path("src/diagnostic.py").write_text({IMPLEMENTATION!r})
subprocess.run(["git","add","src/diagnostic.py"],check=True)
subprocess.run(["git","commit","-qm","Export structured Simpler diagnostics"],check=True)
"""
PROBE = """
import json, runpy
from pathlib import Path
errors = runpy.run_path('src/errors.py')
diagnostic = runpy.run_path('src/diagnostic.py')['diagnostic'] if Path('src/diagnostic.py').exists() else None
results = []
for i, name in enumerate(errors['__all__']):
    error = errors[name]('test',code=i,domain='scheduler',severity='Warning',task_key=(3,i),layer_id=0)
    remote = errors['RemoteError']('remote',remote_cause=[error])
    expected = dict(message='test', code=i,domain='scheduler',severity='Warning',
                    task_key=[3,i],layer_id=0,causes=[])
    if diagnostic:
        value = json.loads(json.dumps(diagnostic(remote)))
        results.append(int(value['causes']==[expected] and value['message']=='remote' and value['task_key'] is None))
    else:
        results.append(0)
print(json.dumps(dict(values=results)))
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pypto",type=Path)
    parser.add_argument("simpler",type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        shape = pilot(args.pypto,Path(a))
        diagnostics = run_case(args.simpler,Path(b),source_path="python/simpler/errors.py",
            input_file="src/errors.py",edit="src/diagnostic.py",profile="runtime",
            title="Add JSON diagnostics for Simpler exceptions", contract="diagnostics@1",
            acceptance="Preserve nested causes and task identifiers for 16 exported error classes",
            cases=16,probe_code=PROBE,patch=PATCH)
        print(json.dumps(dict(pypto=shape,simpler=diagnostics,deployed=False),indent=2))
        if not all(r.get("closed") for r in (shape,diagnostics)):
            raise SystemExit("Incomplete rehearsal")


if __name__=="__main__":
    main()
