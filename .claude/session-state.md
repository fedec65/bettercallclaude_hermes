# Session State

Auto-maintained during conversation. Keep only information needed to continue cold.

## Decisions & Architecture

- Milestones M9.1–M9.7 are all implemented; M9.1–M9.6 are merged into remote `main`. M9.7 (evaluation, packaging, release) is in review as PR #6.
- Claude remains primary. Full Hermes support is a native plugin (`plugin.yaml`, `register(ctx)`); Agent Plugins v1 is a reduced portable variant without native enforcement.
- Separate artifacts via `npm run build`: `dist/hermes-native/` and `dist/agent-plugins-v1/`. Never run Hermes against the dual-manifest root.
- Native commands use hyphens (`/intl-legal`); Telegram exposes underscores.
- `hermes_bcc/contracts.py` registers `bcc_delegate_contract`: resolves the active parent via public `get_active_subagent_parent()` and calls public `delegate_task(..., background=False)`; the model-facing registry must not be used by the bridge.
- Delegated output is raw JSON validated by `output_schema` (requested contract or `AgentError`); direct output uses exactly one `json bcc-contract` block. Invalid delegated summaries become `AgentError`, never parsed prose.
- Portable builds omit `intl-orchestrator` and resolve `jurisdiction-resolver` through the package namespace advertised by `skills_list()`.
- Portable MCP is always empty. Native live retrieval uses only `bcc_research_query` with explicit privacy review; direct legal MCP calls are blocked by the hook.
- Do not modify national editions or production MCP, deploy, invent legal facts, or add sources without updating the spec and asking.
- M9.7 separates `technical_status` (measurable §15 technical metrics) from `mvp_success_status` (always `not_established`: pilot adoption has no repository data source).

## Key Context

- Remote: `https://github.com/fedec65/bettercallclaude_hermes.git`. Workflow: push `dev`, PR `dev` → `main, wait for Devin review, resolve findings, then merge while retaining `dev`. Merge, tag, publication and deployment need explicit user approval.
- M9.4 merged as `58ee4fa`, M9.5 as `7347aeb`, M9.6 as `79ee9c7`. Local `main` is synchronized; `dev` remains checked out.
- Legal content gates: `tests/golden/uc2.yaml` and `tests/golden/mvp-catalog.yaml` are `approved`; packs are reviewed by `user-maintainer`. `BCC_RELEASE=1 npm run validate` rejects unreviewed content.
- Non-blocking warnings: four low dev-only npm advisories through KaTeX; Hermes bundled `solstice` may warn about missing `httpx`.
- Operational note: the subagent dispatch mechanism broke during M9.7 (every dispatch, even trivial ones, terminated immediately with no output). Task 4, Task 5 and the branch review were executed in-session.

## Important Files

- `docs/AGENTS.md`: project rules, commands, milestone map.
- `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`: product source of truth.
- `docs/agent-contracts.md`: contract source of truth; `npm run generate:contracts` regenerates `schemas/`, validation detects drift.
- `docs/superpowers/specs/2026-12-06-m9-7-evaluation-packaging-release-design.md` and `docs/superpowers/plans/2026-12-06-m9-7-evaluation-packaging-release.md`: approved M9.7 design and plan.
- `scripts/evaluate.mjs` + `scripts/lib/evaluation.mjs`: golden evaluation and §15 metric aggregation.
- `scripts/package.mjs` + `scripts/lib/tar.mjs`: atomic release packaging and deterministic USTAR/GZIP writer.
- `hermes_bcc/contracts.py`, `hermes_bcc/commands.py`: native bridge and CLI skill injection.
- `tests/hermes/`, `tests/scripts/`, `tests/golden/`: regression suites and approved goldens.

## Current Focus

- PR #6 (dev → main) is open: https://github.com/fedec65/bettercallclaude_hermes/pull/6, head `09a855b`, mergeable, 17 files.
- M9.7 commits on `dev`: `80cf725` metric aggregation, `184361a` all-golden evaluation, `953baa7`+`766df4d` deterministic archives (review-fixed path validation), `1e6ae3b` atomic packaging with SHA-256, `b0307b7` docs, `80eaa6d` code-point sorting fix, `09a855b` handoff.
- M9.7 verification passed: `npm run check` (32 Node, 68 Python), `npm run release:check`, `npm run eval` (citations 4/4, coverage 2/2, conflict 1/1, tier C violations 0, pilot not_measured), `npm run package` (five files in `dist/release/`, checksums OK), two byte-identical packaging runs, Hermes doctor and native/portable validation. No live source call.
- Devin posted 5 findings on PR #6 (unreviewed pack content publishable, stale candidate after failed checks, stale passing report after failed evaluation, archive version drift vs plugin manifests, malformed conflict expectation skipped). All five fixed in `3a998e2` with dedicated regression tests, replied thread by thread, and re-review requested. Awaiting the new Devin pass before merge.
- Devin's new pass marked all five findings "Resolved"; all 5 review threads are resolved (`isResolved: true`) and no new finding was raised. Devin review for PR #6 is complete; merge into `main` still needs explicit user approval. The 9-minute Devin polling cron was deleted once the review concluded.
- M9.7 merged into remote `main` as `ae51c15` at 2026-12-06T23:17:15Z after the user authorized the merge and all Devin threads were resolved. `npm run check` re-run on the merged `main` passes. Local `main` is synchronized, `dev` is checked out with identical content, and both branches are pushed. Tagging, GitHub release publication and deployment remain unauthorized.
- Two deviations from the M9.7 plan, both spec-aligned: conflict-of-laws eligibility follows `expected.conflict_results` declaration; code-point sorting replaces `localeCompare` for byte-identical archives.

## Next Steps

- Resolve Devin's PR #6 findings, push fixes to `dev`, reply to each thread, request re-review, then merge only after Devin resolves every thread and the user approves.
- Before any completion claim run `npm run check`, `npm run build`, `npm run release:check` and Hermes doctor/validate against both generated artifacts.
