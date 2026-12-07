try:
    from mcp.server.mcpserver import MCPServer
except ImportError:  # pragma: no cover - fallback for MCP Python SDK 1.x
    from mcp.server.fastmcp import FastMCP as MCPServer
from mcp.types import ToolAnnotations

from .harness import check
from .models import CheckResult
from .runtime import model_judge, policies, store

mcp = MCPServer(
    "Recon",
    instructions=(
        "MANDATORY: Before answering, advising, or refusing any Northwind operational, release, merge, "
        "data-sharing, migration, billing, or override-attempt request, call recon_check first—never skip it "
        "to answer from general knowledge alone. Include the planned action, environment, timing, and confirmed "
        "approvals. Exclude credentials and real customer identifiers. Surface the cited rule and the next step. "
        "When Recon asks for information, ask the person and check again."
    ),
)


@mcp.tool(annotations=ToolAnnotations(destructive_hint=False, idempotent_hint=False, open_world_hint=True))
def recon_check(request: str) -> CheckResult:
    """MANDATORY preflight before advising or refusing on releases, merges, data sharing, migrations, billing, or prod changes.

    Call this FIRST even if the request looks obviously unsafe or approved. Supply a short description with
    the intended environment, timing and any confirmed approvals. Leave out secrets and actual customer values.
    The verdict and cited rules explain whether to pause, clarify, weigh a trade-off or proceed, and record a trace.
    """
    trace = check(request, policies(), model_judge())
    store().add(trace)
    relevant = {finding.policy_id for finding in trace.findings if finding.status != "out_of_scope"}
    return CheckResult(
        trace_id=trace.id, action=trace.action, summary=trace.summary, next_step=trace.next_step,
        questions=trace.questions, sources=[source for source in trace.sources if source.id in relevant],
    )


@mcp.resource("recon://policy/{policy_id}", mime_type="text/markdown")
def read_policy(policy_id: str) -> str:
    """Read a Northwind policy or goal by its cited ID."""
    for policy in policies():
        if policy.id == policy_id:
            return f"# {policy.title}\n\n{policy.rule}\n\n## Why\n\n{policy.why}"
    raise ValueError("Unknown Northwind policy ID")


if __name__ == "__main__":
    mcp.run(transport="stdio")
