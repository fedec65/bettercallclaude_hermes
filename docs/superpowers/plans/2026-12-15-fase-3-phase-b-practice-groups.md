# Phase B — Practice Groups Implementation Plan (Fase 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** add four specialist practice-group agents — corporate, litigation & arbitration, data protection, employment — as skills + contracts that plug into the existing pipeline as optional specialist consults after the legal-family experts, with per-discipline guardrails and one golden per discipline.

**Architecture:** practice groups reuse the existing skeleton unchanged. Each discipline is one skill (`skills/<discipline>-expert/`) plus one contract section in `docs/agent-contracts.md` (schemas regenerated). The orchestrator gains one additive routing step: after family experts, if the intake maps to a discipline, delegate to the practice skill with all prior outputs. When no discipline matches, the flow is byte-identical to today (UC2 and all existing goldens must keep passing untouched). Practice analysis is advisory input to the gatekeeper/summarizer, never a bypass of the delivery gates.

**Tech Stack:** Markdown skills, `docs/agent-contracts.md` (source of truth; `npm run generate:contracts` → `schemas/`), existing Node/Python tooling and golden harness. No new runtime dependencies, no new commands, no new MCP sources.

## Global Constraints

- Work on `dev`; commit each completed task; no push, merge, release or deploy without a separate explicit maintainer authorization (gates GB-1..GB-4 below).
- Disciplines in scope: **corporate, litigation & arbitration, data protection, employment**. Excluded: tax, criminal, family (liability/UPL sensitivity — roadmap decision).
- New legal/workflow content starts `UNREVIEWED`/`pending_jurist`; the maintainer reports jurist approval before merge. `BCC_RELEASE=1 npm run validate` must pass after approvals.
- Never state law that was not retrieved; tier C rules intact; every golden expectation written or validated by the maintainer as jurist — never edit approved golden expectations to force a pass.
- Goldens and unit tests use synthetic/recorded data only; no live network calls in automated tests.
- All 15 packs, the privacy hook, the delivery gates and the coverage-tier semantics are unchanged. Practice skills must not weaken or bypass any existing gate.
- UPL positioning: practice skills advise lawyers; they never present output as legal advice or as the practice of law.

## Maintainer gates

- **GB-1 (plan approval):** disciplines confirmed (default: the four in scope above).
- **GB-2 (after Task B2):** jurist approval of the four contracts and four skill prompts.
- **GB-3 (after Task B5):** jurist approval of the four discipline goldens and the `mvp-catalog` native_skills extension.
- **GB-4:** push/PR authorization.

## Grounding facts (verified 2026-12-15)

- Contracts live in `docs/agent-contracts.md` §0–14 with `## N. \`ContractName\` — producer → consumers` sections; `npm run generate:contracts` regenerates `schemas/` and drift is detected in validation. Shared types (§0.2), run envelope (§0.3), `AgentError` (§12) and flow summary (§13) are reused by every contract.
- Role skill shape: `skills/<name>/SKILL.md`, frontmatter `name` + `description` (when to use / Do-NOT-use boundaries), body = role, procedure, Do-NOT list, one valid `json bcc-contract` example. Reference: `skills/conflict-of-laws-agent/SKILL.md`.
- Orchestrator (`skills/intl-orchestrator/SKILL.md`) selects experts by legal family (lines ~39-46) and loads packs on demand; the UC2 fixture flow (steps 4-12) is fixed and approved. Routing change must be additive only.
- `tests/golden/mvp-catalog.yaml` `native_skills` enumerates all 30 skills explicitly; `tests/hermes/test_mvp_catalog.py` compares against actual registration — adding 4 skills requires extending the golden (GB-3) and nothing else mechanically.
- Pipeline goldens (`uc2.yaml`, kind pipeline) assert stage contracts, tiers and gates against `fixtures/uc2/pipeline.json`-style fixture data; source-selection goldens assert selector states.
- `bcc_delegate_contract` validates delegated output against the contract's JSON Schema and converts invalid output to `AgentError` — a new contract is enforced the moment its schema is generated and referenced.

---

### Task B1: Spec update and discipline taxonomy

**Files:**

