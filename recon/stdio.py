"""Small JSON-RPC probe used by the demo and candidate audit."""

import json
import os
import subprocess
from itertools import count
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from typing import Any


class StdioProbe:
    def __init__(self, command: list[str], cwd: Path, env: dict[str, str] | None = None):
        self.process = subprocess.Popen(
            command, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8",
        )
        self.inbox: Queue[str] = Queue()
        self.ids = count(1)
        assert self.process.stdout is not None
        Thread(target=self._read, daemon=True).start()

    def _read(self):
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.inbox.put(line)
        self.inbox.put("")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        assert self.process.stdin is not None
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=5)
        assert self.process.stdout is not None
        self.process.stdout.close()

    def send(self, method: str, params: dict[str, Any] | None = None, *, notify: bool = False, timeout: float = 60.0):
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notify:
            message["id"] = next(self.ids)
        assert self.process.stdin is not None
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        if notify:
            return None

        while True:
            try:
                line = self.inbox.get(timeout=timeout)
            except Empty as error:
                raise TimeoutError(f"No stdio response for {method}") from error
            if not line:
                raise RuntimeError(f"Server exited before replying to {method}")
            reply = json.loads(line)
            if reply.get("id") == message["id"]:
                if "error" in reply:
                    raise RuntimeError(f"{method} failed: {reply['error']['code']}")
                return reply["result"]

    def initialize(self) -> dict:
        info = self.send("initialize", {
            "protocolVersion": "2025-11-25", "capabilities": {},
            "clientInfo": {"name": "recon-demo", "version": "1.0"},
        })
        self.send("notifications/initialized", notify=True)
        return info


def local_demo_environment() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    for var in ("RECON_OPENAI_API_KEY", "RECON_GROQ_API_KEY", "RECON_LLM_API_KEY", "GROQ_API_KEY"):
        env[var] = ""  # Keep the scripted demo deterministic, even with a project .env.
    return env
