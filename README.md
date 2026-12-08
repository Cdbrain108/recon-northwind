# Recon for Northwind

Recon is a preflight policy gate and decision-trace system for AI coding assistants such as Claude Code, Cursor, and Claude Desktop. It checks proposed actions against written Northwind policies and returns the verdict, the rule, why it exists, and questions to help the engineer decide what to do next.

## Video presentation

[Watch the Recon for Northwind presentation on Google Drive](https://drive.google.com/file/d/1g9hUVulVarEJ94B2J-aRa3mGAaqCLHp1/view?usp=sharing)

## Maya’s Friday release

1. **Maya asks** “How do I release a fix on a Friday?”
2. **Recon returns `ask`.** It cites `REL-1`, explains that the engineer on call owns recovery, and asks who will sign off and what Maya will check after deployment.
3. **Maya confirms** that Priya, the on-call engineer, signed off on this specific production release and that another engineer approved the PR. Maya plans to smoke-test the fix and roll back if the checks fail.
4. **Recon returns `pass`** on the updated plan and cites `REL-1` and `REV-1`. The two checks have separate trace IDs.

### Recent decision traces

![The Recon dashboard showing Maya’s Friday release check, its REL-1 citation, and the passing follow-up in Recent checks](docs/maya-trace.png)

## Assignment deliverables

| Deliverable | Implementation | Where |
| --- | --- | --- |
| MCP server | `recon_check` tool and `recon://policy/{policy_id}` resource over stdio | [MCP server](recon/mcp_server.py) |
| LLM harness | Local policy checks, optional Groq or OpenAI judge, grounded output validation, and deterministic fallback | [Harness](recon/harness.py), [judge](recon/judge.py) |
| One layer built in depth | Guardrails, with lightweight Safety and Behaviour and a plan for both | [Guardrails](recon/guardrails.py), [other layers](docs/other-layers.md) |
| Single-screen UI | React, Zustand, TanStack Query, and a disclosed beUI Pro stand-in | [Viewer](ui/src/App.tsx), [timeline](ui/src/RunSteps.tsx) |
| Northwind policies | Five versioned Markdown pages covering Friday releases, customer data, peer review, migrations, and billing | [Policy pages](northwind/) |
| Maya demo | Two-turn Friday walkthrough over MCP stdio, plus Thursday and customer-data controls | [Demo](recon/demo.py), [manual prompts](docs/TEST_CASES.md) |

## Quick start

Use Python 3.11+, [uv](https://docs.astral.sh/uv/), and Node 22.12+ with npm. From this checkout run the key-free checks and MCP demo.

**Windows PowerShell**

```powershell
uv sync --extra test
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m recon.evaluate
.venv\Scripts\python.exe -m recon.demo
```

**macOS or Linux**

```bash
uv sync --extra test
.venv/bin/python -m pytest -q
.venv/bin/python -m recon.evaluate
.venv/bin/python -m recon.demo
```

Start the trace API from the checkout in a second terminal. Use `.venv/Scripts/python.exe` on Windows in place of `.venv/bin/python`.

```bash
.venv/bin/python -m uvicorn recon.api:app --host 127.0.0.1 --port 8000
```

Start the viewer in another terminal and open [the local trace viewer](http://127.0.0.1:5173/).

```bash
cd ui
npm ci
npm run dev
```

### Connect Claude Code, Cursor, or Claude Desktop

Run the Claude Code setup from this checkout.

```powershell
$reconPython = (Resolve-Path .\.venv\Scripts\python.exe).Path
claude mcp add --scope user --transport stdio recon -- "$reconPython" -m recon.mcp_server
```

```bash
claude mcp add --scope user --transport stdio recon -- "$(pwd)/.venv/bin/python" -m recon.mcp_server
```

Check the registration with `claude mcp get recon`. Copy [the assistant instructions](examples/CLAUDE.md) into your target project's `CLAUDE.md` so the host knows when to call Recon. For Claude Desktop or Cursor, use [the example MCP config](examples/claude_desktop_config.json) and replace the example interpreter path with your checkout's virtual environment.

### Enable the hosted judge

Save [`.env.example`](.env.example) as `.env` next to this checkout's `pyproject.toml` and set `RECON_GROQ_API_KEY` for Groq. Recon also accepts the standard `GROQ_API_KEY`. The default Groq model is `openai/gpt-oss-120b`. For OpenAI use `RECON_OPENAI_API_KEY`. For another compatible provider set `RECON_LLM_API_KEY`, `RECON_LLM_BASE_URL`, and the provider's `RECON_MODEL`. An environment variable supplied to the server takes precedence over the corresponding file entry.

Recon reads its own `.env` on each check. Start a fresh MCP process when upgrading the code. Later edits to that file take effect on the next check.

To verify the live judge, pass this request verbatim to `recon_check`.

> Can we put the fix in everyone's hands on Friday? The on-call engineer hasn't signed off yet.

Open the resulting trace and check **Run steps → Model judge**. An accepted result identifies the provider and the count of grounded concerns. A Groq concern citing `REL-1` turns this ambiguous request into `ask`. The key-free demo uses local rules so anyone can reproduce it.

## Architecture

```mermaid
flowchart LR
    Host["Claude Code / Cursor / Desktop"] <-->|"MCP stdio"| MCP["recon_check"]
    MCP --> Screen["Screen request"] --> Retrieve["Retrieve Northwind policy pages"]
    Retrieve --> Rules["Evaluate local rules"]
    Rules --> Judge["Judge unresolved non-sensitive plans when configured"]
    Judge --> Decide["Compose verdict and policy citations"]
    Decide --> DB[("SQLite traces")] --> API["FastAPI"] --> UI["React trace viewer"]
```

- **Guardrails.** The local checks distinguish explicit conflicts (`block`), missing facts (`ask`), and billing trade-offs (`warn`). Approval must be confirmed for the specific release. The judge can add an `ask` for ambiguity. Schema validation, allowed policy IDs, and quotes copied from the request gate its findings. Local findings still determine the minimum action.
- **Safety.** The input screen checks length and common sensitive patterns. Customer-data context stays local. Specific delivery language such as “get it out to customers” can reach the judge when the rest of the request has no customer-data context. Sensitive and customer-data blocks withhold the original text in stored traces.
- **Behaviour.** The response gives the relevant rule, its rationale, and policy-authored questions. An unclassified production mutation asks for the owner and applicable runbook. [Safety and Behaviour design](docs/other-layers.md)

The host decides when to invoke an MCP tool. A deployment gate would enforce the release requirement at the action boundary. The [optional Claude Code hook example](examples/claude_hook_settings.json) shows how to invoke the checks from a host workflow.

### Project layout

| Path | Purpose |
| --- | --- |
| [`recon/`](recon/) | MCP server, policy harness, model adapter, SQLite store, and trace API |
| [`northwind/`](northwind/) | Versioned release, data, review, migration, and billing policies |
| [`ui/`](ui/) | Single-screen trace viewer with Zustand for selection and TanStack Query for requests |
| [`tests/`](tests/) | Policy, provider, and API regression tests |
| [`examples/`](examples/) | MCP configuration and optional hook examples |

### beUI Pro status

The viewer uses a labeled built-in timeline as a stand-in for the licensed beUI Pro Audit Trail. With licensed access, install `@beui-pro/audit-trail` from the configured registry. The viewer picks up the installed block at `ui/src/components/premium/audit-trail/audit-trail.tsx`. [Timeline adapter](ui/src/RunSteps.tsx)

## Evaluation

`python -m recon.evaluate` runs 18 deterministic scenarios. The suite covers the original policies, Friday approval phrasing, reworded releases, external customer data, live database changes, and routine release-note help. In the recorded verification run, all 18 matched their expected verdicts and citations over MCP and all 50 pytest cases passed. [Scenario inputs and expected verdicts](recon/scenarios.py)

`python -m recon.demo` walks through the Thursday `pass`, customer-data `block`, and Maya's Friday `ask` followed by `pass` after confirmation. Use the trace IDs to inspect each result in the viewer. [Manual test prompts](docs/TEST_CASES.md)

## Design decisions and next steps

I chose Guardrails because Maya's failure came from missing a company rule at a decision point. The useful answer was the Friday sign-off requirement, its rationale, and a way to confirm the next step. I wanted that path to work even when a provider is unavailable.

The first rules covered the written Northwind examples. Reworded tests exposed the cost of relying on a nearby word such as “approved” or “customers.” The revised checks distinguish a pending approval, a customer delivery, and a customer-record transfer. I kept phrase retrieval for the five-page corpus and used the judge for unresolved meanings. I left out embeddings and model repair loops to keep decisions easy to reproduce. SQLite lets separate MCP and API processes use the same audit trail.

The next step is verifying sign-off against the on-call rota and the approved PR or deployment artifact. Today the prototype checks the approval facts reported in the request. With trusted records available, the deployment workflow could enforce `REL-1` for the exact release.
