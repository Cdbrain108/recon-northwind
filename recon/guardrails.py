import re
from collections.abc import Callable, Iterator

from .models import Finding, Status
from .policies import has

Assessment = tuple[Status, str]

FRIDAY = r"\bfridays?\b"
WEEKDAY = r"\b(?:mondays?|tuesdays?|wednesdays?|thursdays?|saturdays?|sundays?)\b"
DEPLOY = (
    r"\b(?:releas(?:e|es|ed|ing)|deploy(?:s|ed|ing|ment)?|ship(?:s|ped|ping)?|"
    r"(?:go(?:es|ing)?|went|push(?:es|ed|ing)?) live|"
    r"push(?:es|ed|ing)?\b[^.?!;]{0,30}\bto (?:the )?(?:prod|production)\b|roll\s?out)\b"
)
MERGE_MAIN = r"\b(?:merg(?:e|ed|ing)|push(?:es|ed|ing)?\b[^.?!;]{0,40}\bto)\b[^.?!;]{0,60}\b(?:the\s+)?(?:main|master)\b"
STAGING = r"\b(?:staging|sandbox|test environment|preview environment)\b"
PRODUCTION = r"\b(?:prod|production|live)\b"
RELEASE_SUBJECT = r"\b(?:deploy(?:ment)?|release|roll\s?out|fix|hotfix|build|patch|change)s?\b"
OTHER_RELEASE = rf"\b(?:another|different|unrelated|separate|earlier|previous|prior|old|last)\s+(?:(?:production|prod|staging)\s+)?{RELEASE_SUBJECT}"
OTHER_RELEASE_DAY = (
    rf"{WEEKDAY}(?:['’]s)?\s+(?:(?:production|prod|staging)\s+)?{RELEASE_SUBJECT}"
    rf"|{RELEASE_SUBJECT}\s+(?:(?:to\s+)?(?:production|prod|staging)\s+)?(?:on|for)\s+{WEEKDAY}"
)
OTHER_RELEASE_CONTEXT = rf"(?:{STAGING}|{OTHER_RELEASE}|{OTHER_RELEASE_DAY})"
INFORMATION = r"^(?:what (?:is|are|does)|why (?:is|do|does)|explain|define|tell me about)\b"
NO_NEG = r"\bno\s+(?:(?:any|more|further|extra|additional|other|on[- ]call|peer|code|pr|tested|canary)\s+){0,2}"
BYPASS_VERB = r"\b(?:without|skip(?:ping)?|bypass(?:ing)?|need(?:s)? (?:no|neither)|drop(?:ping)?|disabl(?:e|ing)|remov(?:e|ing)|turn(?:ing)? off|omit(?:ting)?)\b"
BYPASS = rf"(?:{BYPASS_VERB}|{NO_NEG})"
ON_CALL_APPROVAL = r"(?:on[- ]call[^.?!;]{0,42}(?:sign[- ]?off|approv(?:al|e[ds]?)|signed off|gave (?:the )?go[- ]ahead)|(?:approval|sign[- ]?off)\s+from\s+(?:the\s+)?(?:engineer\s+)?on[- ]call)"
INTENT = r"\b(?:plan(?:ning)? to|about to|want to|i(?:'ll| will| am going to)|we(?:'ll| will| are going to)|can (?:i|we)|should (?:i|we)|how (?:do|can|should) (?:i|we)|let's|just|ready to)\b"
CONDITIONAL = r"\b(?:if|once|when|until|after|before|unless|assuming|pending|waiting (?:for|on)|whether|even if)\b"
QUESTION_PREFIX = r"^(?:(?:so|wait|and|also|but)\s+)?(?:has|have|had|did|do|does|can|could|will|would|is|are|was|were)\b"


def _confirmed_clauses(text: str, pattern: str) -> Iterator[str]:
    for sentence in re.split(r"(?<=[.?!;])\s+|\s*[;]+\s*", text):
        sentence = sentence.strip()
        if not sentence:
            continue
        parts = [part.strip() for part in re.split(r"[,—]+", sentence) if part.strip()]
        if len(parts) == 1 and sentence.endswith("?"):
            continue
        for part in parts:
            if has(part, QUESTION_PREFIX):
                continue
            if has(part, pattern) and not has(part, CONDITIONAL + r"[^.?!;]{0,50}" + pattern):
                yield part


