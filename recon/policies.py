import re
import tomllib
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


def phrase(text: str) -> str:
    return rf"(?<!\w){re.escape(text)}(?!\w)"


def has(text: str, pattern: str) -> bool:
    return re.search(pattern, text, re.IGNORECASE) is not None


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[A-Z]+-\d+$")
    action: Literal["block", "warn"]
    title: str
    terms: tuple[str, ...] = Field(min_length=1)
    questions: tuple[str, ...] = Field(min_length=2, max_length=3)
    rule: str
    why: str
    source: str
    version: str


def load_policies(directory: Path) -> tuple[Policy, ...]:
    policies = []
    for path in sorted(directory.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        parts = re.fullmatch(
            r"# [^\n]+\n\s*```toml\n(.+?)\n```\s*## (Rule|Goal)\n\s*(.+?)\s*## Why\n\s*(.+?)\s*",
            raw,
            re.DOTALL,
        )
        if parts is None:
            raise ValueError(f"Invalid policy format in {path}")
        metadata, heading, rule, why = parts.groups()
        policy = Policy(
            **tomllib.loads(metadata),
            rule=rule,
            why=why,
            source=f"northwind/{path.name}",
            version=sha256(raw.encode()).hexdigest()[:12],
        )
        if heading != {"block": "Rule", "warn": "Goal"}[policy.action]:
            raise ValueError(f"Policy action conflicts with its heading in {path}")
        policies.append(policy)
    ids = {policy.id for policy in policies}
    if not ids or len(ids) != len(policies):
        raise ValueError("Expected a nonempty policy corpus with unique IDs")
    return tuple(policies)


def retrieve(request: str, policies: tuple[Policy, ...]) -> list[Policy]:
    text = " ".join(request.split())
    return [policy for policy in policies if any(has(text, phrase(term)) for term in policy.terms)]
