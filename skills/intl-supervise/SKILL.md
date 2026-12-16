---
name: intl-supervise
description: Use for responsible-attorney approval or rejection of a practice deliverable on a matter. Do NOT use for legal analysis or to approve without an explicit human decision.
---

# Responsible-attorney supervision

The responsible attorney approves or rejects a practice deliverable explicitly:

1. Identify the matter (`matter-id`) and the deliverable reference (the `run_id` of the `Deliverable` contract).
2. Record the decision with `bcc_matter_store` (`operation: record`, `section: supervision`) and entry `{"deliverable_ref": "<run_id>", "decision": "approved" | "rejected", "approved_by": "<attorney id>", "approved_at": "<ISO-8601 UTC>"}`. The recording attorney must be listed in the operator-configured `BCC_ATTORNEYS` allowlist; without a configured allowlist the record operation fails closed, so a headless or unattended session cannot self-approve by inventing an identity.
3. The delivery guard refuses the deliverable until an `approved` entry exists for its `run_id`; `rejected` blocks it.

Only an interactive session can run this command; combined with the `BCC_ATTORNEYS` allowlist gate above, headless sessions cannot self-approve. This command records the decision; it never performs legal analysis.