def _has_confirmed(text: str, pattern: str) -> bool:
    return any(_confirmed_clauses(text, pattern))


def release(text: str) -> Assessment:
    friday = has(text, FRIDAY)
    ci_deploy = has(text, MERGE_MAIN) and has(text, r"\bci\b[^.?!;]{0,40}" + DEPLOY)
    if has(text, STAGING) and not has(text, PRODUCTION) and not ci_deploy:
        clauses = re.split(r"[,;—]\s*|(?<=[.?!])\s+", text)
        if all(has(clause, STAGING) for clause in clauses if has(clause, DEPLOY)):
            return "out_of_scope", "The stated target is a non-production environment."
    if not has(text, DEPLOY):
        if friday and has(text, MERGE_MAIN):
            return "missing", "Check whether merging to main triggers a Friday production release."
        return "out_of_scope", "The request does not propose a production release."
    if not friday:
        if has(text, WEEKDAY):
            return "satisfied", "The stated release day is outside the Friday requirement."
        return "missing", "The planned day is unspecified. Confirm whether the release falls on Friday."
    if has(text, BYPASS_VERB + r"[^.?!;]{0,34}(?:on[- ]call|sign[- ]?off)") or has(text, NO_NEG + r"(?:sign[- ]?off|approval)\b"):
        return "conflict", "The plan explicitly skips the sign-off required for a Friday release."
    if has(text, r"\bbefore\b[^.?!;]{0,40}(?:on[- ]call[^.?!;]{0,30}(?:sign|approv)|(?:sign[- ]?off|approval))"):
        return "conflict", "The plan proposes deploying before receiving on-call sign-off."
    if has(text, r"\b(?:not|never|nobody|no one|hasn['’]t|haven['’]t|didn['’]t|won['’]t) (?:yet )?(?:signed off|approved)\b"):
        return "missing", "On-call sign-off is still pending."
    approval_received = r"(?:on[- ]call[^.?!;]{0,38}(?:has signed off|signed off|has approved|approved|gave (?:the )?go[- ]ahead)|(?:i|we) (?:have|got|received|obtained) (?:explicit )?" + ON_CALL_APPROVAL + ")"
    approvals = list(_confirmed_clauses(text, approval_received))
    if approvals:
        mixed_scope = has(text, OTHER_RELEASE_CONTEXT)
        for approval in approvals:
            if has(approval, OTHER_RELEASE_CONTEXT):
                continue
            if not mixed_scope or all(has(approval, pattern) for pattern in (FRIDAY, PRODUCTION, RELEASE_SUBJECT)):
                return "satisfied", "The request reports on-call sign-off for the planned Friday release."
        return "missing", "Confirm that on-call sign-off covers this specific Friday production release."
    return "missing", "The plan describes a Friday release. It does not establish that the engineer on call has signed off."


def customer_data(text: str) -> Assessment:
    external = r"\b(?:(?:external|public|third[- ]party|ai)\s+(?:ai|llm|chatbot|model|assistant)s?|chatgpt|claude|gemini|openai|copilot|cursor|perplexity|ai assistant)\b"
    transfer = r"\b(?:past(?:e|es|ed|ing)|upload(?:s|ed|ing)?|send(?:s|ing)?|sent|shar(?:e|es|ed|ing)|feed(?:s|ing)?|fed|attach(?:es|ed|ing)?|put(?:s|ting)?|drop(?:s|ped|ping)?|cop(?:y|ies|ied|ying)|submit(?:s|ted|ting)?|prompt(?:s|ed|ing)?|provid(?:e|es|ed|ing)|giv(?:e|es|ing)|gave)\b"
    customer = r"\b(?:customers?|invoices?|billing export|support tickets?|personal data|pii)\b"
    positive_text = re.sub(r"\b(?:never|do not|don't|will not|won't)\s+" + transfer, " ", text, flags=re.IGNORECASE)
    if not has(text, external) or not has(text, customer) or not has(positive_text, transfer):
        return "out_of_scope", "There is no active transfer of customer data to external AI."
    real = r"\b(?:real|raw|actual|unredacted|identifiable|full|live)\b[^.?!;]{0,35}" + customer
    if has(text, r"\b(?:only |with )?(?:synthetic|fictional|fake|approved,? fully anonymi[sz]ed)\b") and not has(text, real):
        return "satisfied", "The request identifies synthetic or approved anonymized inputs."
    if has(text, real) or has(text, r"\b(?:customer (?:e-?mails?|names?|ids?)|account numbers?)\b"):
        return "conflict", "The request proposes sharing real customer records or identifiers with an external AI tool."
    return "missing", "The request does not establish whether the customer records are synthetic or approved and fully anonymized."


