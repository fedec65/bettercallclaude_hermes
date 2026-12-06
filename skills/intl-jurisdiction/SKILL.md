---
name: intl-jurisdiction
description: Use for matter-to-jurisdiction routing, connecting factors, and expected coverage tiers. Do NOT use for legal conclusions, live source retrieval, or final verified coverage ratings.
---

# Jurisdiction routing

## Native Hermes package

Load `skill_view("bettercallclaude-international:intl-orchestrator")` and follow only its intake and jurisdiction-routing steps. Use `bcc_delegate_contract` with `contract: JurisdictionResolution`. Preserve any returned `AgentError`. Do not switch paths when the native bridge fails.

## Agent Plugins v1 reduced package

The native orchestrator and delegation bridge are intentionally absent. Replace identifiers with placeholders, create a minimal `MatterIntake`, then load `skill_view("bettercallclaude-international:jurisdiction-resolver")` and apply it directly in the current session. Ask blocking clarifications before resolving. Return a short summary followed by exactly one `json bcc-contract` block containing `JurisdictionResolution`.

This direct path has no native schema enforcement or privacy hook. Use the empty M9.3 pack/source inventory and forecast tier C. Do not switch paths after an error; report the limitation instead.
