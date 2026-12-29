"""Optional DeepSeek Harness SDK, one isolated home per attempt."""
from importlib import metadata
from pathlib import Path
from threading import Event, Thread
from pm.model import require
from .base import Adapter, RuntimeResult


class DSH(Adapter):
    capabilities = ("local", "edits", "sdk", "session", "usage")

    def preflight(self, options):
        try:
            import deepseek_harness
            version = metadata.version("deepseek-harness-sdk")
        except ImportError:
            raise ValueError("Install requirements-dsh.txt") from None
        require(version == "0.3.0rc2", "Install the tested version in requirements-dsh.txt")
        require(options.get("permission_mode", "workspace-write") == "workspace-write"
                and options.get("profile", "sdk") == "sdk", "Expected sdk with workspace-write")

    def execute(self, context, options, emit):
        from deepseek_harness import DeepSeekHarness
        session_id = "if-" + context.task["lease"]["id"]
        usage = dict(model_calls=0, tool_calls=0, tokens=0)
        home = Path(options["home"])
        home.mkdir(mode=0o700)
        emit("session", session=session_id)

        def observe(notification):
            event = notification.payload.get("event", {})
            kind = event.get("type")
            if kind == "step/start":
                usage["model_calls"] += 1
            elif kind == "tool/call":
                usage["tool_calls"] += 1
            elif kind == "assistant/message":
                counts = event["data"].get("usage") or {}
                usage["tokens"] += counts.get("inputTokens", 0) + counts.get("outputTokens", 0)
            else:
                return
            emit(kind, **usage)
            if any(value > options["max_"+key] for key,value in usage.items()):
                raise OverflowError("budget")

        with DeepSeekHarness(dsh_home=str(home), cwd=str(context.workspace),
                             runtime_cwd=str(context.workspace), model=options["model"],
                             api_key=options["api_key"], base_url=options["base_url"],
                             approval_requests=True, max_tokens=options["max_tokens"], request_timeout_seconds=60) as harness:
            blocked = Event()
            client = harness.client

            def deny_requests():
                while True:
                    try:
                        request = client.next_request()
                        blocked.set()
                        client.respond(request.id, {"outcome":"rejected"})
                    except Exception:
                        # The SDK closes the request queue when the session terminates.
                        return

            Thread(target=deny_requests,daemon=True).start()
            session = harness.start_session(session_id)
            require(Path(session.get_working_directory()).resolve() == context.workspace, "Wrong DSH workspace")
            mode = session.run("/permission workspace-write")
            require(mode.finish_reason == "completed" and mode.final_response == "preset workspace-write",
                    "DSH permission setup failed")
            result = session.run(context.prompt(), on_notification=observe)
            if blocked.is_set():
                return RuntimeResult("handoff","permission requested",session_id,usage)
            reason = result.finish_reason
            if reason != "completed":
                return RuntimeResult("failed", "incomplete DSH turn", session_id, usage)
            return RuntimeResult("completed", session=session_id, usage=usage)
