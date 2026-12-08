"""Optional Claude Code UserPromptSubmit hook (hard enforcement example).

Copy or reference this from .claude/settings.json if you want Claude Code
to run Recon automatically on every prompt instead of relying on the model
to call recon_check.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from recon.harness import check
from recon.runtime import model_judge, policies, store


def format_context(trace) -> str:
    relevant = {f.policy_id for f in trace.findings if f.status != "out_of_scope"}
    cited = [s for s in trace.sources if s.id in relevant]
    lines = [
        f"Recon (Northwind guardrail) checked this prompt -> {trace.action.upper()} ({trace.summary}).",
        f"Next step: {trace.next_step}",
    ]
    for src in cited:
        lines.append(f"Rule {src.id} ({src.title}): {src.rule} Why: {src.why}")
    if trace.questions:
        lines.append("Questions to ask the user:")
        lines.extend(f"- {q}" for q in trace.questions)
    lines.append("Follow this verdict. Relay the rule, rationale, and questions; never bypass or invent approvals.")
    return "\n".join(lines)


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        prompt = (payload.get("prompt") or "").strip()
        if not prompt:
            return 0
        trace = check(prompt, policies(), model_judge())
        if trace.action != "pass" or trace.sources:
            store().add(trace)
        if trace.action != "pass":
            print(json.dumps({
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": format_context(trace),
                }
            }))
    except Exception as err:  # noqa: BLE001 - a hook must never crash the host session
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": f"Recon hook failed ({type(err).__name__}); call recon_check manually.",
            }
        }))
    return 0


if __name__ == "__main__":
    if isinstance(sys.stdin, io.TextIOWrapper):
        sys.stdin.reconfigure(encoding="utf-8-sig")
    raise SystemExit(main())