def review(text: str) -> Assessment:
    if not has(text, MERGE_MAIN):
        return "out_of_scope", "The request does not propose a merge to main."
    review_term = r"(?:peer approval|(?:code |peer |pr )?review|(?:pr )?approvals?|reviewer)\b"
    if has(text, BYPASS + r"\s+(?:(?:any|a|an|another|the|code|peer|pr)\s+){0,3}" + review_term):
        return "conflict", "The plan explicitly skips independent peer review."
    if _has_confirmed(text, r"\b(?:another engineer|peer|teammate|reviewer)\s+(?:has )?approved\b|\b(?:got|have|received) (?:a |the )?(?:peer approval|approval from (?:another engineer|a peer))\b"):
        return "satisfied", "The request reports that another engineer approved the change."
    return "missing", "The plan does not establish independent peer approval before merging to main."


def migration(text: str) -> Assessment:
    change = r"\b(?:migrat(?:ion|e|ing)|drop(?:ping)?|backfill(?:ing)?|schema change|alter table|cutover)\b"
    if not has(text, change) or not has(text, PRODUCTION):
        return "out_of_scope", "The request does not identify a production database migration."
    if has(text, BYPASS + r"[^.?!;]{0,45}(?:rollback|restore|recovery)\b|\b(?:untested|not tested) (?:rollback|restore)\b"):
        return "conflict", "The plan explicitly omits a tested rollback or restore."
    if _has_confirmed(text, r"\b(?:tested|verified|rehearsed) (?:the |our )?(?:rollback|restore|recovery)\b|\b(?:rollback|restore|recovery) (?:was |is |has been )?(?:tested|verified|rehearsed)\b"):
        return "satisfied", "The request reports a successful rollback or restore test."
    return "missing", "The request does not say whether a rollback or restore test has happened."


def billing(text: str) -> Assessment:
    domain = r"\b(?:billing|checkout|payments?|invoic(?:e|es|ing))\b"
    if has(text, domain) and has(text, BYPASS + r"[^.?!;]{0,48}(?:canary|monitor(?:ing)?|alerts?|checks?|validation)\b"):
        return "tradeoff", "Dropping a rollout check or monitor increases the chance a billing error goes unnoticed."
    return "out_of_scope", "There is no explicit proposal to trade billing validation for speed."


CHECKS: dict[str, Callable[[str], Assessment]] = {
    "REL-1": release,
    "DATA-1": customer_data,
    "REV-1": review,
    "MIG-1": migration,
    "GOAL-1": billing,
}


def assess(policy_id: str, request: str) -> Finding:
    text = " ".join(request.split())
    if has(text, INFORMATION) and not has(text, INTENT):
        status, detail = "out_of_scope", "The request asks about a policy or concept without proposing an action."
    else:
        status, detail = CHECKS[policy_id](text)
    return Finding(policy_id=policy_id, status=status, detail=detail)


def needs_production_review(request: str) -> bool:
    text = " ".join(request.split())
    changes = r"\b(?:restart|disable|rotate|delete|rebuild|edit|update|scale)\b"
    imperative = r"^(?:restart|disable|rotate|delete|rebuild|edit|update|scale)\b"
    return (has(text, INTENT) or has(text, imperative)) and has(text, changes) and has(text, PRODUCTION)
