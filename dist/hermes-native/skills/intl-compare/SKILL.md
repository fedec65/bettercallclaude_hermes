---
name: intl-compare
description: Use to compare how selected jurisdictions treat one legal question in a per-country table. Do NOT use for client-identifying comparisons, national rules no retrieved source supports, or unverified tier A claims.
---

# International comparative analysis

Resolve the compared jurisdictions first with `skill_view("bettercallclaude-international:jurisdiction-resolver")`, then for each country load its legal-family expert (`common-law-expert`, `civil-law-expert`, `mixed-systems-expert`, `islamic-law-influenced-expert`) and the installed country pack, and read only the sources the user supplied or a configured native source returns.

If the user did not name the question to compare, ask which dimension to compare instead of inventing one.

Present one table with one row per country: jurisdiction, legal family, the rule or answer for the compared question, the source reference, the coverage tier, and the local-counsel flag.

- No row without either a retrieved source or an explicit tier C forecast.
- Tier C rows state general principles only and always carry a local-counsel flag.
- Comparative statements report what the retrieved sources say; never state a national rule that no retrieved source supports, and never compare a retrieved country against a country without sources.
- Live retrieval needs a configured source, anonymized legal concepts, and the active privacy hook; portable and test paths never retrieve.

This is an analysis, not a legal conclusion: a comparison that states a rule still needs the citation and delivery gates before it is presented as current law.
