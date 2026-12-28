---
name: intl-matter
description: Use to open, continue, record, or close a local matter file through bcc_matter_store. Do NOT use for legal analysis, research, or any network operation.
---

# Matter management (local file)

Operate the matter file through the native `bcc_matter_store` tool only. It reads and writes `<matter-dir>/<matter-id>.matter.json` (`<matter-dir>` = the active profile's own `matters` folder inside its plugin data directory by default, or `BCC_MATTER_DIR` when the operator sets that explicit shared override) and makes no network calls. It returns only a state summary — matter id, status, conflict result (matched matter id and match kind), entry counts — never party names or entry contents; that summary is tool output and reaches the model provider like any tool result.

- `open <matter-id>` starts a matter; `record` merges new intake parties into the saved lists (deduplicated case-insensitively, which runs the deterministic conflict check) and appends research log entries, drafts, decisions, or supervision entries; `continue`/`read` returns the state summary (reads do not recompute the conflict check); `close` archives it (status `closed`, file kept). Corrections or deletions of saved names are manual edits to the matter file; afterwards, run `record` with an empty intake entry (`{}`) to re-run the conflict check and refresh the saved result. Edit one matter per session: concurrent saves to the same matter file are last-writer-wins.
- Real party names are written to the matter file through `record` on the `intake` section and are never returned by the tool. The `MatterIntake` contract carries anonymised placeholders; never copy real names into contracts, research queries, or any other tool.
- `confirmed_conflict` blocks live retrieval (`bcc_research_query`) and delivery. `potential_conflict` leaves research open, but the delivery guard blocks the deliverable until the responsible attorney records an `approved` supervision entry for its `run_id` through `/intl-supervise`.