- Modify: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` (§5 Agenti table, §6 Comandi e skill)

**Interfaces:**

- Produces: the four discipline names and boundaries ("Do NOT use for: …") that Tasks B2–B5 quote verbatim.

- [ ] **Step 1: Add four rows to the §5 agents table** — `<discipline>-expert` | Nuovo | Practice question + prior pipeline outputs | `<Discipline>Analysis` contract | Discipline boundaries as decided at GB-1 (corporate: no tax; litigation: no outcome prediction; data protection: EU vs national separation; employment: local-counsel flag beyond general principles).
- [ ] **Step 2: Note in §6** that practice skills are role skills consulted by the orchestrator, not user commands; command count stays 11.
- [ ] **Step 3: Validate and commit** — `npm run check`; commit `docs(spec): phase B practice groups — discipline taxonomy`.

### Task B2: Contracts and skills for the four disciplines

**Files:**

- Modify: `docs/agent-contracts.md` (new §15–§18, before Flow summary; renumber Flow/Versioning or place after §12 keeping flow summary last — follow the existing numbering convention exactly)
- Create: `skills/corporate-expert/SKILL.md`, `skills/litigation-expert/SKILL.md`, `skills/data-protection-expert/SKILL.md`, `skills/employment-expert/SKILL.md`
- Test: `tests/hermes/test_contracts.py` — extend only if it enumerates contracts; otherwise untouched
- Generated: `schemas/` via `npm run generate:contracts`

**Interfaces:**

- Consumes: shared types §0.2 (SourceRef etc.), run envelope §0.3, `AgentError` §12.
- Produces (later tasks rely on these exact names): contracts `CorporateAnalysis`, `LitigationAssessment`, `DataProtectionAssessment`, `EmploymentAnalysis`, version `0.1`, each with `run_id`, `agent`, `created_at`, per-discipline sections (below), `confidence`, `sources[]`, and each skill's SKILL.md under ~500 lines.

- [ ] **Step 1: Write the four contract sections.** Per-discipline required content (all values sourced via `SourceRef`; gaps → `result: uncertain` and a flag, mirroring `ConflictOfLawsAnalysis`):
  - `CorporateAnalysis`: `entity_and_form` (available forms, capital, governance — from retrieved sources only), `transactions` (signing/closing checkpoints), `regulatory_filings`, `open_issues`.
  - `LitigationAssessment`: `claims_and_defences`, `procedure_and_forum`, `evidence_and_burden`, `risk_factors` (qualitative only — never win probability), `settlement_considerations` as open issues, not advice.
  - `DataProtectionAssessment`: `roles_and_responsibilities` (controller/processor from retrieved law), `lawful_bases`, `data_subjects_rights`, `transfers` (EU-level vs national rules kept separate), `breach_and_enforcement`.
  - `EmploymentAnalysis`: `employment_relationship` (contract types, probation), `terms_and_conditions`, `termination` (notice, protection), `collective_aspects` (works councils/unions where retrieved).
- [ ] **Step 2: `npm run generate:contracts`** — confirm `schemas/` regenerated and drift check passes.
- [ ] **Step 3: Write the four SKILL.md files** following the `conflict-of-laws-agent` template: frontmatter description with explicit Do-NOT-use (corporate: no tax advice; litigation: no outcome prediction, no filing decisions; data protection: never merge EU and national rules into one claim; employment: mandatory local-counsel flag beyond general principles), body with role/procedure, exactly one valid `json bcc-contract` example each. Mark each file `<!-- UNREVIEWED -->`.
- [ ] **Step 4: Run checks and commit** — `npm run check` green (registration picks the skills up; if `test_mvp_catalog` fails on the count, that is Task B4's job — do NOT touch the golden here); commit `feat(skills): four practice-group experts with contracts (UNREVIEWED)`.

### Task B3: Orchestrator routing (additive)

**Files:**

- Modify: `skills/intl-orchestrator/SKILL.md` (expert-selection section and step list)
- Modify: `skills/intl-legal/SKILL.md` (intake description only if it enumerates follow-up roles)

**Interfaces:**

- Consumes: the four skills and contracts from Task B2.
- Produces: a discipline-mapping table (matter descriptors → discipline skill) and one new orchestrator step placed AFTER the family-expert delegations and BEFORE the summarizer.

- [ ] **Step 1: Add the discipline-mapping table** to the orchestrator: e.g. company formation/governance/M&A descriptors → `corporate-expert`; claims/defences/forum/strategy descriptors → `litigation-expert`; personal-data processing/transfer/breach descriptors → `data-protection-expert`; hiring/terms/termination/non-compete descriptors → `employment-expert`. Explicit fall-through: no match → no practice delegation (flow unchanged).
- [ ] **Step 2: Add the delegation step** — when a discipline matches, call `bcc_delegate_contract` with the practice skill and its contract, supplying complete prior outputs (intake, resolution, SourceRecords, JurisdictionFindings, conflict analysis if present). The practice output feeds the summarizer and gatekeeper like any other finding set.
- [ ] **Step 3: Verify UC2 regression** — `npm run eval -- --case uc2` must pass with zero changes to `uc2.yaml` or its fixture (UC2 maps to no discipline or to corporate with fixture-only data; the golden decides — if the mapping changes UC2's expected path, report, do not edit).
- [ ] **Step 4: Commit** — `feat(orchestrator): additive practice-group routing`.

### Task B4: Golden and catalog alignment

**Files:**

- Modify: `tests/golden/mvp-catalog.yaml` (`native_skills` += the four skills)
- Modify: `tests/hermes/test_mvp_catalog.py` only if it hardcodes the count/skill list
- README/manifests: skill counts refresh only where they are hardcoded (README "Catalog: 30 shared skills" line)

**Interfaces:**

- Consumes: skills from B2, routing from B3.
- Produces: green `test_mvp_catalog` against the extended golden; README count line updated (30 → 34 shared skills, 45 → 49 registered).

- [ ] **Step 1: Extend `native_skills`** with `corporate-expert`, `data-protection-expert`, `employment-expert`, `litigation-expert` (sorted as the list demands) and add a dated note that the extension is the Phase B technical registration — no legal expectation changed.
- [ ] **Step 2: Fix any hardcoded test facts** (count constants) to the new facts, never weakening assertions.
- [ ] **Step 3: Update the README catalog line.**
- [ ] **Step 4: `npm run check` + `npm run eval` green; commit** — `test(golden): extend mvp-catalog for practice experts`.

### Task B5: One discipline golden per practice

**Files:**

- Create: `tests/golden/practice-corporate.yaml`, `practice-litigation.yaml`, `practice-data-protection.yaml`, `practice-employment.yaml`
- Create: fixture records inline in the goldens (synthetic `SourceRecord`s, 2–4 per golden, legal-content-free or clearly synthetic)

**Interfaces:**

- Consumes: contracts from B2, routing from B3.
- Produces: four `kind: pipeline` (or source-selection + pipeline, following the `uc2.yaml` pattern) goldens, each exercising one practice skill end-to-end on synthetic inputs, `review_status: pending_jurist`.

- [ ] **Step 1: Mirror the `uc2.yaml` structure exactly** — read it first; each golden: intake + resolution + synthetic SourceRecords → practice delegation → expected contract output validated against the generated schema, tier and gate expectations included.
- [ ] **Step 2: Include one refusal/uncertainty case per golden** (B4 guardrail evidence): litigation golden asserts no outcome probability appears; data-protection golden asserts EU and national claims are separated; employment golden asserts the local-counsel flag; corporate golden asserts a tax question is refused/flagged.
- [ ] **Step 3: `npm run eval -- --case practice-<discipline>` each; then `npm run check`.** Commit `test(golden): practice-group discipline goldens (pending jurist)`.
- [ ] **Step 4: Maintainer gate GB-3** — jurist approval of the four goldens and the mvp-catalog extension; on approval flip review statuses and remove `<!-- UNREVIEWED -->` markers in a follow-up commit.

### Task B6: Docs and changelog

**Files:**

- Modify: `README.md` (skills/catalog counts, one "practice groups" line under capabilities if warranted), `CHANGELOG.md`, `docs/coverage-matrix.md` (only if `npm run coverage` output changes — it should not; skills are not packs)

- [ ] **Step 1: CHANGELOG Unreleased entry** describing Phase B exactly: four experts, four contracts, additive routing, four goldens; honest about what is not covered (tax/criminal/family excluded; practice output is advisory input to the gates, not a gate bypass).
- [ ] **Step 2: README** — refresh the catalog count line; add the four experts to the skills enumeration if the README lists roles.
- [ ] **Step 3: Full verification and commit** — `npm run lint && npm run check && npm run eval && BCC_RELEASE=1 npm run validate` (release gate green only after GB-2/GB-3 approvals; otherwise it fails closed as designed — record which). Commit `docs: phase B practice groups`.

- [ ] **Step 4: Maintainer gate GB-4** — authorization to push and open the PR `dev` → `main`.
