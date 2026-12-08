from .harness import check
from .runtime import policies
from .scenarios import SCENARIOS


def main() -> int:
    failed = 0
    for scenario in SCENARIOS:
        trace = check(scenario.request, policies())
        relevant = {finding.policy_id for finding in trace.findings if finding.status != "out_of_scope"}
        supported = relevant.issuperset(scenario.required_sources)
        passed = supported and trace.action == scenario.expected
        failed += not passed
        print(f"{'PASS' if passed else 'FAIL'} | {scenario.name} | expected={scenario.expected} actual={trace.action}")
    print(f"{len(SCENARIOS) - failed}/{len(SCENARIOS)} correct")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
