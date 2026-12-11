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
- Hermes 0.21.6 local runtime verified: the plugin registers 8 commands, 37 skills (27 shared + 10 packs) and 3 tools (`hermes plugins doctor` reports 3 tools + 1 hook; all 37 skills appear in the prompt index). `hermes plugins capabilities` reports nothing because the manifest declares `provides_tools`/`provides_hooks`, not the consent block `capabilities:` — not a defect, but a misleading README instruction. `hermes prompt-size` is a static estimator: it lists neither plugin tools nor plugin skills, so it is not proof of registration.
- Plugin slash commands are dispatched only by the interactive TUI (`hermes_cli/cli_tui_runtime_mixin.py:102` skips dispatch for seeded queries), so `hermes chat -q` / `-z` cannot exercise `/intl-*`; the portable `skill_view` fallback is the non-interactive path.
- The M9.7 "subagent dispatch broke" note does not reproduce on Hermes 0.21.6: a live `/intl-legal --fixture uc2` run spawned 20 real subagents through `bcc_delegate_contract`.
- Privacy hook verified live through Hermes' own `_dispatch_pre_tool_call_hooks`: direct native legal MCP calls blocked, privileged content escalates to approval and fails closed without an interactive user, neutral traffic passes.
- Portable package in Hermes: installs and enables, registers its 3 skills under a different namespace (`agent-plugin-bettercallclaude-international-<hash>:<skill>`), with 0 tools and 0 hooks. Both artifacts share the plugin name, hence the same Hermes key: installing one silently replaces the other and they cannot coexist in one profile.
- Live UC2 run on a local 30B model reached the gates: 24 subagent delegations, gatekeeper passed (`delivery_allowed: true`, 4 warnings, no blocks) and one stage correctly returned `AgentError(contract_unfulfillable)` on invalid delegated JSON (fail-closed). The final contract block was never emitted: the citation-verification stage was still running when the wall-clock budget expired.
- Delivery guard verified live with the real UC2 fixture payload (Deliverable + 2 JurisdictionFinding + GatekeeperReport + CitationVerification) dispatched through Hermes' `tools.registry`: `delivery_allowed: true`, no errors, one French local-counsel warning.
- `skill_view` fallback verified live: `skill_view("bettercallclaude-international:jurisdiction-resolver")` resolves in a real session and the agent follows the loaded skill (this is the non-interactive path the command handler suggests).
- Method note: in a bare Python process `get_plugin_manager()` does not load plugins; call `pm.discover_and_load()` before their tools appear in `tools.registry` (`hermes plugins doctor` loads them on its own).
- The documented install route was broken and is now fixed (`52533d5`): `hermes plugins adopt <dir>` on a build output fails with "manual, not self-cloned", and `hermes plugins install <git-url>` is BLOCKED by Hermes' install scan (24 findings in this repository's own design documents) unless `--force` is used. The working route, now in the README, is: artifact → `git init` + commit → `hermes plugins install "file://$PWD" --enable --yes-deps` (a git source is required; `file://` on a plain directory fails to clone). Rehearsed verbatim in an isolated `HERMES_HOME`.
- `npm run build && npm run package` reproduces the published archives byte for byte: the regenerated `SHA256SUMS` is identical to the released one (verified before the skill change of `df9f30f`; the published v0.1.0 archives still describe the older content).
- Live contract emission works: a live `/intl-legal --fixture uc2` emitted exactly one `json bcc-contract` block (an `AgentError`), but with `code: "bridge_failure"`, which the AgentError schema rejects — the allowed codes lived only in `docs/agent-contracts.md:448`, never in the skills the model follows. Fixed in `df9f30f` (skills now list the five codes and the single-block rule) with a regression test that keeps prompt and schema in sync.
- Bridge failure seen live in one-shot sessions: `contracts.py:134` raises "Expected exactly one synchronous delegation result" when Hermes returns other than one result — Hermes applies a one-shot delegation budget (`tools/delegate_tool.py:460-475`, `delegation.oneshot_max_children`) and joins parallel children in one-shot sessions (`:620-621`). Interactive sessions were unaffected (24 delegations, no error).
- Stage execution is model-dependent, not enforced by the plugin: one 55-minute run delegated 24 stages, another 100-minute run read the injected fixture and answered in prose without delegating at all. Only the output contract is enforced.
- Live cycle closed (2026-12-09, after `df9f30f`): a live `/intl-legal --fixture uc2` emitted exactly one `json bcc-contract` block carrying the full `Deliverable` (CH/FR tier B, Italian, `run_id` 2026-12-06-uc2-alfa-beta), the plugin's live validator accepted it, it matched the approved golden deliverable field for field, and `bcc_delivery_guard` on that live payload returned `delivery_allowed: true`, 0 errors, 1 French local-counsel warning. The plugin is installed in Hermes 0.21.6 from `~/.hermes/plugin-sources/bettercallclaude-international-0.1.0` (`0ff709b`, includes the skill fix).
- PR #8 (`dev` → `main`) opened 2026-12-09: skills contract alignment plus the README corrections and the verified install path. Devin raised one finding — the output rule reserved `AgentError` for every stage failure, contradicting the expanded branch where `source_unavailable` is an intermediate failure and the run degrades to tier C; fixed in `f1f90b7`, thread resolved by Devin, re-review clean (`Devin Review` check: pass, mergeable CLEAN). Merged on user approval 2026-12-11 as `d961b1f`; `main` re-checked green (`npm run check`, 69 tests), `dev` retained. Tag, release publication and deployment are still not authorized.
- The published v0.1.0 release does not contain the skill fix merged in `d961b1f`: a new release is required for the public artifact to match `main`, and that needs explicit user approval.
- v0.1.1 published 2026-12-11 on user approval: PR #9 (`dev` → `main`, merge `d897439`), tag `v0.1.1` on that commit, release https://github.com/fedec65/bettercallclaude_hermes/releases/tag/v0.1.1. Devin flagged that the README archive examples hardcoded the previous filename; fixed with a `<version>` placeholder in `ba1c88f` and re-review clean. All four published checksums verify after download, and the published native archive installs through the documented flow (`hermes plugins doctor`: 3 tools, 1 hook). `npm run release:check` is green from the merged `main`. No deployment.
- The v0.1.0 release notes still say "28 shared skills"; the published archives of v0.1.1 are correct (27 shared skills + 10 packs). The v0.1.0 notes were corrected on 2026-12-11 to "27 shared skills".
- M10 (spec §14 Fase 2) started 2026-12-11 on user instruction; plan in `docs/superpowers/plans/2026-12-11-m10-fase-2.md`. Slice A done (`75121b7`): `/intl-compare`, `/intl-horizon`, `/intl-draft` as thin native wrappers over existing role skills, no new contract, portable unchanged; 11 commands registered live in Hermes. The four Fase 2 expert roles already existed. Remaining: the light packs NL/AT/BE/SG/AE (legal content, `pending_jurist` until the user reports jurist approval) and the additional MCP sources (only with a verified real endpoint).
- The five M10 light packs live on the branch `feat/m10-fase-2` (`d9b4dd0`, pushed), not on `dev`: the catalog golden must be `pending_jurist` while the packs are unreviewed, and a pending golden blocks the packaging tests by design, so `dev` stays green with the released 0.1.1 catalog. Each pack is index-only (official source registries, all URLs answered HTTP 200 on 2026-12-11, no local legal facts) and carries `<!-- UNREVIEWED -->`.
- `dev`/`main` naming: `dev` is the working branch and the PR head, `main` carries the released state; `feat/m10-fase-2` is the milestone branch that will be merged into `dev` after jurist approval.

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
- Real-Hermes E2E (2026-12-09): release tarball checksums verified, artifact installed and enabled in Hermes 0.21.6 from `~/.hermes/plugin-sources/bettercallclaude-international-0.1.0`, `plugins doctor` passes (3 tools, 1 hook), `/intl-doctor` and `/intl-legal --fixture uc2` dispatch and inject their skill, 24 delegations ran, the gatekeeper passed and one stage failed closed with `AgentError`. The live contract block and delivery-guard verdict remain unproven: the run was cut at the citation-verification stage by a wall-clock budget (covered offline by `npm run eval`).

## Next Steps

- Future work starts on request only; the M9.1–M9.7 series is closed.
- Before any completion claim run `npm run check`, `npm run build`, `npm run release:check` and Hermes doctor/validate against both generated artifacts.
- Keep this file under ~50 lines and commit it; it is overwritten by checkout if left dirty.
- README fixes pending user approval: "28 shared skills" should be 27, `hermes plugins capabilities` should be replaced by `hermes plugins show` / `doctor` in the post-install check, and the install section should state that the native and portable artifacts share one plugin id (mutually exclusive in a Hermes profile).
- README corrections landed in `a205e98` (skill count, post-install commands, artifact id collision + portable skill namespace). No release/tag/merge was performed.
- To close the live E2E, rerun `/intl-legal --fixture uc2` with a longer wall-clock budget (the 55-minute run reached the citation stage) or with a stronger local model: the 30B model produced one non-JSON delegation.
