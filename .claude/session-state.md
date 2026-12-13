# Session State

Auto-maintained during conversation. Keep only information needed to continue cold.

## Decisions & Architecture

- M9.1–M9.7 and the M10 Fase 2 slice are merged; releases v0.1.0, v0.1.1 and v0.1.2 are published. Claude remains primary; the native Hermes plugin (`plugin.yaml`, `register(ctx)`) is the full artifact and Agent Plugins v1 is a reduced routing-only package.
- Two artifacts from `npm run build`: `dist/hermes-native/` and `dist/agent-plugins-v1/`. Never point Hermes at the repository root (dual manifest). The two artifacts share one plugin name, hence one Hermes key: a profile holds one or the other and installing one silently replaces the other.
- Native commands use hyphens (`/intl-legal`); Telegram exposes underscores. Eleven commands are registered: legal, jurisdiction, conflict, research, compare, draft, horizon, cite, coverage, doctor, privacy.
- `hermes_bcc/contracts.py` registers `bcc_delegate_contract`: it resolves the parent via public `get_active_subagent_parent()` and calls public `delegate_task(..., background=False)`; the model-facing registry must not be used by the bridge. Delegated output is raw JSON validated by `output_schema`; direct output uses exactly one `json bcc-contract` block.
- Portable MCP is always empty. Native live retrieval uses only `bcc_research_query` with explicit privacy review; direct legal MCP calls are blocked by the `pre_tool_call` hook.
- `technical_status` (measurable §15 metrics) is separate from `mvp_success_status` (always `not_established`: pilot adoption has no repository data source).
- Install route for a built artifact (the only working one): make it a git repository, then `hermes plugins install "file://$PWD" --enable --yes-deps`. `hermes plugins adopt` rejects a build output and a repository-root install is blocked by Hermes' install scan.
- New legal content starts `UNREVIEWED`/`pending_jurist` and needs the user's jurist approval reported before merge; `BCC_RELEASE=1 npm run validate` refuses unreviewed content. Merge, tag, release and deployment need explicit approval each time.
- MCP milestone design: the user rejected an NL-first rollout. All 15 country packs must enter the same registry, selection, validation and review framework at once; actual source availability and coverage tiers must remain evidence-based rather than artificially equal.

## Key Context

