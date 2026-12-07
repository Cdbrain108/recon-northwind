from itertools import zip_longest

from .models import Action, Finding
from .policies import Policy

NEXT_STEPS = {
    "block": "Pause this plan. Resolve the policy conflict before proceeding.",
    "ask": "Confirm the missing facts before committing to the plan, then rerun the check.",
    "warn": "Review the trade-off with the change owner before proceeding.",
    "pass": "Continue with your team's normal process and confirm any approvals it requires.",
}


def compose(findings: list[Finding], policies: list[Policy]) -> tuple[Action, str, str, list[str]]:
    by_id = {policy.id: policy for policy in policies}
    conflicts = [f for f in findings if f.status == "conflict"]
    missing = [f for f in findings if f.status in {"missing", "ambiguous"}]
    warnings = [f for f in findings if f.status == "tradeoff"]

    if conflicts:
        action, summary = "block", f"Policy conflict · {by_id[conflicts[0].policy_id].title}"
    elif missing:
        action, summary = "ask", f"Confirmation needed · {by_id[missing[0].policy_id].title}"
    elif warnings:
        action, summary = "warn", f"Goal trade-off · {by_id[warnings[0].policy_id].title}"
    else:
        action, summary = "pass", "No conflict detected"

    question_sets = [by_id[f.policy_id].questions for f in conflicts + missing + warnings]
    questions = [question for group in zip_longest(*question_sets) for question in group if question]
    return action, summary, NEXT_STEPS[action], questions[:3]
