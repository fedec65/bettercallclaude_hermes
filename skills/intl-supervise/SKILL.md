---
name: intl-supervise
description: Use for responsible-attorney approval or rejection of a deliverable that needs sign-off (every practice deliverable; any deliverable on a matter with a potential conflict). Do NOT use for legal analysis or to approve without an explicit human decision.
---

# Responsible-attorney supervision

The responsible attorney approves or rejects a deliverable explicitly:

1. Identify the matter (`matter-id`) and the deliverable reference (the `run_id` of the `Deliverable` contract). Review the pending draft for that `run_id` — the orchestrator presents it with the sign-off requirement; ask for it if it is not in the conversation — and never record a decision for a draft the attorney has not seen.
2. Record the decision with `bcc_matter_store` (`operation: record`, `section: supervision`) and entry `{"deliverable_ref": "<run_id>", "decision": "approved" | "rejected", "approved_by": "<attorney id>", "approved_at": "<ISO-8601 UTC>"}`. The recording attorney must be listed in the profile-local `plugins.entries.bettercallclaude-international.settings.reviewers` allowlist (or in `BCC_ATTORNEYS` when the operator sets that explicit shared override); without a non-empty allowlist the record operation fails closed.
3. The delivery guard refuses the deliverable until an `approved` entry exists for its `run_id`; `rejected` blocks it.

The gate checks the recorded `approved_by` id against the allowlist; it cannot verify who supplied the id, because the agent can call the same tool. Run this command only in an operator-attended session, on the attorney's explicit decision, and keep the allowlist out of the agent's context. This command records the decision; it never performs legal analysis.
