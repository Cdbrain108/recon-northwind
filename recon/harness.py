from collections.abc import Callable
from datetime import datetime, timezone
from uuid import uuid4

import httpx

from .behaviour import compose
from .guardrails import INFORMATION, INTENT, assess, needs_production_review
from .judge import Judgment, grounded
from .models import Finding, Source, Step, Trace
from .policies import Policy, has, retrieve
from .safety import screen

Judge = Callable[[str, list[Policy]], Judgment]


def cite(policy: Policy) -> Source:
    return Source(id=policy.id, title=policy.title, path=policy.source, version=policy.version, rule=policy.rule, why=policy.why)


def review_with_judge(
    request: str,
    retrieved: list[Policy],
    all_policies: tuple[Policy, ...],
    findings: list[Finding],
    judge: Judge | None,
) -> Step:
    if judge is None:
        return Step(title="Model judge", detail="Disabled. The decision used local policy checks.", status="skipped")
    if any(policy.id == "DATA-1" for policy in retrieved):
        return Step(title="Model judge", detail="Skipped external processing because the request may concern customer data.", status="skipped")
    if any(finding.status == "conflict" for finding in findings):
        return Step(title="Model judge", detail="Skipped because an explicit policy conflict was already detected.", status="skipped")
    if retrieved:
        candidate_ids = {finding.policy_id for finding in findings if finding.status == "out_of_scope"}
        candidates = [policy for policy in retrieved if policy.id in candidate_ids]
    else:
        text = " ".join(request.split())
        if has(text, INFORMATION) and not has(text, INTENT):
            candidates = []
        else:
            candidates = [policy for policy in all_policies if policy.id != "DATA-1"]
        candidate_ids = {policy.id for policy in candidates}
    if not candidates:
        return Step(title="Model judge", detail="Skipped because no additional policy interpretation was needed.", status="skipped")
    try:
        judgment = judge(request, candidates)
        if not grounded(judgment, request, candidate_ids):
            raise ValueError("Judge returned ungrounded findings")
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        return Step(title="Model judge", detail="The provider failed or returned invalid evidence. Kept the local policy findings.", status="skipped")

    prompts = {
        "possible_conflict": "The judge flagged a possible conflict. Confirm the policy applicability with the owner.",
        "missing_context": "The judge flagged missing context. Confirm the policy requirements before proceeding.",
    }
    by_id = {policy.id: policy for policy in candidates}
    for concern in judgment.concerns:
        finding = Finding(
            policy_id=concern.policy_id, status="ambiguous", detail=prompts[concern.reason], method="judge",
        )
        index = next((i for i, existing in enumerate(findings) if existing.policy_id == concern.policy_id), None)
        if index is not None:
            findings[index] = finding
        else:
            retrieved.append(by_id[concern.policy_id])
            findings.append(finding)
    judge_status = "flagged" if judgment.concerns else "ok"
    return Step(title="Model judge", detail=f"Accepted {len(judgment.concerns)} grounded concern(s) for clarification.", status=judge_status)


def check(request: str, policies: tuple[Policy, ...], judge: Judge | None = None) -> Trace:
    trace_id = str(uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    issue = screen(request)
    if issue:
        return Trace(
            id=trace_id, created_at=timestamp, action="block", summary="Input needs redaction or cleanup",
            request="[Blocked: sensitive or invalid input redacted]",
            next_step=issue, steps=[Step(title="Input screen", detail=issue, status="blocked")],
        )

    candidates = retrieve(request, policies)
    findings = [assess(policy.id, request) for policy in candidates]
    matched_ids = ", ".join(p.id for p in candidates)
    retrieval_detail = (
        f"Matched {len(candidates)} of {len(policies)} Northwind policy pages ({matched_ids})."
        if candidates else f"Matched 0 of {len(policies)} Northwind policy pages."
    )
    local_status = (
        "blocked" if any(f.status == "conflict" for f in findings)
        else "flagged" if any(f.status in {"missing", "tradeoff"} for f in findings)
        else "ok"
    )
    finding_summary = " · ".join(f"{f.policy_id}: {f.status.replace('_', ' ')}" for f in findings)
    local_detail = f"Evaluated {len(findings)} candidate check(s) ({finding_summary})." if findings else "No candidate policy checks triggered locally."
    steps = [
        Step(title="Input screen", detail="The description passed the length and sensitive-pattern checks.", status="ok"),
        Step(title="Policy retrieval", detail=retrieval_detail, status="ok"),
        Step(title="Local guardrails", detail=local_detail, status=local_status),
        review_with_judge(request, candidates, policies, findings, judge),
    ]
    action, summary, next_step, questions = compose(findings, candidates)
    if action == "pass" and needs_production_review(request) and all(f.status == "out_of_scope" for f in findings):
        action, summary = "ask", "Confirmation needed · Unclassified production change"
        next_step = "Confirm the applicable production procedure with the system owner before proceeding."
        questions = ["Who owns this production system?", "Which runbook or approval covers the proposed change?"]
    decision_status = "blocked" if action == "block" else "flagged" if action in {"ask", "warn"} else "ok"
    steps.append(Step(title="Decision", detail=next_step, status=decision_status))
    return Trace(
        id=trace_id, created_at=timestamp, action=action, summary=summary, request=request,
        next_step=next_step, questions=questions,
        sources=[cite(policy) for policy in candidates], findings=findings, steps=steps,
    )
