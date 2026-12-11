---
name: intl-draft
description: Use to draft an international legal document from validated supplied content. Do NOT use for invented clauses, live retrieval, or delivery that bypasses the quality gates.
---

# International legal drafting

Ask what instrument is needed, which jurisdictions it has to work in, and for whom, then load `skill_view("bettercallclaude-international:intl-legal-drafter")` and follow that skill.

Draft only from validated inputs: supplied content, retrieved sources, and the installed country packs. Use placeholders for every party, client, and factual element, and never carry client data into a source call. Preserve the source reference and the coverage tier of every legal statement; keep tier C statements to general principles with a local-counsel flag.

The output is a draft: say so, list what is still missing, and run the gatekeeper, citation, and delivery gates before presenting any part of it as final.
