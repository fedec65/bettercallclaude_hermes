# Changelog

## [Unreleased]

## [0.1.13] — 2026-12-28

Catalog review round 3 fixes (NousResearch/hermes-agent#171782).

- Legal tool guard: direct-call blocking now matches Hermes-normalized `mcp__<server>__` prefixes (`[^A-Za-z0-9_]` folded to `_`, as in Hermes `sanitize_mcp_name_component`) for every packaged server in `mcp.json`, tested individually across all 21 servers (including 64-character hash-clamped tool names). The hook callback now fails closed on unexpected internal errors too.
- Matter storage defaults to a profile-local `matters` directory under the active profile's plugin data directory (`0700`); the reviewer allowlist defaults to the profile-local plugin setting `settings.reviewers` (list of attorney ids). `BCC_MATTER_DIR` and `BCC_ATTORNEYS` become optional explicit cross-profile shared overrides (`BCC_MATTER_DIR` must still point to an existing directory; neither variable is required).
- Direct-call protection claims in the README, spec, `AGENTS.md` and skills are qualified: the block covers only packaged server prefixes, not operator-chosen aliases or non-MCP egress (wording-checked only), and applies only where the plugin hook is loaded.

## [0.1.12] — 2026-12-23

Catalog review round 2 fixes (NousResearch/hermes-agent#171782).

- The `pre_tool_call` privacy hook now wording-checks `web_extract`, `browser_exec` and `execute_code` in addition to `mcp__` tools, `web_search`, `web_fetch` and network commands in `terminal`/`bash`; the README states the hook is a wording check on those tools, not a guarantee.
- A deliverable carrying practice analyses requires a recorded matter: `bcc_delivery_guard` fails closed when `practice` is set without `matter_id` (previously the attorney sign-off gate was silently skipped), and the orchestrator skill instructs opening a matter before running practice experts.

## [0.1.11] — 2026-12-20

Catalog review follow-up (NousResearch/hermes-agent#171782).

- `JurisdictionResolution.mcp_sources` is generated from the packaged source registry (`mcp/sources.json`). The previous enum listed three legacy ids that matched none of the 21 configured servers, so every real resolution naming a configured source failed delegation validation against the `output_schema`.
- Declare `jsonschema>=4.0,<5` as the adapter's runtime dependency in `pyproject.toml`: it is the validator the contract bridge and the delivery guard run, and Hermes relies on it for `output_schema` validation.
- `bcc_matter_store` returns a state summary (matter id, status, conflict result without party names, entry counts) instead of the full matter record; the tool description and the README state that the summary reaches the model provider as tool output, while matter content is never sent to legal MCP sources, research queries or contracts.
- Delivery on a `potential_conflict` matter now requires an `approved` supervision entry for the deliverable (previously documented, not enforced); new synthetic `phase-c-potential-conflict` golden, pending jurist approval.
- README states the privacy defaults out of the box (`balanced`, empty `jurisdiction_modes`, no Ollama exemption, matter and supervision functions fail closed until configured) and that the `BCC_ATTORNEYS` gate checks the recorded attorney id, not who supplied it; the "headless sessions cannot self-approve" wording is removed.
- Devin review round 1 (PR #29): when the delivery guard blocks only for responsible-attorney sign-off, the orchestrator now presents the exact pending draft (marked as pending attorney approval, not delivered) with its `run_id` before `/intl-supervise` records a decision, and reruns the guard on the same unchanged draft after approval; `/intl-supervise` requires reviewing the pending draft first.
- Devin review round 2 (PR #29): the matter gate no longer short-circuits the delivery guard. A pending sign-off is reported together with every other blocker (tier mismatches, document and citation gates), so an approval is requested only when sign-off is the sole reason the draft cannot be released; regression test with a missing approval and a coverage-tier mismatch.

## [0.1.10] — 2026-12-16

Phase D (Fase 3) document pipeline.

- Add the `intl-legal-drafter` template library (`memo`, `legal-opinion`, `nda-skeleton`, `governing-law-clause`): structure only, no legal facts; `/intl-draft` asks for the instrument and loads the matching template.
- Extend `Deliverable` with `artifact_type` and required `open_placeholders`; extend `CitationVerification` results with an optional `section` for section-scoped verification.
- The delivery guard now verifies documents section by section: every `{{source:<id>}}` assertion needs a matching section-scoped citation result, every `[PLACEHOLDER]` must be declared, and the whole document fails closed on any blocked section.
- Add the `document-pipeline` golden kind and the `document-memo` synthetic golden (multi-section memo from the UC2 fixture), pending jurist approval (gate GD-1).

## [0.1.9] — 2026-12-16

Phase C (Fase 3) firm functions.

- Add the local-only native `bcc_matter_store` tool (open/record/continue/close/read) operating on matter files under the operator's `BCC_MATTER_DIR`; it never makes network calls, so matter content is invisible to the `pre_tool_call` privacy hook (characterization test).
- Extend the `MatterIntake` contract with `adverse_parties` and `conflict_check` (`clear | potential_conflict | confirmed_conflict | null`); the conflict check is a deterministic local name match (normalisation + legal-form token stripping, no LLM) run at intake and persisted in the matter file.
- `confirmed_conflict` blocks live retrieval (`bcc_research_query`, `conflict_blocked`) and delivery (delivery guard) before any research spend; missing or corrupt matter files fail closed in both gates.
- Practice deliverables require a responsible-attorney supervision entry (`deliverable_ref` + `approved|rejected`) recorded in the matter file via the TUI-only `/intl-supervise` command; headless sessions can never self-approve.
- Add the `/intl-matter` and `/intl-supervise` native commands with their operational skills; catalog 36 shared skills and 15 country packs, 51 registered.
- Add the `firm-gate` golden evaluator kind and two synthetic goldens (`phase-c-conflict`, `phase-c-supervision`), jurist-approved (gate GC-2).
- Devin review round 3 (PR #26): accent folding now decomposes canonically and drops combining marks only on Latin base letters, so every precomposed accented spelling (Vietnamese `Nguyễn Thị Hồng` vs `Nguyen Thi Hong`) confirms while Indic marks stay significant.
- Devin review round 2 (PR #26): Latin-accent folding is table-driven (NFC + casefold) instead of NFKD mark-stripping, so Indic names with significant vowel signs (अमित शर्मा vs अमीर शर्मा) no longer collapse to one key; staging files are uniquely created per save (`mkstemp`), fixing cross-session temp-file collisions (concurrent edits remain last-writer-wins and documented); names whose loose normalization matches while their strict keys differ (e.g. "SA Finance" vs "Finance Ltd") are flagged `potential_conflict` for attorney review; an empty intake `record` re-runs the conflict check after manual file edits (documented in `/intl-matter`).
- Devin review round 1 (PR #26): record intake merges and deduplicates parties instead of replacing the saved lists; name matching is Unicode-aware (Cyrillic/Arabic/Han exact conflicts) and exact confirmed conflicts use a conservative key that strips legal forms only in suffix position (leading form-like tokens such as "SA Finance" are not promoted to a hard block); matter saves are atomic (temp file + rename, `0600` permissions) so a failed write cannot destroy an existing record; supervision recording requires the operator-configured `BCC_ATTORNEYS` allowlist and fails closed without it; delivery supervision approval binds to the deliverable's own `run_id` and a mismatched `deliverable_ref` is refused; `conflict_blocked` and `matter_unavailable` join the `AgentError` code contract; the orchestrator binds a recorded matter's `matter_id` to every research and delivery gate call; the firm-gate evaluator preflights the Python `jsonschema` dependency and the README documents the Python setup for evaluation.

## [0.1.8] — 2026-12-16

Phase B (Fase 3) practice groups.

## [0.1.7] — 2026-12-15

Phase A (Fase 3) coverage expansion.

### Added

- Document the native Hermes target, separate native and Agent Plugins v1 artifacts, and cross-platform command naming.
- Record the M9.1–M9.7 implementation milestones.
- Add reproducible native Hermes and Agent Plugins v1 builds with MCP schema synchronization.
- Add native skill and command registration with installation-only safeguards.
- Add Markdown, frontmatter, manifest and package validation with Node and Python unit tests.
- Generate ten JSON Schema 2020-12 contracts from `docs/agent-contracts.md` and detect generated-file drift.
- Add the native `bcc_delegate_contract` tool with synchronous `delegate_task.output_schema` validation and safe `AgentError` conversion.
- Add operational intake and jurisdiction-routing role skills and CLI command injection; live MCP research remains disabled.
- Add the native UC2 fixture pipeline with seven role skills, official LDIP/Rome I/Lugano records, gated Deliverable output, and `npm run eval -- --case uc2`; jurist approval was reported by the maintainer on 2026-12-06.
- Add native fail-closed `pre_tool_call` privacy routing with strict/balanced/cloud modes, local Ollama exemption, and jurisdiction overrides.
- Add `bcc_delivery_guard` for schema-validated memos, consistent delivery gates, tier C warning coverage, and visible local-counsel guidance.
- Expand the native MVP with ten additional roles, six commands, ten country packs, legal-family routing, and generated coverage metadata.
- Configure eighteen existing CH/IT/ES HTTP sources for native use while keeping portable MCP empty; release validation rejects unreviewed content; the user-maintainer confirmed jurist approval of the M9.6 pack/catalog content on 2026-12-06.
- Separate routing/UC2/expanded native branches, gate translated drafts, package coverage data, use ISO `gb`, and enforce native research through privacy-reviewed `bcc_research_query` while blocking direct legal MCP calls.
- Detect missing MCP grants/connections and failed Hermes envelopes as `source_unavailable`, with host `mcp_servers` and effective-plugin `mcp_allowlist` setup guidance; validation errors direct users to correct request arguments, while authentication, denied approval, and unknown envelopes retain source-specific or neutral guidance.
- Add an aggregate offline evaluation with the §15 technical metrics, a fail-closed release gate, deterministic native and portable release archives with SHA-256 checksums, and a release manifest that separates technical readiness from the unmeasured MVP pilot target.
- Add the Fase 2 commands `/intl-compare`, `/intl-horizon` and `/intl-draft` as thin native wrappers over the existing role skills, with per-country source, coverage-tier and local-counsel rules for the comparison, dated proposal-versus-adopted entries for the watch, and validated-input-only drafting with placeholders and the requested summary length; no new contract, portable package unchanged.
- Add the five Fase 2 MCP source targets (Légifrance/Judilibre, rechtsinformationen.bund.de, GovInfo, OpenSanctions, GLEIF) to the product specification with the verification status of each official portal; the servers stay operator-provided and no endpoint was invented.
- Add the five light country packs NL, AT, BE, SG and AE as index-only packs listing the verified official source registries, reviewed by the maintainer as jurist on 2026-12-11, with the generated coverage matrix covering all fifteen packs.
- Document the model requirement of the multi-agent pipeline and the operator's `delegation.model` pin, and add the per-model benchmark the product specification requires, with the first measured evidence that the models differ in process adherence rather than in output validity.
- Document how a Hermes agent installs the plugin on the operator's behalf, and refresh the catalog counts to the shipped thirty shared skills and fifteen country packs.
- Add a validated MCP source registry, a read-only `bcc_source_select` tool, and a uniform lifecycle for all fifteen packs; Lawve and the nine national candidates are registry metadata only, all approved by the maintainer as jurist on 2026-12-13 and activated only after endpoint/tool verification — Lawve specifically after its provider fixes an RFC 8414 OAuth issuer mismatch in the protected-resource metadata.
- Phase A (Fase 3) coverage expansion: live verification of all ten candidate MCP sources with recorded evidence (`docs/source-verification.md`); `legifrance-judilibre` (community open-data server justicelibre.org), `openlaw` (community server legalaispace) and `gleif` (official) promoted to packaged after verification, bringing the packaged endpoint set from 18 to 21; `global-law` (Lexifina, multi-jurisdiction statutory history) admitted as a supporting candidate and approved by the maintainer as jurist on 2026-12-15; `legal-data-hunter` not admitted (opaque provenance); the dead dutch-law endpoint was removed from the registry.
- Phase A (Fase 3) pack work: the `fr` and `gb` packs record their new live sources; the five light packs `nl`, `at`, `be`, `sg`, `ae` gain sourced reference sections (sources, courts, citation, procedure, privilege, glossary), every fact carrying an official source URL and a verified date. The pack content and the fr/gb routing goldens were approved by the maintainer as jurist on 2026-12-15 (gates G2/G3).
- State the UPL positioning principle in the specification and README: the plugin is the agent team of a law firm, never the firm; a licensed lawyer supervises and signs every deliverable.
- Phase B (Fase 3) practice groups: four specialist experts — `corporate-expert`, `litigation-expert`, `data-protection-expert`, `employment-expert` — each with its own contract (`CorporateAnalysis`, `LitigationAssessment`, `DataProtectionAssessment`, `EmploymentAnalysis` in `docs/agent-contracts.md`), additive orchestrator routing after the legal-family experts, and one synthetic pipeline golden per discipline (guardrail evidence in each practice stage: no tax advice, no outcome prediction, EU/national separation, local-counsel flag). The pipeline evaluator now validates every stage payload against its contract schema. Catalog: 34 shared skills, 49 registered. Contracts, skills and goldens were approved by the maintainer as jurist on 2026-12-15 (gates GB-2/GB-3). Excluded by design: tax, criminal, family.

### Fixed

- Align product-specification and agent-contract references with the files in `docs/`.
- Parse skill frontmatter with Hermes's safe YAML parser, preserve activation metadata during native registration, reject malformed portable manifest name/author fields, and include `LICENSE` in both distribution artifacts.
- Resolve the active Hermes parent and use synchronous public delegation, preserve schema-valid `AgentError` details, enforce documented literal choices, and provide a reduced direct-routing path for Agent Plugins v1.
- Resolve portable skills through their advertised package namespace, wait for blocking clarifications, and add reusable `FactRef`/`DocumentRef` contract types.
- Display non-blocking gatekeeper guidance alongside the unchanged reviewed UC2 memo and validate golden deliverables with Ajv 8.20.0 without requiring Python.
- Require complete claim/source citation pairs and finding-matched coverage tiers; restrict the Ollama exemption to explicitly configured local endpoints and reject malformed jurisdiction maps.
- Pass actual findings to citation review and preserve existing claim IDs regardless of memo order.
- Correct the README skill count, replace the empty `hermes plugins capabilities` check with `hermes plugins show` and `doctor`, and state that the native and portable artifacts share one plugin id, so a Hermes profile holds one or the other.
- Replace the non-working Hermes install instructions with the verified artifact route: `hermes plugins adopt` rejects a built artifact, and installing the repository root is blocked by Hermes' install scan.
- Document the allowed `AgentError` codes and the single-contract-block rule in the orchestrator and intake skills, so a live agent cannot emit a code the contract schema rejects; a regression test keeps the prompt and the schema in sync.
