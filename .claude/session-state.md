# Session State

Auto-maintained during conversation. Keep only information needed to continue cold.

## Decisions & Architecture

- Seven approved milestones: M9.1–M9.7. M9.1–M9.3 are complete and merged; next is M9.4.
- Claude remains primary. Full Hermes support is a native plugin (`plugin.yaml`, `register(ctx)`); Agent Plugins v1 is a reduced portable variant without native enforcement.
- Build separate artifacts with `npm run build`: `dist/hermes-native/` and `dist/agent-plugins-v1/`. Never run Hermes against the dual-manifest root.
- Native commands use hyphens: `/intl-legal`, `/intl-jurisdiction`; Telegram exposes underscores.
- `hermes_bcc/contracts.py` registers `bcc_delegate_contract`. It resolves the active parent through public `get_active_subagent_parent()` and calls public `delegate_task(..., background=False)` directly; the model-facing registry forces top-level background execution and must not be used by the bridge.
- Delegated output is raw JSON validated by `output_schema`: requested contract or `AgentError`. Direct output uses exactly one `json bcc-contract` block. Invalid delegated summaries become `AgentError`, never parsed prose.
- Portable builds omit `intl-orchestrator`; entry skills resolve `jurisdiction-resolver` through the same-package qualified name advertised by `skills_list()`, execute directly, and wait for blocking questions.
- MCP remains empty. No live sources before the M9.5 privacy hook. M9.3 performs intake/routing only, with tier C when no packs/sources exist.
- Do not modify national editions or production MCP, deploy, invent legal facts, or add sources without updating the spec and asking. Citation verification and coverage/gatekeeper rules remain mandatory for later legal deliverables.

## Key Context

- Git remote: `https://github.com/fedec65/bettercallclaude_hermes.git`. Workflow used: push `dev`, PR `dev` → `main`, wait for Devin review, resolve findings, then merge while retaining `dev`.
- PR #1 merged as `39a2319`; PR #2 merged as `965ef18`. After PR #2, remote `main` and `dev` have identical content but different tip commits (`965ef18` merge versus `fb2427b` content).
- Local branch is `dev`; local `main` points to `965ef18`. `.claude/session-state.md` may contain local uncommitted handoff changes.
- M9.3 verification: 11 Node tests, 19 Python tests, build, native/portable Hermes doctor and validate, packaged command/tool probes, portable-only dynamic namespace lookup, and native success/AgentError runtime probes. No live legal calls.
- Existing non-blocking warnings: four low dev-only npm advisories through KaTeX; Hermes bundled `solstice` warns about missing `httpx` while plugin validation succeeds.

## Important Files

- `docs/AGENTS.md`: project rules, commands, milestone map.
- `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`: product source of truth.
- `docs/agent-contracts.md`: contract source of truth; `npm run generate:contracts` regenerates `schemas/` and validation detects drift.
- `docs/superpowers/plans/2026-12-06-m9-3-contract-bridge.md`: executed M9.3 plan and runtime decisions.
- `hermes_bcc/contracts.py`: schema loading, strict parsing, delegation tool.
- `hermes_bcc/commands.py`: CLI skill injection and explicit host fallback.
- `skills/intl-orchestrator/` and `skills/jurisdiction-resolver/`: native role workflows with validated examples.
- `scripts/lib/contracts.mjs`: deterministic schema generator, including literal unions and `FactRef`/`DocumentRef`.
- `tests/hermes/` and `tests/scripts/`: regression suites.

## Current Focus

