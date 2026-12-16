---
name: intl-matter
description: Use to open, continue, record, or close a local matter file through bcc_matter_store. Do NOT use for legal analysis, research, or any network operation.
---

# Matter management (local only)

Operate the matter file through the native `bcc_matter_store` tool only. It reads and writes `<BCC_MATTER_DIR>/<matter-id>.matter.json` and never makes network calls.

- `open <matter-id>` starts a matter; `record` merges new intake parties into the saved lists (deduplicated case-insensitively, which runs the deterministic conflict check) and appends research log entries, drafts, decisions, or supervision entries; `continue`/`read` returns the matter; `close` archives it (status `closed`, file kept). Corrections or deletions of saved names are manual edits to the matter file; afterwards, run `record` with an empty intake entry (`{}`) to re-run the conflict check and refresh the saved result — reads do not recompute it. Edit one matter per session: concurrent saves to the same matter file are last-writer-wins.
- Real party names live only in the matter file. The `MatterIntake` contract carries anonymised placeholders; never copy real names into contracts, research queries, or any other tool.
- `confirmed_conflict` blocks live retrieval (`bcc_research_query`) and delivery; `potential_conflict` requires responsible-attorney sign-off before delivery.
