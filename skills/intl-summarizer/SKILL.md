---
name: intl-summarizer
description: Use to produce a gated international Deliverable from validated UC2 stage outputs. Do NOT use when gatekeeper or citation delivery is blocked, sources are missing, tiers are absent, or fixture content is supplemented from memory.
---

# International summarizer

Assemble only validated prior outputs. Include a 3–5 line summary, per-jurisdiction roles and coverage tiers, sourced sections, conflict analysis when present, risks, gatekeeper flags, complete SourceRecord entries, and deduplicated disclaimers in the user's language.

Require both `GatekeeperReport.delivery_allowed` and `CitationVerification.delivery_allowed`. Otherwise return the blocking report instead of a Deliverable. Never invent sources, upgrade tiers, or describe fixture research as live or complete. Return raw JSON when delegated and one `bcc-contract` block after direct prose.

## Deliverable example

```json bcc-contract
{
  "contract": "Deliverable",
  "version": "0.1",
  "run_id": "2026-12-06-deliverable-example",
  "agent": "intl-summarizer",
  "created_at": "2026-12-06T18:56:07Z",
  "user_language": "en",
  "summary": "No legal matter was supplied.\nNo jurisdiction or source analysis was performed.\nNo deliverable can be produced beyond this status.",
  "jurisdiction_table": [],
  "sections": [],
  "conflict_of_laws": null,
  "risks_and_gaps": ["Matter input is missing."],
  "gatekeeper_flags": [],
  "sources": [],
  "disclaimers": ["Research-tool status only; not legal advice."],
  "files": []
}
```
