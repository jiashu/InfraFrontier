"""Resolve only explicitly installed adapters and reviewed local configuration."""
import os
from pathlib import Path
from urllib.parse import urlsplit
import yaml
from pm.model import require
from .base import Subprocess
from .native import Native
from .remote import SSH
from .dsh import DSH
from .codex import Codex

ADAPTERS = {"ssh": SSH(), "subprocess": Subprocess(), "native": Native(), "dsh": DSH(), "codex": Codex()}


def config(root):
    path = Path(root) / ".project/runtimes.yaml"
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    require(isinstance(data, dict), "Expected a runtime configuration mapping")
    return data


def resolve(data, name):
    name = name or data.get("default_runtime")
    require(name in ADAPTERS and name != "subprocess", "Select a named runtime or supply an explicit command")
    options = dict(data.get("runtimes", {}).get(name, {}))
    require(options.get("enabled") is True, f"Enable {name} in .project/runtimes.yaml")
    execution = data.get("execution", {})
    for key, default in (("max_model_calls", 40), ("max_tool_calls", 100), ("max_tokens", 64000)):
        options[key] = execution.get(key, default)
        require(type(options[key]) is int and options[key] > 0, "Invalid " + key)
    require("api_key" not in options, "Use credential_env")
    if name in ("native", "dsh"):
        require(options.get("model"), "Specify a model")
        key = options.get("credential_env", "DEEPSEEK_API_KEY")
        require(os.environ.get(key), f"Missing credential environment variable {key}")
        options["api_key"] = os.environ[key]
        url = urlsplit(options.setdefault("base_url", "https://api.deepseek.com"))
        require(url.hostname and url.username is None and url.password is None and
                not url.query and not url.fragment and url.port != 0 and
                (url.scheme == "https" or (url.scheme == "http" and url.hostname in ("localhost","127.0.0.1","::1"))),
                "Use HTTPS or a loopback endpoint")
    ADAPTERS[name].preflight(options)
    return name, options
