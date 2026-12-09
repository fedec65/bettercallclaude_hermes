# Session State

Auto-maintained during conversation. Keep only information needed to continue cold.

## Decisions & Architecture

- Milestones M9.1–M9.7 are implemented and merged; v0.1.0 is published as a GitHub release. Claude remains primary; the native Hermes plugin (`plugin.yaml`, `register(ctx)`) is the full-featured artifact and Agent Plugins v1 is a reduced routing-only package.
- Separate artifacts via `npm run build`: `dist/hermes-native/` and `dist/agent-plugins-v1/`. Never point Hermes at the repository root: it carries both manifests and Hermes gives precedence to one.
- Native commands use hyphens (`/intl-legal`); Telegram exposes underscores.
- `hermes_bcc/contracts.py` registers `bcc_delegate_contract`: resolves the active parent via public `get_active_subagent_parent()` and calls public `delegate_task(..., background=False)`; the model-facing registry must not be used by the bridge. Delegated output is raw JSON validated by `output_schema` (requested contract or `AgentError`); direct output uses exactly one `json bcc-contract` block.
- Portable MCP is always empty. Native live retrieval uses only `bcc_research_query` with explicit privacy review; direct legal MCP calls are blocked by the `pre_tool_call` hook.
- M9.7 separates `technical_status` (measurable §15 technical metrics) from `mvp_success_status` (always `not_established`: pilot adoption has no repository data source).
- Do not modify national editions or production MCP, deploy, invent legal facts, or add sources without updating the spec and asking.
- E2E install path: the published native artifact installs into a real Hermes with `hermes plugins install file://<git-repo-of-release-tarball> --enable`; the repository root must never be used (dual manifest). Durable source kept at `~/.hermes/plugin-sources/bettercallclaude-international-0.1.0` (commit `effc155`).

## Key Context

- Remote: `https://github.com/fedec65/bettercallclaude_hermes.git`. Workflow: push `dev`, PR `dev` → `main`, wait for Devin, resolve findings, then merge while retaining `dev`. Merge, tag, release publication and deployment need explicit user approval.
- Merges: M9.4 `58ee4fa`, M9.5 `7347aeb`, M9.6 `79ee9c7`, M9.7 `ae51c15`, README `900a4fe`. Tag `v0.1.0` points to `900a4fe` on `main`. Release: https://github.com/fedec65/bettercallclaude_hermes/releases/tag/v0.1.0
- Legal gates: `tests/golden/uc2.yaml` and `tests/golden/mvp-catalog.yaml` are `approved`; packs reviewed by `user-maintainer`. `BCC_RELEASE=1 npm run validate` rejects unreviewed content; `npm run package` now runs the same pack/manifest gate and refuses to publish.
- Non-blocking warnings: four low dev-only npm advisories through KaTeX; Hermes bundled `solstice` may warn about missing `httpx`.
- Operational note: the subagent dispatch mechanism broke during M9.7 (every dispatch, even trivial ones, terminated immediately with no output). Task 4, Task 5 and the branch review were executed in-session.
- Hermes 0.21.6 local runtime verified: the plugin registers 8 commands, 37 skills (27 shared + 10 packs) and 3 tools (`hermes prompt-size` shows the 3 plugin tools in the toolset list; all 37 skills are in the prompt index). `hermes plugins capabilities` reports nothing because the manifest declares `provides_tools`/`provides_hooks`, not the consent block `capabilities:` — not a defect, but a misleading README instruction.
- Plugin slash commands are dispatched only by the interactive TUI (`hermes_cli/cli_tui_runtime_mixin.py:102` skips dispatch for seeded queries), so `hermes chat -q` / `-z` cannot exercise `/intl-*`; the portable `skill_view` fallback is the non-interactive path.
- The M9.7 "subagent dispatch broke" note does not reproduce on Hermes 0.21.6: a live `/intl-legal --fixture uc2` run spawned 20 real subagents through `bcc_delegate_contract`.
- Privacy hook verified live through Hermes' own `_dispatch_pre_tool_call_hooks`: direct native legal MCP calls blocked, privileged content escalates to approval and fails closed without an interactive user, neutral traffic passes.

## Important Files

- `README.md`: user-facing installation and configuration guide (English).
- `docs/AGENTS.md`: project rules, commands, milestone map.
- `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`: product source of truth.
- `docs/agent-contracts.md`: contract source of truth; `npm run generate:contracts` regenerates `schemas/`, validation detects drift.
- `docs/superpowers/specs/2026-12-06-m9-7-evaluation-packaging-release-design.md` and `docs/superpowers/plans/2026-12-06-m9-7-evaluation-packaging-release.md`: approved M9.7 design and plan.
- `scripts/evaluate.mjs` + `scripts/lib/evaluation.mjs`: golden evaluation and §15 metric aggregation.
- `scripts/package.mjs` + `scripts/lib/tar.mjs` + `scripts/invalidate-release.mjs`: atomic release packaging, deterministic USTAR/GZIP writer, candidate invalidation.
- `hermes_bcc/contracts.py`, `hermes_bcc/commands.py`, `hermes_bcc/research.py`: native bridge, CLI commands, privacy-reviewed retrieval.
- `tests/hermes/`, `tests/scripts/`, `tests/golden/`: regression suites and approved goldens.

## Current Focus

- v0.1.0 is published: tag `v0.1.0` on `main` (`900a4fe`) with the two `.tar.gz` archives, `SHA256SUMS`, `evaluation-report.json` and `release-manifest.json`; assets re-downloaded and all four checksums verified.
- `dev` is checked out and pushed (`62a620a`), `main` synchronized; working tree clean.
- M9.7 measured results: citations 4/4, coverage 2/2, conflict 1/1, zero tier C violations, pilot adoption `not_measured`. One cross-border golden only — a smoke signal, not a representative sample.
- Two deviations from the M9.7 plan, both spec-aligned: conflict-of-laws eligibility follows `expected.conflict_results` declaration; code-point sorting replaces `localeCompare` for byte-identical archives.
- Nothing is deployed: the repository release is the only published artifact.
- Real-Hermes E2E (2026-12-09): release tarball checksums verified, artifact installed and enabled in Hermes 0.21.6, `plugins doctor` passes (3 tools, 1 hook), `/intl-doctor` and `/intl-legal --fixture uc2` dispatch and inject their skill, 20 delegations ran without error. The UC2 run was cut at the citation-verification stage by a 25-minute wall-clock budget, so the live contract block and delivery-guard verdict are still unproven (covered offline by `npm run eval`).

## Next Steps

- Future work starts on request only; the M9.1–M9.7 series is closed.
- Before any completion claim run `npm run check`, `npm run build`, `npm run release:check` and Hermes doctor/validate against both generated artifacts.
- Keep this file under ~50 lines and commit it; it is overwritten by checkout if left dirty.
- README fixes pending user approval: "28 shared skills" should be 27, and `hermes plugins capabilities` should be replaced by `hermes plugins show` / `doctor` in the post-install check.
