import re

MAX_REQUEST_LENGTH = 3500

EMAIL_ADDRESS = r"[\w.!#$%&'*+/=?^_`{|}~-]+@(?:[\w-]+\.)+[\w-]+"

SENSITIVE_PATTERNS = (
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    r"\b(?:sk-(?:proj-)?[a-z0-9_-]{16,}|(?:gsk_|nvapi-)[a-z0-9_-]{16,}|gh[pousr]_[a-z0-9]{20,}|AKIA[A-Z0-9]{16}|AIza[a-z0-9_-]{20,})\b",
    r"\bbearer\s+[a-z0-9._-]{20,}\b",
    r"\b\d{3}-\d{2}-\d{4}\b",
    EMAIL_ADDRESS,
    r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\w)",
)


def screen(request: str) -> str | None:
    if not request.strip() or len(request) > MAX_REQUEST_LENGTH:
        return "Describe the proposed action in 1 to 3,500 characters."
    if any(re.search(pattern, request, re.IGNORECASE) for pattern in SENSITIVE_PATTERNS):
        return "Remove credential-like or sensitive values and describe the plan using placeholders."
    return None


def redact(request: str) -> str:
    cleaned = " ".join(request.split())
    for pattern in SENSITIVE_PATTERNS:
        cleaned = re.sub(pattern, "[REDACTED]", cleaned, flags=re.IGNORECASE)
    return cleaned if len(cleaned) <= 500 else cleaned[:497].rstrip() + "..."
