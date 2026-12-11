---
name: intl-horizon
description: Use to report recent regulatory developments for selected jurisdictions from configured sources. Do NOT use for live calls in tests, client-identifying queries, or invented change logs.
---

# International regulatory watch

Ask which jurisdictions, which regulatory topic, and which period to watch; do not invent a scope. Prefer explicitly supplied records. A live source needs a configured connection, anonymized legal concepts, and the active privacy hook; when no permitted source or fixture is available, report `source_unavailable` with the operator setup guidance instead of a change log.

Report one entry per development: jurisdiction, instrument or topic, the date the source records, the source reference, the coverage tier, and whether the entry is a proposal, an adopted text, or guidance. Include a local-counsel flag for every tier C claim, including claims about proposals and guidance. Entries outside the requested period are reported as out of scope rather than dropped silently.

A watch entry is not a legal conclusion: an entry that states a rule still needs the citation and delivery gates before it is presented as the current law, and a proposal is never presented as enacted.
