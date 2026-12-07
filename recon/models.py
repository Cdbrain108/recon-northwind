from typing import Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

from .safety import redact

Action = Literal["block", "ask", "warn", "pass"]
Status = Literal["conflict", "missing", "satisfied", "out_of_scope", "tradeoff", "ambiguous"]


class Source(BaseModel):
    id: str
    title: str
    path: str
    version: str
    rule: str
    why: str


class Finding(BaseModel):
    policy_id: str
    status: Status
    detail: str
    method: Literal["rule", "judge"] = "rule"


class Step(BaseModel):
    title: str
    detail: str
    status: Literal["ok", "flagged", "skipped", "blocked"] = "ok"


class TraceSummary(BaseModel):
    id: str
    created_at: str
    action: Action
    summary: str
    request: str = ""

    @field_validator("request")
    @classmethod
    def redact_request(cls, request: str) -> str:
        return redact(request)


class CheckResult(BaseModel):
    trace_id: str
    action: Action
    summary: str
    next_step: str
    questions: list[str]
    sources: list[Source]


class Trace(TraceSummary):
    next_step: str
    questions: list[str] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    steps: list[Step] = Field(default_factory=list)

    @model_validator(mode="after")
    def withhold_customer_data_request(self) -> Self:
        if any(f.policy_id == "DATA-1" and f.status in {"conflict", "missing"} for f in self.findings):
            self.request = "[Request withheld for customer data review]"
        return self
