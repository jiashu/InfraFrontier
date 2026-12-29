"""Noninteractive Codex CLI with JSON events and workspace-write sandbox."""
import json
import os
from pathlib import Path
import shutil
import subprocess
from pm.model import require
from .base import Adapter, RuntimeResult


class Codex(Adapter):
    capabilities = ("local", "edits", "session", "usage")

    def preflight(self, options):
        require(shutil.which("codex"), "Install Codex CLI")
        if "fixture_port" in options:
            require(type(options["fixture_port"]) is int and 0 < options["fixture_port"] < 65536, "Invalid fixture port")
            return
        require(subprocess.run(["codex","login","status"], capture_output=True, timeout=15).returncode == 0,
                "Sign in to Codex before dispatch")

    def execute(self, context, options, emit):
        command = ["codex","--ask-for-approval","never","exec","--json","--sandbox","workspace-write"]
        if options.get("model"):
            command += ["--model",options["model"]]
        env = None
        if "fixture_port" in options:
            home = Path(options["home"])
            home.mkdir(mode=0o700)
            env = dict(PATH=os.environ["PATH"],HOME=str(home),CODEX_HOME=str(home))
            url = f'http://127.0.0.1:{options["fixture_port"]}/v1'
            command += ["--ephemeral","-c",'model_provider="fixture"',"-c",
                        f'model_providers.fixture={{name="Fixture",base_url="{url}",wire_api="responses"}}']
        session, complete, usage = "", False, {"tool_calls":0}
        with subprocess.Popen(command + ["-"], cwd=context.workspace, stdin=subprocess.PIPE, env=env,
                              stdout=subprocess.PIPE, text=True) as proc:
            proc.stdin.write(context.prompt())
            proc.stdin.close()
            for line in proc.stdout:
                item = json.loads(line)
                kind = item["type"]
                if kind == "thread.started":
                    session = item["thread_id"]
                    emit("session", session=session)
                elif kind in ("turn.failed","error"):
                    return RuntimeResult("failed", "Codex error", session)
                elif kind == "item.completed":
                    item = item.get("item",{})
                    if item.get("type") in ("tool_call","command_execution","file_change","mcp_tool_call"):
                        usage["tool_calls"] += 1
                        if usage["tool_calls"] > options["max_tool_calls"]:
                            proc.kill()
                            return RuntimeResult("failed", "tool budget", session, usage)
                    emit("item.completed")
                elif kind == "turn.completed":
                    complete = True
                    counts = item.get("usage") or {}
                    usage["tokens"] = counts.get("input_tokens",0) + counts.get("output_tokens",0)
            if proc.wait() or not complete or usage.get("tokens",0) > options["max_tokens"]:
                return RuntimeResult("failed", "incomplete or over budget", session, usage)
        return RuntimeResult("completed", session=session, usage=usage)
