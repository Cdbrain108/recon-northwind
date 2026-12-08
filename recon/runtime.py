import os
from functools import cache
from pathlib import Path

from dotenv import dotenv_values

from .guardrails import CHECKS
from .judge import GROQ_CHAT_URL, OPENAI_CHAT_URL, OpenAIJudge
from .policies import Policy, load_policies
from .store import TraceStore

ROOT = Path(os.getenv("RECON_ROOT")).resolve() if os.getenv("RECON_ROOT") else Path(__file__).resolve().parents[1]


def _project_settings() -> dict[str, str | None]:
    if os.getenv("PYTHON_DOTENV_DISABLED", "").lower() in {"1", "true", "t", "yes", "y"}:
        return {}
    return dotenv_values(ROOT / ".env", encoding="utf-8-sig")


def _setting(values: dict[str, str | None], name: str) -> str:
    return os.environ.get(name, values.get(name) or "").strip()


@cache
def policies() -> tuple[Policy, ...]:
    corpus = load_policies(ROOT / "northwind")
    if {policy.id for policy in corpus} != CHECKS.keys():
        raise ValueError("Policy pages and local checks must use the same IDs")
    by_id = {policy.id: policy for policy in corpus}
    return tuple(by_id[id_] for id_ in CHECKS)


@cache
def store() -> TraceStore:
    path = ROOT / (_setting(_project_settings(), "RECON_DB") or "data/traces.sqlite3")
    return TraceStore(path)


def model_judge() -> OpenAIJudge | None:
    values = _project_settings()
    model = _setting(values, "RECON_MODEL")
    compatible_url = _setting(values, "RECON_LLM_BASE_URL") or OPENAI_CHAT_URL
    for name, default_model, url in (
        ("RECON_LLM_API_KEY", "gpt-4.1-mini", compatible_url),
        ("RECON_GROQ_API_KEY", "openai/gpt-oss-120b", GROQ_CHAT_URL),
        ("RECON_OPENAI_API_KEY", "gpt-4.1-mini", OPENAI_CHAT_URL),
        ("GROQ_API_KEY", "openai/gpt-oss-120b", GROQ_CHAT_URL),
    ):
        if key := _setting(values, name):
            return OpenAIJudge(key, model or default_model, base_url=url)
    return None
