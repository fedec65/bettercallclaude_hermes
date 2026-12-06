---
name: intl-legal
description: Use for international legal-request intake and jurisdiction routing through the main-session orchestrator. Do NOT use for legal research, legal conclusions, or final deliverables before M9.4–M9.6.
---

# International legal intake

Load `skill_view("bettercallclaude-international:intl-orchestrator")` and follow that skill with the user's request. Use `bcc_delegate_contract` for the resolver step. Present only the intake/routing result and the explicit M9.4 research boundary; do not state law or imply that sources were retrieved.
