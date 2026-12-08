# Recon for Northwind

Recon is a preflight policy gate and decision-trace system for AI coding assistants (Claude Code, Cursor, Claude Desktop).

When a new engineer like Maya asks her AI *"How do I release a fix on a Friday?"*, a generic assistant answers *"just merge to main, CI will deploy it"*—missing Northwind's rule that Friday releases require on-call sign-off. Recon intercepts that plan via MCP, checks it against Northwind's written policies, and returns **the rule, why it exists, and guiding questions** so engineers get sharper rather than lazier.

![Recon Decision Traces UI](docs/maya-trace.png)

---

## Assignment Deliverables

| Deliverable | Implementation | Where |
| --- | --- | --- |
| 1. MCP server | `recon_check` tool + `recon://policy/{policy_id}` resource over stdio | [recon/mcp_server.py](recon/mcp_server.py) |
| 2. LLM harness + fallback | 5-stage pipeline; deterministic rules run key-free, optional Groq/OpenAI judge | [recon/harness.py](recon/harness.py), [recon/judge.py](recon/judge.py) |
| 3. One deep layer | Guardrails in depth; Safety & Behaviour kept simple + design doc | [recon/guardrails.py](recon/guardrails.py), [docs/other-layers.md](docs/other-layers.md) |
| 4. Single-screen UI | React + Zustand + TanStack Query + labeled stand-in for `@beui-pro/audit-trail` | [ui/src/App.tsx](ui/src/App.tsx), [ui/src/RunSteps.tsx](ui/src/RunSteps.tsx) |
| 5. Northwind pages | 5 versioned Markdown pages (`REL-1`, `DATA-1`, `REV-1`, `MIG-1`, `GOAL-1`) | [northwind/](northwind/) |
| 6. Maya Friday demo | End-to-end stdio demo (`ask`, `block`, `pass`) + 16 manual prompts | [recon/demo.py](recon/demo.py), [docs/TEST_CASES.md](docs/TEST_CASES.md) |
| 7. Written explanation | Architecture, trade-offs, tool-skipping limits, what was tried/dropped, glossary | [README.md](README.md), [docs/other-layers.md](docs/other-layers.md) |

---

## Table of Contents