- Remote `https://github.com/fedec65/bettercallclaude_hermes.git`. Flow: work on `dev`, PR `dev` → `main`, wait for Devin, resolve findings, merge, keep `dev`. `main` carries the released state.
- Releases: v0.1.0 `900a4fe`, v0.1.1 `d897439`, v0.1.2 `6ab3793` (all published; every published archive verified by checksum after download and installed through the documented flow). v0.1.0 notes corrected to "27 shared skills".
- Legal gates: `tests/golden/uc2.yaml` and `tests/golden/mvp-catalog.yaml` are `approved`; the M10 packs NL/AT/BE/SG/AE were approved by the user as jurist on 2026-12-11.
- Hermes 0.21.6 local runtime verified: 11 commands, 37 skills + 10→15 packs, 3 tools, 1 hook (`hermes plugins doctor`). `hermes plugins capabilities` always prints nothing for this plugin (the manifest declares `provides_tools`/`provides_hooks`, not the consent block `capabilities:`), and `hermes prompt-size` is a static estimator that lists neither plugin tools nor plugin skills — neither is proof of registration.
- Plugin slash commands are dispatched only by the interactive TUI (`hermes_cli/cli_tui_runtime_mixin.py:102` skips dispatch for seeded queries): `hermes chat -q`/`-z` cannot exercise `/intl-*`; the `skill_view` fallback is the non-interactive path.
- Live-verified in a real Hermes: the privacy hook through `_dispatch_pre_tool_call_hooks` (legal MCP blocked, privileged content escalates and fails closed without an interactive user); `skill_view("bettercallclaude-international:jurisdiction-resolver")`; the delivery guard with the real UC2 payload (`delivery_allowed: true`); a full `Deliverable` contract emitted live and identical to the approved golden; `/intl-compare` refusing to state a national rule without a retrieved source.
- Live gaps that remain model-dependent, not plugin-enforced: the AgentError `code` must come from the five allowed values (the skills now list them, `df9f30f`); a recovered run emits its outcome, not the intermediate error (`f1f90b7`); the draft is gated before any text is shown and tier C watch entries carry a local-counsel flag (`4305707`).
- One-shot sessions cap Hermes delegations (`tools/delegate_tool.py:460-475`), which makes the bridge raise "Expected exactly one synchronous delegation result"; interactive sessions are unaffected.
- The M9.7 note "subagent dispatch broke" does not reproduce: live runs spawned 24 delegations.
- Non-blocking warnings: four low dev-only npm advisories through KaTeX; Hermes' bundled `solstice` warns about missing `httpx`.
- Method: in a bare Python process call `pm.discover_and_load()` before plugin tools appear in `tools.registry`.
- Per-model benchmark (`docs/model-benchmark.md`, PR #14): `kimi-k3:cloud` ran the delegated pipeline (18 delegations, 13 accepted, 5 refused as `contract_unfulfillable` for prose instead of raw JSON) and delivered a `Deliverable` the guard accepted; `qwen4:latest` delegated nothing — it reasoned that the fixture already contains every stage and assembled the deliverable directly, valid output but no stage validated by the bridge; `gemma4:31b` ran at ~2 tokens/s and did not finish. The models differ in process adherence, not in output validity. The plugin pins no model: children inherit the session model unless the operator sets `delegation.model` in the Hermes config.
- Operational gotcha: two concurrent Hermes sessions over the same plugin directory left the plugin tools unexposed in one of them (`Tool 'bcc_delegate_contract' does not exist`), which invalidated one benchmark run. Run the models sequentially.
- MCP discovery (2026-12-12): AIBase Law and Compliance is a directory of 113 independent servers, not one MCP endpoint. Native research accepts only packaged HTTP source names plus operator `mcp_servers` and `mcp_allowlist` grants; portable has no MCP. A curated capability registry and per-case source recommendation were discussed, not approved or implemented.
- Lawve (`https://mcp.lawve.ai/mcp`) is a separate OAuth Streamable HTTP MCP exposing searchable practitioner-authored skills/workflows through `lawvable_search_skills` and `lawvable_get_skill_manifest`. It is a candidate optional `method_library`, not primary legal authority or a verified proxy for third-party MCPs. Anonymous access returned 401; no authenticated or live tool call was made.

## Important Files

- `README.md`: user-facing guide, with the "What's new" section per release.
- `docs/AGENTS.md`: project rules, commands, milestone map. `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`: product source of truth. `docs/agent-contracts.md`: contract source of truth; `npm run generate:contracts` regenerates `schemas/`.
- `docs/superpowers/plans/2026-12-11-m10-fase-2.md`: the Fase 2 milestone plan and the pack approval checklist.
- `scripts/evaluate.mjs` + `scripts/lib/evaluation.mjs`: golden evaluation and §15 metrics. `scripts/package.mjs` + `scripts/lib/tar.mjs` + `scripts/invalidate-release.mjs`: fail-closed deterministic packaging.
- `hermes_bcc/`: native bridge (`contracts.py`), commands, privacy hook, research tool. `tests/hermes/`, `tests/scripts/`, `tests/golden/`: suites and approved goldens.

## Current Focus

- v0.1.5 is published (2026-12-12, tag `v0.1.5` on `main` `07ea822`, https://github.com/fedec65/bettercallclaude_hermes/releases/tag/v0.1.5): the README now tells an operator how to have a Hermes agent install the plugin, and the catalog counts are refreshed (30 shared skills, 15 packs, 45 registered). The agent-driven install was exercised for real: a Hermes 0.21.6 session was asked to run `hermes plugins install https://github.com/fedec65/bettercallclaude_hermes.git --force --enable --yes-deps`, the agent ran it, and the result was v0.1.4 enabled with doctor passing. Published checksums verify and the user's Hermes now runs the published 0.1.5 artifact.
- M11 (Lawve + selective MCP registry) is implemented and reviewed on `dev`: 10 commits `2373ccc..c211e95` (2026-12-12), subagent-driven with per-task reviews and a split final review. Spec: `docs/superpowers/specs/2026-12-12-m11-selective-mcp-registry-lawve-design.md`; plan: `docs/superpowers/plans/2026-12-12-m11-selective-mcp-registry-lawve.md`. Delivered: `mcp/sources.json` + schema + validator, Lawve packaged (`pending_jurist`, technically `unverified`), 9 national candidates out of `.mcp.json`, native-only `mcp/` packaging, read-only `bcc_source_select` (4th tool), lifecycle/allowlist guardrails in `bcc_research_query`, fail-closed dynamic privacy hook, skill routing, `mcp-routing` golden, docs. `npm run check` passes; `BCC_RELEASE=1 npm run validate` fails closed on 13 pending lines as designed. Fix wave `c211e95` closed the final review's Critical (privacy hook now cached + fail-closed on unreadable `mcp.json`). Deferred to maintainer: `citation-verify-ita` role heuristic, `privacy_mode` selector semantics, `intl-coverage` access path to `mcp/sources.json`. No push/merge/release authorized.
- Measured results unchanged: citations 4/4, coverage 2/2, conflict 1/1, zero tier C violations, pilot adoption `not_measured`. One cross-border golden only — a smoke signal.
- Nothing is deployed: the repository release is the only published artifact.

## Next Steps

- The objective "fix the v0.1.0 notes, then execute Fase 2" is complete: notes corrected, Fase 2 commands and packs shipped in v0.1.2 and v0.1.3, the model requirement and per-model benchmark published in v0.1.4, the agent install instructions in v0.1.5.
- M11 implementation is code-complete on `dev`: validated MCP source registry, packaged Lawve catalog entry, all-pack candidate lifecycle, native `bcc_source_select`, retrieval lifecycle/tool guardrails, prompt routing, source-selection golden and documentation. Lawve and candidates remain `pending_jurist`; Lawve also remains technically `unverified` until the operator completes OAuth/tool verification. No push, merge, release or live MCP call is authorized.
- Future work starts on request only.
- 2026-12-13: user authorized promoting M11 — `dev` pushed (13 commits) and PR #17 opened (dev → main, https://github.com/fedec65/bettercallclaude_hermes/pull/17). Devin Review was pending; CI/Devin outcome and any merge decision await the next turn.
- 2026-12-13 (later): Devin left 4 findings on PR #17, all verified real — (1) `npm run package` bypassed the MCP source release gate, (2) selector rejected intake intents `conflict`/`adversarial`/`coverage`, (3) golden/evaluator hardcoded Lawve's pending state, breaking future approved-state packaging, (4) CAS wildcard offered as domestic case law. Fixed in `7cd2ca6` (gate wired into `packageRelease` release validation + regression tests; new `sports_arbitration` capability for tas-jurisprudence, selected only on explicit request; note `cite` intent yields `limited` for CH — no national citation source, documented in test). Pushed; Devin re-review in progress.
- Before any completion claim run `npm run check`, `npm run build`, `npm run release:check` and Hermes doctor/validate on both generated artifacts.
- Keep this file under ~60 lines and commit it; a checkout overwrites it if left dirty.
