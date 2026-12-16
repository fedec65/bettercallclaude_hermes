# Phase D — Document pipeline: design spec

> Status: APPROVED by maintainer (2026-12-16). Decisions D-1..D-4 taken interactively; architecture approach A (extend in place). Implementation plan follows in `docs/superpowers/plans/`.

## Context

Phase A (coverage), B (practice groups) and C (firm functions) are merged and released (v0.1.9). The roadmap (`docs/superpowers/plans/2026-12-15-fase-3-law-firm-roadmap.md`, "Phase D — Document pipeline") defines the final phase: real work products — contracts, opinions, memoranda — generated only from validated content.

Today: `/intl-draft` loads `intl-legal-drafter`, which drafts a `Deliverable` from validated inputs only. The `Deliverable` contract already has `sections: [{heading, body_markdown}]` and a declarative `files` field. Citation verification works on `claim_ref` at envelope level; the delivery guard blocks on MISMATCH/UNVERIFIED but does not know about document sections. Nothing cross-checks drafting placeholders.

## Decisions

- **D-1 — Template scope:** all four artifact types from the roadmap: governing-law clause, NDA skeleton, legal opinion, memo.
- **D-2 — Section verification:** extend the existing `CitationVerification` contract with an optional `section` field on results; no new contract.
- **D-3 — Placeholder cross-check:** deterministic gate in the delivery guard (no LLM). Convention-based placeholder families, see below.
- **D-4 — File materialization:** none this phase. Documents live in `Deliverable.sections`; `files` stays declarative. Writing work products to disk would open a second sensitive-data path (permissions, retention) next to the Phase C matter files; revisited when an export need is concrete.
- **D-5 — Delivery semantics (default, confirmed):** a verification failure in any section blocks the whole document (fail-closed, per contract §9). "Section-by-section" is the unit of verification and the granularity of error messages, not partial release.
- **D-6 — `open_placeholders` required (default, confirmed):** new required key in `Deliverable`; existing payloads (UC2 + 4 practice fixtures) are updated mechanically with `"open_placeholders": []`. Golden expected outcomes are NOT touched.

## Design (approach A — extend in place)

### 1. Template library

`skills/intl-legal-drafter/templates/` with four Markdown files: `memo.md`, `legal-opinion.md`, `nda-skeleton.md`, `governing-law-clause.md`.

- Templates contain **structure only**: headings, drafting guidance comments, and placeholders. No legal facts, no jurisdiction content, no clause text (roadmap checklist: facts come from retrieved records).
- Two placeholder families, enforced by the gate:
  - `{{source:<SourceRef>}}` — a legal assertion. `<SourceRef>` must resolve to a source listed in `Deliverable.sources`. Used inline in section bodies where a legal statement is made.
  - `[PLACEHOLDER_MAIUSCOLO]` — a party, date, amount, or other factual element the drafter must never invent. Every such token in a section body must be declared in `Deliverable.open_placeholders`.
- `/intl-draft` asks which instrument is needed and loads the matching template; `intl-legal-drafter` drafts from validated supplied content only (unchanged role boundary).

### 2. Contract extensions

- `Deliverable` (docs/agent-contracts.md §9):
  - `artifact_type`: optional enum `memo | legal_opinion | nda_skeleton | governing_law_clause`.
  - `open_placeholders`: required `["string"]`, empty list allowed.
- `CitationVerification` (§8): result entries gain optional `section` (the `heading` of the deliverable section the result verifies).
- Regenerate schemas with `npm run generate:contracts`. The generator makes every example property required; adding `open_placeholders` to the example therefore makes it required automatically (no allow-list entry needed — that trap exists only for MatterIntake's optional keys). Verify the generated diff and required arrays.

### 3. Delivery guard checks (`hermes_bcc/delivery.py`)

All deterministic, no LLM:

- **Placeholder lint** on every `sections[].body_markdown`:
  - every `{{source:X}}` must resolve to a `SourceRef` present in `deliverable.sources` (match against `source_ref`/`id` of the source records as represented in the fixture contract);
  - every `[PLACEHOLDER]` token must appear in `deliverable.open_placeholders`;
  - violations are gate errors.
- **Section citation coverage**: every `{{source:X}}` occurrence in a section requires a `CitationVerification` result with matching `source_ref` **and** `section` equal to that section's `heading`. Sections without `{{source:}}` tokens require no citation results (pure factual/client content is allowed, placeholders permitting).
- A MISMATCH/UNVERIFIED result, a missing result, or a placeholder violation blocks delivery; every such error names the section. Whole-document delivery remains fail-closed (D-5).
- Existing checks (envelope schema, jurisdiction table, gatekeeper, citation summary, practice claim pairs, matter gates) are unchanged.

### 4. Golden and docs

- New evaluator kind `document-pipeline` in `scripts/evaluate.mjs` (Python inline harness, temp state, same pattern as `firm-gate`).
- New synthetic fixture `fixtures/document-memo/pipeline.json`: built from the UC2 stage payloads plus a multi-section document with `{{source:}}` assertions; two delivery runs — one with one section's citation result MISMATCH (blocked, error names the section), one fully verified (passes). Sources are fixture-only (S-FIX); a placeholder `[PARTY_A]` exercised through `open_placeholders`; one negative placeholder case (undeclared token → block) covered in unit tests, not in the golden.
- New golden `tests/golden/document-memo.yaml`, `review_status: pending_jurist` until maintainer approval (gate GD-1).
- Docs: spec §6 (drafter/template library) and §11 note (section-scoped verification), README, CHANGELOG. Refresh `docs/model-benchmark.md` if the drafter pipeline affects its numbers (roadmap flags this risk).

## Testing

- Unit: delivery guard — placeholder lint (unresolved source, undeclared placeholder, empty-section pass-through), section coverage (missing result for a section, result with wrong `section`, MISMATCH blocking with section name in error), backward compatibility for documents with no `{{source:}}` tokens and no result `section` (UC2 path unchanged).
- Contracts: generated schema drift test, required-key assertions.
- Evaluator: `document-pipeline` golden runs blocked + approved scenarios.
- Definition of done per docs/AGENTS.md §7, including `npm run check` green and CHANGELOG entry.

## Risks / non-goals

- Long documents stress models: benchmark refresh task included; if the harness shows degradation, document length limits are documented in the drafter skill rather than silently exceeded.
- `docx`/`html` export, file materialization, and contract-drafting negotiation flows are out of scope (D-4 and roadmap).
- Templates in English only; `legal-translator` already covers user-language output downstream.
