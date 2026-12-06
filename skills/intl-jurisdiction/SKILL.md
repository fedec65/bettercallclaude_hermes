---
name: intl-jurisdiction
description: Use for matter-to-jurisdiction routing, connecting factors, and expected coverage tiers. Do NOT use for legal conclusions, live source retrieval, or final verified coverage ratings.
---

# Jurisdiction routing

## Native Hermes package

Load `skill_view("bettercallclaude-international:intl-orchestrator")` and follow only its intake and jurisdiction-routing steps. Use `bcc_delegate_contract` with `contract: JurisdictionResolution`. Preserve any returned `AgentError`. Do not switch paths when the native bridge fails.

## Agent Plugins v1 reduced package

The native orchestrator and delegation bridge are intentionally absent. Replace identifiers with placeholders and create a minimal `MatterIntake`.

Call `skills_list()` and select the resolver by the qualified name advertised for the same package as this entry skill: its name ends in `:jurisdiction-resolver`. If the current entry's `skill_view` response is available, use the namespace before `:` in its `name` field. If no same-package resolver exists or more than one candidate is ambiguous, stop with a capability error. Load the selected name with `skill_view()` and apply it directly in the current session.

If any `missing_information` item has `blocking: true`, ask that question in the user's language and wait. Emit the routing summary and exactly one `json bcc-contract` block containing `JurisdictionResolution` only when no blocking questions remain.

This direct path has no native schema enforcement or privacy hook. Use the empty pack/source inventory and forecast tier C. Do not switch paths after an error; report the limitation instead. This portable path is routing-only and does not include the native UC2 deliverable.
