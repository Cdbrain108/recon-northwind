import os
from functools import cache
from pathlib import Path

from dotenv import load_dotenv

from .guardrails import CHECKS
from .judge import GROQ_CHAT_URL, OPENAI_CHAT_URL, OpenAIJudge
from .policies import Policy, load_policies
from .store import TraceStore

ROOT = Path(os.getenv("RECON_ROOT")).resolve() if os.getenv("RECON_ROOT") else Path(__file__).resolve().parents[1]


@cache
def policies() -> tuple[Policy, ...]:
    corpus = load_policies(ROOT / "northwind")
    if {policy.id for policy in corpus} != CHECKS.keys():
        raise ValueError("Policy pages and local checks must use the same IDs")
    by_id = {policy.id: policy for policy in corpus}
    return tuple(by_id[id_] for id_ in CHECKS)


@cache
def store() -> TraceStore:
    load_dotenv(ROOT / ".env")
    path = ROOT / (os.getenv("RECON_DB") or "data/traces.sqlite3")
    return TraceStore(path)


@cache
def model_judge() -> OpenAIJudge | None:
    load_dotenv(ROOT / ".env")
    if generic_key := os.getenv("RECON_LLM_API_KEY", "").strip():
        base_url = os.getenv("RECON_LLM_BASE_URL", "").strip() or OPENAI_CHAT_URL
        model = os.getenv("RECON_MODEL", "").strip() or "gpt-4.1-mini"
        return OpenAIJudge(generic_key, model, base_url=base_url)
    if groq_key := os.getenv("RECON_GROQ_API_KEY", "").strip():
        model = os.getenv("RECON_MODEL", "").strip() or "openai/gpt-oss-120b"
        return OpenAIJudge(groq_key, model, base_url=GROQ_CHAT_URL)
    if openai_key := os.getenv("RECON_OPENAI_API_KEY", "").strip():
        model = os.getenv("RECON_MODEL", "").strip() or "gpt-4.1-mini"
        return OpenAIJudge(openai_key, model, base_url=OPENAI_CHAT_URL)
    return None
