---
name: intl-legal
description: Use for international legal-request intake and jurisdiction routing. Do NOT use for legal research, legal conclusions, or final deliverables before M9.4–M9.6.
---

# International legal intake

## Native Hermes package

Load `skill_view("bettercallclaude-international:intl-orchestrator")` and follow that skill with the user's request. Use `bcc_delegate_contract` for every delegated stage. For the explicitly supplied UC2 fixture, follow the complete gated M9.4 sequence through the fixture-based Deliverable. **Expanded native branch**: All other `/intl-legal` matters continue to configured native retrieval, on-demand packs, expert delegation, and the existing delivery gates. Use `bcc_research_query` for source calls. If the bridge returns `AgentError`, preserve its recovery guidance. Do not switch paths when the native bridge fails. If you emit an `AgentError` yourself, use one of these codes: `missing_input`, `source_unavailable`, `out_of_scope`, `privacy_blocked`, `conflict_blocked`, `matter_unavailable`, `contract_unfulfillable`.

## Agent Plugins v1 reduced package

The native orchestrator and delegation bridge are intentionally absent. Replace identifiers with placeholders and create a minimal `MatterIntake` using the required contract fields.

Call `skills_list()` and select the resolver by the qualified name advertised for the same package as this entry skill: its name ends in `:jurisdiction-resolver`. If the current entry's `skill_view` response is available, use the namespace before `:` in its `name` field. If no same-package resolver exists or more than one candidate is ambiguous, stop with a capability error. Load the selected name with `skill_view()` and apply it directly in the current session.

If any `missing_information` item has `blocking: true`, ask that question in the user's language and wait. Emit the routing summary and exactly one `json bcc-contract` block containing `JurisdictionResolution` only when no blocking questions remain.

This direct path has no native schema enforcement or privacy hook. Use the empty M9.3 pack/source inventory, forecast tier C, and do not retrieve sources or state law. Do not switch paths after an error; report the limitation instead.

This portable path is routing-only and does not include the native UC2 deliverable. Only the native `/intl-legal` path may produce that fixture-based Deliverable after both gates pass; live legal research remains disabled.
