---
name: intl-draft
description: Use to draft an international legal document from validated supplied content. Do NOT use for invented clauses, live retrieval, or delivery that bypasses the quality gates.
---

# International legal drafting

Ask what instrument is needed (memo, legal opinion, NDA skeleton, or
governing-law clause), which jurisdictions it has to work in, and for whom,
then load `skill_view("bettercallclaude-international:intl-legal-drafter")`
and follow that skill with the matching template.

Draft only from validated inputs: supplied content, retrieved sources, and the installed country packs. Use placeholders for every party, client, and factual element, and never carry client data into a source call. Preserve the source reference and the coverage tier of every legal statement; keep tier C statements to general principles with a local-counsel flag.

The summary follows the requested length — `--short`, `--medium` by default, `--long` — while the rest of the memo is always complete.

Label the output as a draft and list what is still missing. Before showing any draft text or returning a `Deliverable`, run the gatekeeper, citation, and native delivery gates on the exact draft. If any gate blocks delivery or cannot run, report the reason and what would unblock it without releasing the draft.
