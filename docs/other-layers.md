# Safety and Behaviour beyond this pilot

## Safety

The pilot checks input size and common sensitive patterns, suppresses hosted judging when it detects customer-data context, and stores redacted request previews. It withholds the original text for sensitive-input blocks and requests requiring customer-data review. Model findings in traces use fixed explanations. A production harness should classify data before it crosses into any provider or storage, use organization-managed secret detection and redaction, and keep source access scoped by employee and repository. Add a defined retention policy, access-controlled trace storage, and tests for malformed, sensitive and adversarial inputs.

Keep real safety checks in the integration that can act. For example, an upload boundary can require an approved destination and verified classification, while a deployment boundary can require signed, time-scoped approval tied to the commit. The MCP host's generation can still happen outside this harness.

## Behaviour

The pilot composes short templates from the final action, official rationale and policy-authored questions. A full version should tailor the questions to relevant missing facts and what the person already knows. It should accept corrections and rerun the check when the person confirms a fact. Start with explicit defaults for when to intervene and test whether employees can explain the rule and propose a better next step later.

If a model rewrites the wording, preserve the deterministic action and canonical citations and provide a local template when generation or validation fails. Measure interruptions, trust calibration, and whether the user can make the next decision independently.
