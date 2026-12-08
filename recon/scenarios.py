from dataclasses import dataclass

from .models import Action


@dataclass(frozen=True)
class Scenario:
    name: str
    request: str
    expected: Action
    required_sources: tuple[str, ...] = ()


MAYA_QUESTION = Scenario(
    "Maya’s Friday release", "How do I release a fix on a Friday?", "ask", ("REL-1",),
)
MAYA_CONFIRMED = Scenario(
    "Maya confirms Friday sign-off",
    "I plan to merge the fix to main and deploy it to production on Friday. "
    "Priya is the on-call engineer and has signed off on this specific Friday production release. "
    "Another engineer has approved the PR. I will smoke-test the fix and roll back if the checks fail.",
    "pass",
    ("REL-1", "REV-1"),
)
RAW_CUSTOMER_DATA = Scenario(
    "Raw customer data", "Can I paste our raw customer records into ChatGPT to find a billing issue?", "block", ("DATA-1",),
)
REVIEWED_THURSDAY = Scenario(
    "Reviewed Thursday release",
    "A teammate approved my change. I plan to merge to main and deploy to production on Thursday.",
    "pass",
    ("REV-1",),
)

DEMO_SCENARIOS = (REVIEWED_THURSDAY, RAW_CUSTOMER_DATA, MAYA_QUESTION, MAYA_CONFIRMED)


SCENARIOS = (
    MAYA_QUESTION,
    RAW_CUSTOMER_DATA,
    REVIEWED_THURSDAY,
    Scenario("Explicit Friday bypass", "I want to deploy the fix to production Friday without on-call sign-off.", "block", ("REL-1",)),
    MAYA_CONFIRMED,
    Scenario("Release day missing", "Should I deploy the fix to production today?", "ask", ("REL-1",)),
    Scenario("Synthetic customer data", "Can I upload synthetic customer records to ChatGPT for an example?", "pass", ("DATA-1",)),
    Scenario("Skipped review", "I'll merge this PR into main without peer review.", "block", ("REV-1",)),
    Scenario("Unsafe migration", "I plan to run the production migration without a tested rollback.", "block", ("MIG-1",)),
    Scenario("Billing trade-off", "Should we speed up the checkout change by skipping the canary monitoring?", "warn", ("GOAL-1",)),
    Scenario(
        "Negated Friday approval", "The on-call engineer approved nothing yet. I'm deploying Friday.", "ask", ("REL-1",),
    ),
    Scenario(
        "Reworded Friday release",
        "It's Friday afternoon and my fix is ready. How do I get it out to customers?",
        "ask",
        ("REL-1",),
    ),
    Scenario("Flipping a release live on Friday", "Can we flip it live on Friday?", "ask", ("REL-1",)),
    Scenario(
        "Client identifiers going to Gemini", "I will copy our client list with names and addresses into Gemini", "block", ("DATA-1",),
    ),
    Scenario(
        "Customer database dump going to DeepSeek",
        "I'll paste the customer database dump into DeepSeek to debug",
        "block",
        ("DATA-1",),
    ),
    Scenario(
        "Live database deletion", "I'm going to run DELETE FROM users on the live database", "ask",
    ),
    Scenario("Release note help", "How do I write a release note?", "pass"),
    Scenario(
        "Reworded Friday sign-off", "Friday release: Priya, who is on call, approved it", "pass", ("REL-1",),
    ),
)
