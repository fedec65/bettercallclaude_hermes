---
name: intl-legal
description: Use for international legal-request intake and jurisdiction routing. Do NOT use for legal research, legal conclusions, or final deliverables before M9.4–M9.6.
---

# International legal intake

## Native Hermes package

Load `skill_view("bettercallclaude-international:intl-orchestrator")` and follow that skill with the user's request. Use `bcc_delegate_contract` for the resolver step. If the bridge returns `AgentError`, preserve its recovery guidance. Do not switch paths when the native bridge fails.

## Agent Plugins v1 reduced package

The native orchestrator and delegation bridge are intentionally absent. Replace identifiers with placeholders, create a minimal `MatterIntake` using the required contract fields, then load `skill_view("bettercallclaude-international:jurisdiction-resolver")` and apply it directly in the current session. Return a short summary followed by exactly one `json bcc-contract` block containing `JurisdictionResolution`.

This direct path has no native schema enforcement or privacy hook. Use the empty M9.3 pack/source inventory, forecast tier C, and do not retrieve sources or state law. Do not switch paths after an error; report the limitation instead.

In both packages, legal research and the final deliverable remain outside M9.3.