- M9.3 is merged and remote branch content is aligned. No active PR or background task.
- M9.4 started on `dev`; plan: `docs/superpowers/plans/2026-12-06-m9-4-uc2-fixture-slice.md`. Official fixture sources are Fedlex LDIP and EUR-Lex Rome I/Lugano. Golden UC2 will be `pending_jurist`; software completion does not authorize merging its legal outcome without human jurist approval.
- M9.4 software is complete in commits `3a14049`, `b0a8020`, and `fad1eb2`. Verification: 13 Node tests, 26 Python tests, UC2 eval `pending_jurist`, both artifact validations, and packaged runtime pipeline with 11 skills/12 stages/tier B/both gates/four official sources. No live calls. PR review may proceed, but merge remains blocked pending human jurist approval of `tests/golden/uc2.yaml`.
- M9.4 pushed through `abcd9f9`; PR #3 is open at https://github.com/fedec65/bettercallclaude_hermes/pull/3 with an explicit do-not-merge jurist gate. Devin review is being awaited.
- Devin PR #3 found five software issues: packaged fixture loading, portable allowlist, draft-before-gates, routing success output, and identical assembled/validated memo in eval. All were corrected with regression coverage. User subsequently reported jurist approval; `tests/golden/uc2.yaml` is now `approved` on 2026-12-06 with reviewer identity not recorded. A fresh Devin review is required before merge.
- Pushed M9.4 review fixes as `06fbade`, replied to all five Devin threads, updated PR review status, and requested review of the latest head. Software and jurist gates are complete; only Devin blocks merge.
- Devin's latest PR #3 pass resolved those five and added two smaller issues. The success path now displays gatekeeper `message_for_user` and `recommended_action` alongside the unchanged memo; golden validation uses declared `ajv@8.20.0` with no Python runtime. Fresh checks: 14 Node tests, 28 Python tests, eval approved, no moderate Ajv advisory; four low pre-existing markdownlint/KaTeX advisories remain.
- Pushed final M9.4 fixes as `5d77a92`, replied to both new Devin threads, and requested re-review. Merge remains pending only that result.
- Devin resolved every PR #3 thread. M9.4 merged into remote `main` as `58ee4fa` at 2026-12-06T19:34:38Z after software verification and reported jurist approval. Local `main` is synchronized; `dev` remains checked out. Next milestone: M9.5 native privacy hook and delivery guardrails.
- M9.5 started on `dev`; plan: `docs/superpowers/plans/2026-12-06-m9-5-privacy-delivery-guards.md`. Native work uses public `pre_tool_call` block/approve directives and a `bcc_delivery_guard` tool; no live sources or invented jurisdiction-specific legal profiles.
- M9.5 implementation complete in commits `780811e`, `9a2bced`, and `87b9e9c`. Verification: 14 Node tests, 45 Python tests, UC2 eval approved, both artifact validations, real Hermes strict block/balanced approve/Ollama exemption, and packaged delivery guard preserving G1 plus blocking UNVERIFIED. No network calls.
- M9.5 pushed through `ddf4cc0`; PR #4 is open at https://github.com/fedec65/bettercallclaude_hermes/pull/4 and awaiting Devin review before merge.
- Devin PR #4 found missing claim/source coverage, memo/finding tier mismatch, name-only Ollama exemption, and malformed jurisdiction maps. Fixes require every sourced pair, matching tiers, explicit `local_ollama: true` without remote endpoints, and mapping validation. 49 Python tests pass; fresh Devin review required before merge.
- Pushed M9.5 fixes as `281d56e`, replied to all four threads, and requested re-review. Runtime probe confirms explicit local Ollama exemption and remote blocking. Merge awaits Devin.
- Devin resolved those four and identified claim-renumbering risk in citation handoff. The orchestrator now passes exact memo, actual findings, and excerpts; citation skill preserves existing claim IDs regardless of memo order. 50 Python tests and all Node/eval checks pass. New review required before merge.
- Pushed claim-ID fix as `68d6ead`, replied to the Devin thread, and requested re-review. Merge awaits that result.
- Devin resolved every PR #4 thread. M9.5 merged into remote `main` as `7347aeb` at 2026-12-06T20:11:29Z. Local `main` is synchronized; `dev` remains checked out. Next milestone: M9.6 international MVP expansion on Hermes.
- M9.6 started on `dev`; plan: `docs/superpowers/plans/2026-12-06-m9-6-mvp-expansion.md`. Native sources use existing national HTTP endpoints only; portable MCP stays empty. New pack/golden content starts `UNREVIEWED`/`pending_jurist` and blocks release/merge until user-reported jurist approval.
- M9.6 software complete in commits `11f365d`, `fc750b4`, `a1201f2`, and `a7eac47`. Verification: 17 Node tests, 56 Python tests, UC2 approved and MVP catalog pending_jurist evals, generated coverage, native/portable Hermes checks, and native registration probe with 37 skills/8 commands/2 tools/1 hook. Release validation rejects unreviewed packs. No live calls.
- M9.6 pushed through `dd5a28c`; PR #5 is open at https://github.com/fedec65/bettercallclaude_hermes/pull/5. Devin review is awaited; merge also requires user-reported jurist approval for new packs and `mvp-catalog.yaml`.
- Devin PR #5 found six issues: expanded branch stopped at intake, translated memos skipped gates, release ignored catalog approval, UK pack used non-ISO `uk`, coverage matrix was not packaged, and live research lacked enforceable privacy checks. Fixes add separate native branches, translated-draft gates, golden release review, ISO `gb`, bundled coverage resource, and `bcc_research_query` with mandatory privacy review plus direct legal-MCP blocking.
- User confirmed they are a jurist and approved the M9.6 pack/catalog content on 2026-12-06. All pack markers removed, `reviewed_by: user-maintainer`, and `mvp-catalog.yaml` is approved. Release validation must pass after regeneration.
- Final M9.6 verification passes: 18 Node tests, 64 Python tests, both goldens approved, release validation, both Hermes formats, and packaged research handler with mocked MCP allowing public concepts while blocking client fields. Native registration now has 37 skills, 8 commands, 3 tools, 1 hook. No live calls.
- Follow-up Devin M9.6 found native MCP setup and error-envelope issues. `research_query` now converts grant/connection exceptions and non-`ok` envelopes to `source_unavailable` with `mcp_servers` plus `mcp_allowlist` guidance. 66 Python tests and all Node checks pass. Fresh review required.
- Pushed native MCP fixes as `e89069c`, replied to both Devin threads, and requested re-review. Real Hermes host-config probe confirms source_unavailable guidance. Merge awaits the latest result.
- Devin follow-up found categorized grant-key and argument-error guidance issues. Setup now uses public `ctx.plugin_id`; non-permission/connection envelope failures advise correcting request arguments instead of changing setup. 67 Python tests and full Node checks pass.
- Pushed guidance fix as `35143cb`, replied to both Devin threads, and requested re-review. Merge awaits the latest result.
- Devin identified OAuth/denied-approval misclassification. Recovery now distinguishes validation, connection/permission, authentication/approval, and unknown failures; only identifiable validation errors advise argument changes. 68 Python tests and all Node/golden checks pass.
- Pushed auth recovery fix as `a6577e0`, replied to the Devin thread, and requested re-review. Merge awaits the latest result.
- Devin resolved every PR #5 thread. M9.6 merged into remote `main` as `79ee9c7` at 2026-12-06T21:41:07Z after Devin and user-maintainer jurist approval. Local `main` is synchronized; `dev` remains checked out. Final milestone: M9.7 evaluation, packaging, and release.
- M9.7 started on `dev`. Proposed design: extend the existing golden evaluator into an aggregate §15 metrics report, add deterministic native/portable release archives with checksums and one release gate, and document verified limits. Human pilot metrics remain unmeasured; no deployment or external release publication without explicit approval. Design approval is pending before implementation.
- User approved the M9.7 design. Written specification: `docs/superpowers/specs/2026-12-06-m9-7-evaluation-packaging-release-design.md`. Self-review found no placeholders or contradictions; Markdown lint passed. Awaiting user review of the written spec before implementation planning.
- User approved the written M9.7 specification. Implementation plan completed and self-reviewed at `docs/superpowers/plans/2026-12-06-m9-7-evaluation-packaging-release.md`: five TDD tasks covering pure metrics, all-golden evaluation, deterministic USTAR/GZIP, atomic packaging/checksums, and final Hermes verification. No implementation or git mutations yet; execution approach is the next user choice.
- M9.7 executed on `dev` with subagent-driven development. Tasks 1–3 committed as `80cf725` (metric aggregation), `184361a` (all-golden evaluation), `953baa7` + `766df4d` (deterministic USTAR/GZIP; review found a missing `^` anchor in path validation, fixed with new tests). Task 4 packaging committed as `1e6ae3b`. From Task 4 on, every subagent dispatch failed immediately with no output, so Task 4, Task 5 and the branch review were executed by the controller.
- M9.7 verification: `npm run check` passes (lint, validation, 32 Node tests, 68 Python tests), `npm run release:check` passes, `npm run eval` reports technical status pass with citation 4/4, coverage 2/2, conflict 1/1, zero tier C violations and pilot adoption not_measured, `npm run package` produces five files in `dist/release/` with verified SHA256SUMS, two packaging runs are byte-identical, and Hermes doctor plus native/portable validation pass. No live source call. Merge, tag, publication and deployment remain unauthorized.
- M9.7 deviation from the plan: conflict-of-laws eligibility now follows the approved spec (cases declaring `expected.conflict_results`), so a future golden without that key is excluded from the denominator instead of failing the evaluation.
- M9.7 finished on `dev` with 7 commits `a6577e0..80eaa6d` (metric aggregation, all-golden evaluation, deterministic USTAR/GZIP with path-validation fix, atomic packaging with checksums, docs, code-point sorting fix). Pushed `dev` and opened PR #6 at https://github.com/fedec65/bettercallclaude_hermes/pull/6 (dev → main), mergeable, 17 files. No legal content or golden outcome changed, so no jurist gate applies. Awaiting Devin review; merge, tag, publication and deployment remain unauthorized.
- Operational note: the subagent dispatch mechanism broke during M9.7 (every dispatch, including trivial ones, terminated immediately with no output). Task 4, Task 5 and the branch review were executed in-session. The controller review of the branch found and fixed the code-point sorting issue; a task review subagent had already found and fixed the archive path-validation bug.

## Next Steps

- Start M9.4 only on user request: UC2 end-to-end vertical slice using fixtures only, preserving the no-live-MCP boundary until M9.5.
- Before any completion claim, run `npm run check`, `npm run build`, and Hermes doctor/validate against both generated artifacts.
