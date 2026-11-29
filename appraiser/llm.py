"""Headless Claude Code wrapper. LLM output is untrusted text."""
from __future__ import annotations

import json
import subprocess
from typing import Callable, Optional, Sequence

from . import config


class LLMError(RuntimeError):
    """Any failure of the model call."""


class LLMTimeout(LLMError):
    pass


# runner(cmd, prompt, timeout) -> (returncode, stdout, stderr); injectable for tests
Runner = Callable[[list, str, int], tuple]


def _default_runner(cmd: list, prompt: str, timeout: int) -> tuple:
    try:
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                           timeout=timeout, cwd=str(config.ROOT))
    except subprocess.TimeoutExpired as e:
        raise LLMTimeout(f"claude timed out after {timeout}s") from e
    except OSError as e:
        raise LLMError(f"cannot run claude: {e}") from e
    return p.returncode, p.stdout, p.stderr


def build_command(tools: Sequence[str], add_dirs: Sequence[str], model: Optional[str]) -> list:
    """Prompt goes via stdin (so variadic flags can't swallow it)."""
    cmd = [config.CLAUDE_BIN, "-p", "--output-format", "json",
           "--no-session-persistence", "--permission-mode", "dontAsk",
           f"--tools={','.join(tools)}"]
    if tools:
        cmd.append(f"--allowedTools={','.join(tools)}")
    for d in add_dirs:
        cmd += ["--add-dir", str(d)]
    cmd += ["--model", model or config.CLAUDE_MODEL]
    return cmd


def run_claude(prompt: str, *, tools: Sequence[str] = (), add_dirs: Sequence[str] = (),
               timeout: int = 120, model: Optional[str] = None,
               runner: Optional[Runner] = None) -> str:
    """Run `claude -p` and return the model's result text."""
    cmd = build_command(tools, add_dirs, model)
    rc, out, err = (runner or _default_runner)(cmd, prompt, timeout)
    if rc != 0:
        raise LLMError(f"claude exit {rc}: {(err or out or '')[:300]}")
    try:
        data = json.loads(out)
    except (ValueError, TypeError) as e:
        raise LLMError("claude output is not JSON") from e
    if not isinstance(data, dict) or data.get("is_error") or not isinstance(data.get("result"), str):
        raise LLMError("claude returned an error result")
    return data["result"]
