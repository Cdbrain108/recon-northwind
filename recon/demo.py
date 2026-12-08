import sys

from .models import CheckResult
from .runtime import ROOT
from .scenarios import DEMO_SCENARIOS
from .stdio import StdioProbe, local_demo_environment


def main() -> None:
    with StdioProbe([sys.executable, "-m", "recon.mcp_server"], ROOT, local_demo_environment()) as client:
        server = client.initialize()
        names = [tool["name"] for tool in client.send("tools/list")["tools"]]
        if "recon_check" not in names:
            raise RuntimeError("Server did not advertise recon_check")
        print(f"MCP protocol {server['protocolVersion']} | tools: {', '.join(names)}")
        for scenario in DEMO_SCENARIOS:
            response = client.send("tools/call", {"name": "recon_check", "arguments": {"request": scenario.request}})
            if response.get("isError"):
                raise RuntimeError(f"MCP tool failed during {scenario.name}")
            result = CheckResult.model_validate(response["structuredContent"])
            sources = {source.id for source in result.sources}
            if result.action != scenario.expected or not sources.issuperset(scenario.required_sources):
                raise RuntimeError(f"Unexpected decision or source for {scenario.name}: {result.summary}")
            print(f"\n{scenario.name} [{result.action.upper()}]\n  {scenario.request}\n  {result.next_step}")
            for source in result.sources:
                print(f"  {source.id} · {source.rule}\n    Why it matters: {source.why}")
            for question in result.questions:
                print(f"  - {question}")
            print(f"  Trace {result.trace_id}")
        policy = client.send("resources/read", {"uri": "recon://policy/REL-1"})
        if "sign-off" not in policy["contents"][0]["text"]:
            raise RuntimeError("Friday release policy resource was not readable")


if __name__ == "__main__":
    main()
