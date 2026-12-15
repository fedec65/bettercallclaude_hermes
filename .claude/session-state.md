# Session State

Keep only what is needed to continue cold. Commit systematically — a checkout overwrites this file.

## Decisions & rules (standing)

- Remote `https://github.com/fedec65/bettercallclaude_hermes.git`. Flow: work on `dev` → PR `dev`→`main` → Devin → fix verified findings → merge → tag/release only with explicit authorization each time. `main` carries the released state.
- Shipped project is Hermes-native (`plugin.yaml` + `hermes_bcc/`) + portable Agent Plugins v1 (routing-only, empty `mcp.json`). The Claude layout in `docs/AGENTS.md` §2.1 is historical, never shipped. Never point Hermes at the repo root (dual manifest); install route = git-ify the built artifact, then `hermes plugins install "file://$PWD" --enable --yes-deps`.
- New legal content starts `UNREVIEWED`/`pending_jurist`; maintainer reports jurist approval before merge. `BCC_RELEASE=1 npm run validate` refuses unreviewed content (fails closed by design). Never invent endpoints, facts, citations. Evidence-based tiers only.
- UPL positioning principle (spec §1 + README): the plugin is the agent team *of* a law firm, never the firm; a licensed lawyer supervises and signs every deliverable.
- Live retrieval only via `bcc_research_query` after privacy review; direct legal MCP calls blocked by the fail-closed `pre_tool_call` hook. Packaged source = `mcp/sources.json` entry, `.mcp.json` endpoint, allowlist grant, exact read-only `allowed_tools`.
- Install-discovery gotchas: `hermes plugins capabilities` and `hermes prompt-size` show nothing for this plugin (not proof of registration); slash commands only in interactive TUI; `<!-- UNREVIEWED -->` must sit in the pack SKILL.md (after frontmatter) for the coverage matrix to show pending; two concurrent Hermes sessions over one plugin dir break tool exposure (run sequentially).

## Where things are (2026-12-15)

- Released: v0.1.6 `939c91b` published (checksums verified after download). Fase 3 roadmap APPROVED: `docs/superpowers/plans/2026-12-15-fase-3-law-firm-roadmap.md` (Phase A coverage — DONE, merged; B practice groups — proposal corporate/litigation/data-protection/employment, user picks; C firm functions; D document pipeline).
- Phase A on `main` (`e02bf99`, PR #22, Devin 2 rounds): 21 packaged endpoints (18 CH/IT/ES + legifrance-judilibre via community justicelibre.org fr/eu + openlaw via community legalaispace gb/eu, `allowed_tools` confined to 16 reviewed UK/EU tools + `citation` capability + gleif official supporting). global-law (Lexifina, `https://global-law.lexifina.com/mcp`) = supporting candidate, jurist-approved, technically verified. Evidence: `docs/source-verification.md`. 5 packs deepened + approved (nl/at/be/sg/ae; BE art. 352 vs legacy 458; SG SSO WAF note; AE state/sharia split). dutch-law endpoint dead→nulled. lawve candidate (RFC 8414 provider bug unchanged — report text ready to file). legal-data-hunter NOT admitted (opaque provenance).
- Deferred to final review: gleif has no routing golden (`*` auxiliary not representable in source-selection schema) and no eligibility unit test; verification-doc auth vocab free-text; govinfo/courtlistener tools documented-not-discovered.
- Auth-gated endpoints awaiting operator credentials: german-federal-law (ansvar.eu OAuth), courtlistener (official OAuth), govinfo (official api_key), lawstronaut (paid bearer), opensanctions (official api_key).

## VPS/Mac operator notes (verified)

- VPS: docker Hermes, home `/data/.hermes` (use plugin id with doctor); restricted `lshell` (single commands, no loops). Mac+VPS installs run 0.1.5/0.1.6 — upgrade via documented git install after v0.1.7.
- Hermes OAuth: browser flow + loopback callback; tokens in `$HERMES_HOME/mcp-tokens/`; device flow (RFC 8628) only if provider exposes device endpoint; `hermes mcp add/test/login/reauth`; allowlist via `hermes config set plugins.entries.bettercallclaude-international.mcp_allowlist '[...]'` (YAML-parsed).
- Subagent dispatch of coder implementers fails intermittently (opaque stop, M9.7 mode) — fallback: parallel `explore` scouts for research + controller writes (worked for all Phase A); reviewer dispatches work.

## Next steps

- v0.1.7 PUBLISHED (2026-12-15, `main` `c63de84`): Phase A coverage expansion — 21 packaged endpoints, global-law supporting candidate, 5 packs deepened, UPL positioning.
- v0.1.8 PUBLISHED (2026-12-16, `main` `9bb0f10`, https://github.com/fedec65/bettercallclaude_hermes/releases/tag/v0.1.8): Phase B practice groups — 4 experts + contracts, additive routing, per-stage schema validation in the evaluator, delivery guard requires citation results for sourced practice entries (P:<Contract>:<section>:<ordinal>). Devin rounds 1-3: 5 findings all resolved (delivery-check gap for practice claims, employment flag enum wording, CEDU mislabel -> coe level, untagged roles level, unsubstantiated fixture MATCH -> enriched excerpt). Assets checksum-verified OK.
- 2026-12-16 (Phase C handoff): handoff per la nuova sessione focalizzata su Phase C (funzioni di studio: conflict check C1, matter management C2, supervisione C3, golden/docs C4) scritto in `$TMPDIR/bcc-international-handoff-phase-c-2026-12-16.md` (ephemeral — copiare altrove se serve oltre il reboot). Decisione aperta da raccogliere all'avvio: location/retention dei matter file.
- Then on request: Lawve re-test when provider fixes metadata (flip `technical_review`, re-activate); Phase B kickoff (disciplines + bite-sized plan).
- 2026-12-15 (Phase B KICKOFF): plan written `docs/superpowers/plans/2026-12-15-fase-3-phase-b-practice-groups.md` — four practice-group experts (corporate, litigation & arbitration, data protection, employment; tax/criminal/family excluded per roadmap), four new contracts in `docs/agent-contracts.md` (§15–18, names: CorporateAnalysis, LitigationAssessment, DataProtectionAssessment, EmploymentAnalysis), additive orchestrator routing after family experts, four pipeline goldens with one refusal case each, catalog 30→34 skills. Gates: GB-1 plan approval, GB-2 contracts/skills jurist, GB-3 goldens+catalog jurist, GB-4 push/PR. AWAITING maintainer plan approval.
- 2026-12-15 (Phase B tasks B1–B6 APPROVED): GB-2 (contracts+skills) and GB-3 (goldens+catalog) given by maintainer; markers removed, goldens approved, CHANGELOG updated (`16d87c2`). `lint`+`check` (43/43)+`eval`+`BCC_RELEASE=1 validate`+`release:check` ALL GREEN. `dev` 10 commits ahead, NOT pushed. AWAITING GB-4 (push+PR → Devin → merge; release v0.1.8 is a separate decision).