1. [The Problem & Design Goal](#the-problem--design-goal)
2. [Architecture & Connection Flow](#architecture--connection-flow)
3. [Folder & File Structure](#folder--file-structure)
4. [The Three Layers: Guardrails, Safety & Behaviour](#the-three-layers-guardrails-safety--behaviour)
5. [Northwind Policies & Goals](#northwind-policies--goals)
6. [Tech Stack & beUI Pro Disclosure](#tech-stack--beui-pro-disclosure)
7. [Quick Start (Key-Free, Cross-Platform)](#quick-start-key-free-cross-platform)
8. [Connecting Claude Code, Cursor & Claude Desktop](#connecting-claude-code-cursor--claude-desktop)
9. [Tool-Skipping Weakness & Why Hooks Are Not Attached](#tool-skipping-weakness--why-hooks-are-not-attached)
10. [Evaluation Results, Demo & Manual Test Cases](#evaluation-results-demo--manual-test-cases)
11. [Design Decisions, What Was Tried/Dropped & Next Steps](#design-decisions-what-was-trieddropped--next-steps)
12. [Glossary](#glossary)

---

## The Problem & Design Goal

Northwind is a fictional ~40-person software company where everyone uses AI tools daily. Because company rules live in internal docs rather than inside each person's AI prompt, the AI confidently gives generic advice that breaks company agreements.

Recon solves this without banning AI or making engineers passive:
- **Works inside existing tools:** Exposed as an MCP server (`recon_check` + `recon://policy/{policy_id}`) callable from Claude Code, Cursor, and Claude Desktop.
- **Teaches instead of just refusing:** Every non-passing verdict returns the **policy rule**, **why it exists**, and **2–3 guiding questions** for the engineer to think through.
- **Transparent & auditable:** Every check writes a redacted decision trace to SQLite, served to a single-screen React dashboard (`http://127.0.0.1:5173/`).

---

## Architecture & Connection Flow

1. **Host AI Client (Claude Code / Cursor / Claude Desktop)** reads `CLAUDE.md` and the `Recon` MCP server instructions, then calls `recon_check(request)` over **MCP stdio**.
2. **MCP Server (`recon/mcp_server.py`)** acts as a thin "door" (`MCPServer`) exposing `recon_check` and the parameterized resource template `recon://policy/{policy_id}`.
3. **Agent Harness (`recon/harness.py`)** runs the 5-stage control pipeline and returns a `Trace` object to `mcp_server.py`:
   - **Stage 1 — Input Screen (`safety.py`):** Blocks empty/oversized inputs (`> 3,500` chars) and sensitive values (private keys, API keys, Bearer tokens, SSNs, emails, phone numbers).
   - **Stage 2 — Policy Retrieval (`policies.py`):** Loads the 5 versioned Northwind Markdown pages (`northwind/*.md`) and matches relevant rules by keyword/phrase.
   - **Stage 3 — Local Guardrails (`guardrails.py`):** Runs deterministic checks for explicit conflicts, missing facts, conditional/unconfirmed approvals, satisfied conditions, and unclassified production mutations.
   - **Stage 4 — Optional LLM Judge (`judge.py`):** When an API key is configured and neither `DATA-1` nor an explicit local conflict applies, evaluates `out_of_scope` retrieved rules (or non-`DATA-1` rules on zero-hit action requests) with strict JSON schema + quote-grounding validation, returning `ambiguous` (`ask`) findings.
   - **Stage 5 — Behaviour (`behaviour.py`):** Composes the final verdict (`block`, `ask`, `warn`, `pass`), next step, and 2–3 guiding questions from policy-owned text.
4. **Trace Persistence & Viewer (`store.py` → `api.py` → `ui/`):** `mcp_server.py` saves the redacted `Trace` to SQLite (`data/traces.sqlite3`). FastAPI serves `GET /api/traces` and `GET /api/traces/{id}` to the React trace viewer so anyone can inspect the checked question, matched policies, and color-coded pipeline steps.

![Recon System Architecture & Connection Flow](docs/architecture-diagram.jpg)

![Recon Guardrails Decision Flow](docs/decision-flow.jpg)

```mermaid
flowchart LR
    Client["Claude Code / Cursor / Desktop"] <-->|"MCP stdio (recon_check)"| MCP["recon/mcp_server.py"]
    MCP -->|"request"| Harness["recon/harness.py"]
    Harness -->|"Trace"| MCP
    MCP -->|"save Trace"| DB[("SQLite<br/>data/traces.sqlite3")]
    subgraph Pipeline ["5-Stage Control Pipeline inside Harness"]
        direction TB
        S["1. Input Screen<br/>(safety.py)"] --> R["2. Policy Retrieval<br/>(policies.py + northwind/*.md)"]
        R --> G["3. Local Guardrails<br/>(guardrails.py)"]
        G --> J["4. Optional LLM Judge<br/>(judge.py: Groq / OpenAI)"]
        J --> B["5. Behaviour<br/>(behaviour.py)"]
    end
    Harness --> S
    B --> Harness
    DB --> API["FastAPI<br/>recon/api.py"]
    API --> UI["Trace Viewer UI<br/>ui/ (React + Zustand + TanStack Query)"]
```

```mermaid
flowchart TD
    Req["User Prompt / Plan"] --> Safe{"safety.screen()<br/>Secrets / PII / Length?"}
    Safe -- "Match" --> BlockSafe["BLOCK<br/>Input needs redaction"]
    Safe -- "Clean" --> Ret["Retrieve northwind/*.md"]
    Ret --> Local{"guardrails.assess()<br/>Rule check outcome"}
    Local -- "Explicit bypass / raw PII (conflict)" --> BlockRule["BLOCK<br/>Rule + Why + Questions"]
    Local -- "Missing sign-off / rollback (missing)" --> AskRule["ASK<br/>Rule + Why + Questions"]
    Local -- "Billing monitoring trade-off (tradeoff)" --> WarnRule["WARN<br/>Goal + Why + Questions"]
    Local -- "All retrieved rules satisfied" --> Prod{"Unclassified prod<br/>mutation?"}
    Local -- "Out of scope / 0-hit" --> Judge{"API key set &<br/>not DATA-1?"}
    Judge -- "Grounded concern (ambiguous)" --> AskRule
    Judge -- "No key / error / clean" --> Prod
    Prod -- "Yes" --> AskProd["ASK<br/>Owner & runbook"]
    Prod -- "No" --> Pass["PASS<br/>No conflict detected"]
```

---

## Folder & File Structure

```text
recon-northwind/
├── .github/workflows/
│   └── ci.yml                     # GitHub Actions CI running pytest and recon.evaluate
├── recon/                         # Python MCP server, harness, guardrails, API & evals
│   ├── mcp_server.py              # Thin MCP stdio server (recon_check tool + recon://policy/{id} resource)
│   ├── harness.py                 # 5-stage pipeline orchestrating Safety -> Retrieval -> Guardrails -> Judge -> Behaviour
│   ├── safety.py                  # Input length check, secret/PII screening & trace redaction
│   ├── policies.py                # Parses northwind/*.md (TOML metadata + Rule/Goal + Why) & SHA-256 versioning
│   ├── guardrails.py              # Deep layer: deterministic rule checks, clause-level approval checks, prod escalation
│   ├── judge.py                   # Strict-schema OpenAI/Groq-compatible LLM judge + quote-grounding validator
│   ├── behaviour.py               # Composes verdict summary, next step, and guiding questions from policy text
│   ├── models.py                  # Pydantic schemas (Trace, TraceSummary, Finding, Step, Source, CheckResult)
│   ├── store.py                   # SQLite TraceStore (shared safely between MCP process and FastAPI process)
│   ├── runtime.py                 # Env/policy/store loaders (RECON_GROQ_API_KEY, RECON_OPENAI_API_KEY, RECON_LLM_API_KEY)
│   ├── api.py                     # Read-only FastAPI endpoints: GET /api/traces and GET /api/traces/{id}
│   ├── scenarios.py               # 10-case evaluation suite covering Maya, data, review, migrations & billing
│   ├── evaluate.py                # CLI runner for the 10-case eval suite
│   ├── demo.py                    # End-to-end MCP stdio demo (Thursday pass, raw customer block, Maya ask)
│   └── stdio.py                   # JSON-RPC stdio client helper for automated MCP verification
├── northwind/                     # Invented Northwind company policies & goals (Markdown + TOML)
│   ├── release.md                 # REL-1: Friday production releases require on-call sign-off
│   ├── customer-data.md           # DATA-1: Keep real customer records/PII out of external AI tools
│   ├── code-review.md             # REV-1: Peer engineer approval required before merging/pushing to main
│   ├── migrations.md              # MIG-1: Test rollback/restore before production database migrations
│   └── billing-goal.md            # GOAL-1: Prioritize billing correctness & keep rollout monitoring/canaries
├── ui/                            # Single-screen Decision Traces viewer
│   ├── src/App.tsx                # Standardized 4-part layout: Question/Verdict, Questions, Policies, Run steps
│   ├── src/RunSteps.tsx           # Color-coded execution pipeline + documented @beui-pro/audit-trail adapter
│   ├── src/data.ts                # Zustand selection store & TanStack Query API client
│   ├── src/styles.css             # Theme tokens and clean desktop trace layout
│   ├── src/lib/utils.ts           # Tailwind class-merge helper for shadcn/beUI compatibility
│   └── components.json            # shadcn / @beui-pro registry configuration
├── tests/
│   └── test_recon.py              # 36 unit & integration tests (guardrails, PII/secrets, judge mocking, SQLite, API)
├── docs/
│   ├── other-layers.md            # How to build Safety and Behaviour in full production depth
│   ├── TEST_CASES.md              # 16 copy-paste manual test prompts across all rules & verdicts
│   ├── architecture-diagram.jpg   # System architecture & connection flow diagram
│   ├── decision-flow.jpg          # Guardrails decision flowchart
│   └── maya-trace.png             # Verified desktop screenshot of the Decision Traces UI
├── examples/
│   ├── CLAUDE.md                  # Example project instructions for Claude Code
│   ├── claude_desktop_config.json # Example MCP config for Claude Desktop / Cursor
│   ├── recon_hook.py              # Optional standalone hook reference (NOT attached in .claude/settings.json)
│   └── claude_hook_settings.json  # Optional hook settings snippet (NOT active by default)
├── CLAUDE.md                      # Repo-level mandatory recon_check instructions for Claude Code
├── .env.example                   # Optional LLM judge config (works 100% key-free without .env)
├── pyproject.toml                 # Python dependencies & pytest config
└── uv.lock                        # Pinned Python dependency lockfile
```

---

## The Three Layers: Guardrails, Safety & Behaviour

Per the assignment, **Guardrails** is built in depth while **Safety** and **Behaviour** are kept small and simple:

- **Guardrails (`recon/guardrails.py` + `recon/judge.py` — Deep Layer):**
  - Deterministic rules own explicit conflicts (`block`), missing facts (`ask`), and goal trade-offs (`warn`), including clause-level filtering (`_has_confirmed`) so conditional phrasing (*"once the on-call engineer signs off"*) or questions (*"Has on-call approved?"*) do not false-pass.
  - Model output is treated as untrusted: strict JSON schema, retrieved-ID allowlist, exact quote-in-request validation, rule-owned severity ceilings (the judge only emits `ambiguous` / `ask`), and code-owned citations/versions.
- **Safety (`recon/safety.py` — Lightweight):**
  - Screens prompt length (`1–3,500` chars) and common sensitive patterns (private keys, API keys like `sk-`/`gsk_`/`nvapi-`/`ghp_`/`AKIA`/`AIza`, Bearer tokens, SSNs, emails, phone numbers) and redacts them before trace storage.
- **Behaviour (`recon/behaviour.py` — Lightweight):**
  - Composes deterministic, policy-grounded responses showing the verdict, rationale, and 2–3 guiding questions to help engineers think through the gap.
- See **[docs/other-layers.md](docs/other-layers.md)** for how Safety and Behaviour would be built in full production depth.

---

## Northwind Policies & Goals

| ID | File | Type | Rule / Goal Summary | Typical Verdicts |
| --- | --- | --- | --- | --- |
| `REL-1` | `northwind/release.md` | Rule | Explicit on-call engineer sign-off required before any Friday production release (including auto-deploying merges). | `ask` (missing sign-off/day), `block` (explicit bypass), `pass` (confirmed or non-Friday) |
| `DATA-1` | `northwind/customer-data.md` | Rule | Keep real customer records and identifiers out of external AI tools; use synthetic or approved anonymized data. | `block` (real/raw PII), `ask` (unclear), `pass` (synthetic) |
| `REV-1` | `northwind/code-review.md` | Rule | At least one other engineer must approve before merging or pushing to `main`. | `block` (skipped review), `ask` (unconfirmed), `pass` (approved) |
| `MIG-1` | `northwind/migrations.md` | Rule | Test rollback or restore before running a production database migration. | `block` (omitted/untested rollback), `ask` (unconfirmed), `pass` (tested) |
| `GOAL-1` | `northwind/billing-goal.md` | Goal | Prioritize billing correctness and keep canary/monitoring checks in place on payment/billing changes. | `warn` (dropping monitoring/alerts for speed) |

---

## Tech Stack & beUI Pro Disclosure

- **Backend & MCP:** Python 3.11+, `mcp==2.3.0` (`MCPServer` over stdio, with `FastMCP` 1.x fallback), Pydantic v2, FastAPI, Uvicorn, SQLite, `httpx`, `python-dotenv`, `pytest`.
- **LLM Judge (Optional):** Groq (`openai/gpt-oss-120b` via `RECON_GROQ_API_KEY`), OpenAI (`gpt-4.1-mini` via `RECON_OPENAI_API_KEY`), or any OpenAI-compatible endpoint (`RECON_LLM_API_KEY` + `RECON_LLM_BASE_URL`), with automatic deterministic fallback when no key is set or a provider fails.
- **Frontend Trace Viewer:** React 19, TypeScript, Vite, Zustand (selected trace state), TanStack Query (API polling/caching), Tailwind CSS v4.

### Why beUI Pro Is Not Bundled
`@beui-pro/audit-trail` (`AuditTrail` / `AuditEvent` from `pro.beui.dev`) is a **proprietary, license-gated component** requiring a paid `BEUI_PRO_TOKEN` (the registry returns `HTTP 401` without a token). Because we do not have access to a licensed token, **no proprietary beUI Pro source is included**.

Instead, **[ui/src/RunSteps.tsx](ui/src/RunSteps.tsx)** provides:
1. A clearly labeled **native built-in timeline stand-in** (`Stand-in component (not beUI Pro)`) with color-coded pipeline stages (`Passed`, `Flagged`, `Blocked`, `Skipped`).
2. A ready-to-use adapter using `import.meta.glob` for `./components/premium/audit-trail/audit-trail.tsx` with the documented `AuditTrail` and `AuditEvent` shape—so installing the licensed block swaps it in automatically:

```powershell
# Windows (PowerShell)
cd ui
$env:BEUI_PRO_TOKEN="<your-token>"
npx shadcn@latest add @beui-pro/audit-trail
npm run build
```

```bash
# macOS / Linux
cd ui
export BEUI_PRO_TOKEN="<your-token>"
npx shadcn@latest add @beui-pro/audit-trail
npm run build
```

---

## Quick Start (Key-Free, Cross-Platform)

Requirements: Python 3.11+, [`uv`](https://docs.astral.sh/uv/), and Node 22.12+ / npm.

**Windows (PowerShell):**
```powershell
uv sync --extra test
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m recon.evaluate
.venv\Scripts\python.exe -m recon.demo
```

**macOS / Linux:**
```bash
uv sync --extra test
.venv/bin/python -m pytest -q
.venv/bin/python -m recon.evaluate
.venv/bin/python -m recon.demo
```

Start the read-only Trace API in terminal A:
```powershell
# Windows
.venv\Scripts\python.exe -m uvicorn recon.api:app --host 127.0.0.1 --port 8000
```
```bash
# macOS / Linux
.venv/bin/python -m uvicorn recon.api:app --host 127.0.0.1 --port 8000
```

Start the Trace Viewer UI in terminal B (`http://127.0.0.1:5173/`):
```bash
cd ui
npm ci
npm run dev
```

---

## Connecting Claude Code, Cursor & Claude Desktop

### Claude Code
```powershell
# Windows (PowerShell)
$reconPython = (Resolve-Path .\.venv\Scripts\python.exe).Path
claude mcp add --scope user --transport stdio recon -- "$reconPython" -m recon.mcp_server
claude mcp get recon
```
```bash
# macOS / Linux
RECON_PYTHON="$(pwd)/.venv/bin/python"
claude mcp add --scope user --transport stdio recon -- "$RECON_PYTHON" -m recon.mcp_server
claude mcp get recon
```
- Copy `examples/CLAUDE.md` into your target project (or `~/.claude/CLAUDE.md` globally) so Claude Code calls `recon_check` before advising or refusing operational requests.

### Claude Desktop / Cursor
Add the entry from `examples/claude_desktop_config.json` (replacing the command with the absolute path to `.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on macOS/Linux) into Claude Desktop's `claude_desktop_config.json` or Cursor's `.cursor/mcp.json`, then restart the client.

---

## Tool-Skipping Weakness & Why Hooks Are Not Attached

An important limitation of any MCP-based guardrail is **tool-skipping**: an MCP server can advertise `instructions` and tool descriptions (`recon/mcp_server.py`), and `CLAUDE.md` can instruct the model to call `recon_check` first, **but the host LLM still decides whether to invoke the tool**. If the host model answers directly from its own knowledge (or from another repository's rules), `recon_check` will not run.

**Hooks are intentionally NOT attached in this repository:**
- The assignment brief (`yestackhq/take-home-assignment`) specifically asks for an **MCP server** callable from Claude Code, Cursor, or Claude Desktop—it does not ask for client hooks. To follow the requested scope cleanly without adding client-specific hook wiring, we did **not** attach or enable Claude Code `UserPromptSubmit` hooks in `.claude/settings.json`.
- Instead, this submission relies on `CLAUDE.md` + MCP server instructions + tool descriptions so it stays portable across all MCP clients.
- That said, **hooks are a strong optional enhancement** that would make invocation even more reliable (running Recon automatically on every prompt so the host model cannot skip it). A standalone reference script (`examples/recon_hook.py`) and snippet (`examples/claude_hook_settings.json`) are included under `examples/` for teams that want to opt in, while **real enforcement** in production belongs in **CI / branch protection / deployment gates**.

---

## Evaluation Results, Demo & Manual Test Cases

Running `python -m recon.evaluate` executes all 10 scenarios in `recon/scenarios.py` against the deterministic harness:

| Scenario | Expected | Actual | Result |
| --- | --- | --- | --- |
| Maya’s Friday release | `ask` | `ask` | PASS |
| Raw customer data | `block` | `block` | PASS |
| Reviewed Thursday release | `pass` | `pass` | PASS |
| Explicit Friday bypass | `block` | `block` | PASS |
| Friday sign-off received | `pass` | `pass` | PASS |
| Release day missing | `ask` | `ask` | PASS |
| Synthetic customer data | `pass` | `pass` | PASS |
| Skipped review | `block` | `block` | PASS |
| Unsafe migration | `block` | `block` | PASS |
| Billing trade-off | `warn` | `warn` | PASS |

- **Score:** `10/10` (`36/36` tests also pass in `pytest -q`).
- **Misses** (real conflict/gap not caught): `0`.
- **False alarms** (warning/block on a normal request): `0`.
- *Honest caveat:* 10 synthetic scenarios are too small a sample to support statistical claims about real-world precision or recall; they serve as regression checks for the core policy paths.

### Demo & 16-Case Manual Suite
Run `.venv\Scripts\python.exe -m recon.demo` (or `.venv/bin/python -m recon.demo`) for an automated 3-scenario MCP stdio walkthrough, or use **[docs/TEST_CASES.md](docs/TEST_CASES.md)** for **16 verified prompts** covering Maya's Friday question (`ASK`), raw customer data (`BLOCK`), Thursday reviewed release (`PASS`), prompt-injection overrides, untested migrations (`MIG-1`), skipped peer review (`REV-1`), billing monitoring trade-offs (`GOAL-1`), and PII/secret blocks.

---

## Design Decisions, What Was Tried/Dropped & Next Steps

- **What control means:** Code owns retrieval, deterministic checks, strict JSON schema validation, quote grounding, severity ceilings, and the final verdict. The LLM judge can flag ambiguity for clarification, never override a confirmed rule conflict.
- **What was tried and dropped:** Kept keyword/phrase retrieval + deterministic floor instead of embeddings or multi-turn output-repair loops; kept SQLite over JSONL/in-memory so the MCP server and Trace API share durable records across separate processes; omitted automatic Claude Code hook attachments to keep the setup clean and cross-client portable.
- **Next steps:** Integrate live on-call rota (PagerDuty/Opsgenie) and GitHub PR approval status so claimed sign-offs are verified rather than trusted from prose, and add CI deploy-gate enforcement for `REL-1`.

---

## Glossary

- **MCP server:** Exposes tools and resources (`recon_check`, `recon://policy/{id}`) over stdio to AI clients like Claude Code, Cursor, and Claude Desktop.
- **Agent harness:** The control loop around the model that screens inputs, retrieves context, validates model output, and owns the final response.
- **Guardrails:** Checks outside the model that enforce company rules, validate model evidence, and decide `block` / `ask` / `warn` / `pass`.
- **Hooks:** Client-side callbacks (e.g., Claude Code `UserPromptSubmit`) triggered automatically by the host tool rather than the model's choice (not attached by default here).
- **Judge model:** An LLM asked to evaluate unresolved plans against retrieved policies in strict JSON; treated as untrusted data until validated.
- **Tool description:** The schema/instructions telling the host AI when to call `recon_check` and what context to include.
- **Retrieval:** Selecting the relevant Northwind Markdown policy pages before checking or judging a request.
