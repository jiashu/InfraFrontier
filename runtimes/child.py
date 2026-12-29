"""Receive ephemeral configuration by pipe. Do not print SDK errors or credentials."""
from contextlib import redirect_stdout
from dataclasses import asdict
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
import sys
from .base import RuntimeResult, TaskContext
from .registry import ADAPTERS
from .supervisor import record


def main():
    name, contract, options, filename = json.load(sys.stdin)
    ctx = TaskContext(**contract)
    log = Path(filename)
    options["home"] = str(log.with_suffix(".home"))
    os.chdir(ctx.workspace)

    def emit(event, **details):
        record(log, ctx, name, event, **details)

    try:
        with redirect_stdout(sys.stderr):
            result = ADAPTERS[name].execute(ctx, options, emit)
    except HTTPError as error:
        result = RuntimeResult("failed", f"provider HTTP {error.code}")
    except (URLError, TimeoutError):
        result = RuntimeResult("failed", "provider connection failed or timed out")
    except Exception as error:
        result = RuntimeResult("failed", type(error).__name__)
    print(json.dumps(asdict(result)))


if __name__ == "__main__":
    main()
