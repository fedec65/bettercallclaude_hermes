# Fase 3 — From Legal Research Plugin to International Law-Firm Agent Team: Roadmap

> **For agentic workers:** this is a *roadmap proposal*, not an executable plan. Per the writing-plans scope check, each phase gets its own bite-sized implementation plan (`docs/superpowers/plans/YYYY-MM-DD-<phase>.md`) at kickoff, after user approval. Do not start implementation from this document alone.

**Goal:** grow BetterCallClaude International from a multi-jurisdiction legal research plugin into the agent layer of an international law firm: verified live sources for more jurisdictions, specialist practice-group agents, firm-grade functions (conflict check, matter management, human supervision), and real document work products.

**Architecture:** the existing skeleton absorbs all four phases without rewrites — new sources enter `mcp/sources.json` (candidate → packaged lifecycle), new roles are skills + contracts enforced by `bcc_delegate_contract`, quality gates are `local-counsel-gatekeeper` + `bcc_delivery_guard`, privacy stays fail-closed via `pre_tool_call`. Each phase adds skills, contracts, packs and goldens to that skeleton.

**Tech Stack:** Markdown skills/packs (Hermes native + Agent Plugins v1), Python adapter (`hermes_bcc/`), JSON Schema contracts (`schemas/`, generated), Node tooling (`npm run check|eval|package`), Hermes >= 0.21.6.

## Global Constraints

- New legal content starts `UNREVIEWED`/`pending_jurist`; the user reports jurist approval before merge. `BCC_RELEASE=1 npm run validate` must pass for any release.
- Never invent endpoints, URLs, citations or legal facts. A coverage tier upgrade requires evidence of real retrieval; a source without a working, verified endpoint stays a candidate and its pack stays tier C.
- No new external data sources without updating spec §9 (`docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`) and asking first (`docs/AGENTS.md` §10).
- Definition of done for every task: `docs/AGENTS.md` §7 (`npm run check` green, goldens, CHANGELOG entry).
- No push, merge, tag, release or deploy without the user's explicit authorization, each time.
- **Positioning principle (UPL):** the plugin is the agent team *of* a law firm, never the firm. It does not practise law; a licensed lawyer supervises and signs every deliverable. This principle must be stated in the spec and README in Phase A and reflected in every new prompt.

## Sequencing rationale

A (coverage) multiplies the value of everything else and reuses the M11 registry. B (practice groups) builds on A where sources are live (CH/IT/ES first). C (firm functions) wraps A+B in firm-grade process and is what makes the tool deployable inside a real firm. D (documents) produces the final work product on top of validated A–C output. Each phase ships working, testable software on its own.

---

## Phase A — Coverage expansion (jurisdictions and sources)

**Goal:** live primary-source retrieval beyond CH/IT/ES, with honest tiers everywhere else.

**Scope, in:** technical verification of candidate sources; promotion to `packaged` where verified; deepening the five light packs (`nl`, `at`, `be`, `sg`, `ae`) into full packs; goldens and docs.
**Scope, out:** sources with no verifiable endpoint (they stay candidates); pack content without jurist review.

**Task outline** (bite-sized plan at kickoff):

- **A1 — Source scouting and technical verification.** For each of the 9 catalogued candidates plus the Fase 2 targets (Légifrance/Judilibre, rechtsinformationen.bund.de, GovInfo, CourtListener, Dutch Law MCP, GLEIF, OpenSanctions, …): check whether a working Streamable HTTP MCP endpoint exists; record endpoint, auth model, discovered tool list, and one sample call as evidence. Output: a verification report per source (in the registry's review metadata or `docs/sources.md`).
- **A2 — Registry promotion.** Promote verified sources to `packaged` in `mcp/sources.json`; add their endpoints to `.mcp.json`; `npm run sync:mcp`; update the privacy hook test matrix for the new tool names.
- **A3 — Pack deepening.** For `nl`, `at`, `be`, `sg`, `ae`: add `references/{sources,courts,citation,procedure,privilege,glossary}.md` following `packs/de/`; every factual statement carries a source URL and a `verified:` date; `<!-- UNREVIEWED -->` until jurist approval.
- **A4 — Goldens.** Add at least one golden per newly live source (per `docs/AGENTS.md` §7.2); never edit expected outcomes to make tests pass.
- **A5 — Docs.** Regenerate `docs/coverage-matrix.md`; update spec §9, README coverage table, `CHANGELOG.md`; add the UPL positioning principle to spec + README.

**Checklist (phase done when):**

- [ ] Every `packaged` source in `mcp/sources.json` has recorded technical evidence (endpoint reachable, tools listed, sample call).
- [ ] No source was promoted on the basis of a portal page alone; unverified candidates remain `candidate` with packs at tier C.
- [ ] The five light packs are full packs or honestly still light, with review status visible in the coverage matrix.
- [ ] New goldens exist for every newly live source and are jurist-approved.
- [ ] `npm run check` green; `npm run eval` green; `BCC_RELEASE=1 npm run validate` passes after approvals.
- [ ] Spec §9, README, coverage matrix and CHANGELOG updated; UPL principle stated.

**Risks / open questions:** most candidates may have no public endpoint — Phase A's real deliverable may be fewer promotions than hoped; that outcome is a success if it is honest. Which sources to scout first: DE and FR (largest gap next to live CH/IT/ES).

---

## Phase B — Practice groups (specialist agents)

**Goal:** specialist agents for 3–4 legal disciplines, selected where CH/IT/ES sources are already live.

**Proposal (user picks):** corporate/M&A, litigation & arbitration, data protection, employment. Deliberately excluded in this phase: tax, criminal, family — highest liability and UPL sensitivity, revisit later.

**Task outline:**

- **B1 — Discipline selection and spec update.** User confirms the 3–4 areas; spec §5/§6 updated with the new roles and their boundaries ("Do NOT use for: …").
- **B2 — Skills and contracts.** Per discipline: one skill (`skills/<discipline>-expert/`, under ~500 lines, role/procedure/Do-NOT boundaries, one valid contract example) plus its contract in `docs/agent-contracts.md`; `npm run generate:contracts` regenerates `schemas/`.
- **B3 — Routing.** Orchestrator/intent mapping sends matter types to the right practice skill; `bcc_source_select` gains the discipline if it changes source eligibility.
- **B4 — Discipline guardrails.** E.g. employment: mandatory local-counsel flag for anything beyond general principles; data protection: EU-wide vs national law separation; litigation: never predict outcomes.
- **B5 — Goldens.** At least one golden per discipline, exercising the live CH/IT/ES sources; §15 metrics recomputed.
- **B6 — Docs.** Coverage matrix, README command/skill counts, CHANGELOG.

**Checklist:**

- [ ] Each new skill states role, inputs, outputs, procedure and Do-NOT boundaries, and references its contract by name with a valid example.
- [ ] Every new/changed role has a jurist-approved golden whose output validates against its contract.
- [ ] No skill states law it has not retrieved (tier C rules intact); discipline guardrails tested in goldens.
- [ ] `npm run check` and `npm run eval` green; schemas regenerated; CHANGELOG entry.
- [ ] Skill counts in README and manifests updated.

**Risks:** practice-area prompts drift into legal advice tone — guardrail goldens must include refusal cases.

---

## Phase C — Firm functions (conflict check, matter management, supervision)

**Goal:** the three functions every real firm has and the plugin lacks.

**Task outline:**

- **C1 — Conflict check at intake.** Extend the matter-intake contract (`schemas/matter-intake.schema.json`, source `docs/agent-contracts.md`) with a conflict-check stage: parties and adverse parties recorded, result values `clear|potential_conflict|confirmed_conflict`; `confirmed_conflict` blocks the deliverable at the delivery guard.
- **C2 — Matter management.** Define a matter file format (facts, parties, sources retrieved, drafts, decisions) stored **locally only** (privacy hook must never see matter content leave the machine); commands or skill to open/continue/close a matter.
- **C3 — Responsible-attorney supervision.** A supervision step between gatekeeper and delivery: the deliverable is presented for explicit human approval before release; headless/no-interactive sessions fail closed (consistent with the existing privacy escalation behaviour).
- **C4 — Goldens and docs.** Golden for a matter with a confirmed conflict (must be blocked); golden for a supervised delivery; spec §4/§11, README, CHANGELOG.

**Checklist:**

- [ ] Conflict check runs before any research spend on a matter; `confirmed_conflict` blocks delivery with a clear message.
- [ ] Matter files never trigger the privacy hook (local-only proof in tests).
- [ ] Supervision gate fails closed without an interactive user.
- [ ] Goldens cover the blocked-conflict and supervised-delivery paths; jurist-approved.
- [ ] `npm run check` green; spec/README/CHANGELOG updated.

**Risks / open questions:** matter storage location and retention are operator decisions — needs a user decision (default: plain files under an operator-chosen directory, never synced).

---

## Phase D — Document pipeline (real work products)

**Goal:** the final work product — contracts, opinions, memoranda — generated only from validated content.

**Task outline:**

- **D1 — `/intl-draft` extension.** Long-form documents from validated content only; a template library (`skills/intl-legal-drafter/templates/`) for the artifact types (governing-law clause, NDA skeleton, legal opinion, memo); placeholders cross-checked against retrieved sources.
- **D2 — Document verification loop.** Citation verification applies to every section of a multi-section document, not only the deliverable envelope; mismatches block delivery section-by-section.
- **D3 — Goldens and docs.** Golden producing a multi-section document from the UC2 fixture; §15 metrics; README, spec §6, CHANGELOG.

**Checklist:**

- [ ] A document with an unverified citation anywhere is blocked, not just flagged.
- [ ] Templates contain no legal facts of their own — only structure; facts come from retrieved records.
- [ ] Golden with a multi-section document passes end-to-end; jurist-approved.
- [ ] `npm run check` green; docs updated.

**Risks:** long documents stress the model (see `docs/model-benchmark.md`); the delegation budget and template size limits need a benchmark refresh in this phase.

---

## Cross-phase work

- Evaluation harness grows with every phase: goldens per discipline × jurisdiction, §15 metrics recomputed and reported honestly (`not_measured` where eligibility is missing).
- Per-model benchmark refresh (`docs/model-benchmark.md`) after Phase B and D, on deeper pipelines.
- Every phase: CHANGELOG entry, spec version note, coverage matrix regeneration where packs changed.

## Decision points for the user

1. Phase A: approve the scouting list and, after the verification report, which sources actually get promoted (evidence-based).
2. Phase B: confirm the 3–4 disciplines (proposal above).
3. Phase C: matter-file storage location and retention policy.
4. Roadmap approval: authorize writing the Phase A bite-sized implementation plan.
