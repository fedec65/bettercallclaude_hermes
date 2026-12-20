# Agent contracts — BetterCallClaude International

| Field | Value |
|---|---|
| Document | `docs/agent-contracts.md` |
| Version | 0.1 (draft) |
| Related | `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` |
| Schema dialect | JSON Schema 2020-12 |

This document defines **what agents pass to each other**. Every agent output that another agent or the orchestrator consumes MUST validate against one of these contracts. Machine-readable copies live in `schemas/*.schema.json` and are generated from this file with `npm run generate:contracts`; `npm run validate` checks that they are in sync.

## 0. Conventions

### 0.1 How an agent returns a contract

An agent returns human-readable prose for the user **and** exactly one machine block, fenced as:

````text
```json bcc-contract
{ "contract": "JurisdictionResolution", "version": "0.1", ... }
```
````

- The orchestrator parses only the `bcc-contract` block. Prose is never parsed.
- If an agent cannot produce a valid contract, it returns an `AgentError` (§11) instead — never a partial or invented one.
- Unknown fields are allowed but ignored; missing required fields are an error.

Hermes delegation is the exception to the fenced representation: when `delegate_task` receives `output_schema`, its final response MUST be only the raw JSON object, without prose or a code fence. The native `bcc_delegate_contract` tool combines the requested schema with `AgentError`, forces `background: false` through Hermes's public Python delegation API, and resolves the active parent from the current turn. It accepts a result only when `schema_valid` is `true` and its contract identity is the requested one or `AgentError`; the non-envelope `SourceRecord` is accepted by schema identity without adding a fabricated `contract` field. A schema-valid `AgentError` preserves its original code and recovery guidance. Otherwise the tool returns a new `AgentError` with code `contract_unfulfillable`; it never extracts a contract from an invalid summary. Direct, non-delegated agent responses continue to use exactly one `bcc-contract` block.

### 0.2 Shared types

```json
{
  "$defs": {
    "JurisdictionCode": {
      "type": "string",
      "description": "ISO 3166-1 alpha-2 lowercase, optional sub-state suffix, or a supranational code.",
      "pattern": "^([a-z]{2}(-[a-z0-9]{1,3})?|eu|intl)$",
      "examples": ["ch", "de", "us-de", "us-ny", "de-by", "ae-ad", "eu", "intl"]
    },
    "LegalFamily": {
      "enum": ["common_law", "civil_law", "mixed", "islamic_influenced", "eu_supranational", "public_international"]
    },
    "CoverageTier": {
      "enum": ["A", "B", "C"],
      "description": "A = primary sources retrieved and verified; B = partial (legislation only, metadata only, or secondary sources); C = general principles only, no primary source retrieved."
    },
    "Confidence": { "type": "number", "minimum": 0, "maximum": 1 },
    "LanguageCode": { "type": "string", "pattern": "^[a-z]{2}$" },
    "IsoDate": { "type": "string", "format": "date" },
    "SourceRef": {
      "type": "string",
      "description": "Id of a SourceRecord in the same run (see §4)."
    },
    "FactRef": {
      "type": "string",
      "pattern": "^F[1-9][0-9]*$"
    },
    "DocumentRef": {
      "type": "string",
      "pattern": "^D[1-9][0-9]*$"
    }
  }
}
```

### 0.3 Run envelope

Every contract carries the same header:

```json
{
  "contract": "<ContractName>",
  "version": "0.1",
  "run_id": "2026-12-06-alfa-beta-distribution",
  "agent": "jurisdiction-resolver",
  "created_at": "2026-12-06T14:30:00Z"
}
```

`run_id` matches the output folder `bcc-output/<run_id>/`.

---

## 1. `MatterIntake` — orchestrator → all

Produced by `intl-orchestrator` from the user request. Contains the anonymised matter; client identifiers are replaced by placeholders before this contract is created (privacy hook). `adverse_parties` records the opposing side as anonymised placeholders (real names live only in the local matter file, see Phase C); `conflict_check` is filled by the native conflict check (`bcc_matter_store`) and is `null` until the check has run.

```json
{
  "contract": "MatterIntake",
  "version": "0.1",
  "run_id": "string",
  "agent": "intl-orchestrator",
  "created_at": "date-time",
  "user_language": "LanguageCode",
  "user_jurisdiction": "JurisdictionCode | null",
  "privacy_mode": "strict | balanced | cloud",
  "intent": "research | conflict | compare | draft | adversarial | cite | horizon | coverage",
  "complexity": "integer 1-10",
  "question": "string — the legal question, anonymised",
  "facts": [
    { "id": "FactRef", "text": "string", "date": "IsoDate | null", "status": "undisputed | alleged | unknown" }
  ],
  "parties": [
    { "placeholder": "PARTY_A", "type": "natural_person | company | state | other", "seat_or_residence": "JurisdictionCode | null" }
  ],
  "adverse_parties": [
    { "placeholder": "ADVERSARY_A", "type": "natural_person | company | state | other", "seat_or_residence": "JurisdictionCode | null" }
  ],
  "conflict_check": "clear | potential_conflict | confirmed_conflict | null",
  "documents": [
    { "id": "DocumentRef", "type": "contract | judgment | correspondence | other", "governing_law_clause": "string | null", "forum_clause": "string | null" }
  ],
  "user_constraints": ["string"]
}
```

Required: envelope, `user_language`, `privacy_mode`, `intent`, `question`, `adverse_parties`, `conflict_check`.

---

## 2. `JurisdictionResolution` — jurisdiction-resolver → orchestrator

```json
{
  "contract": "JurisdictionResolution",
  "version": "0.1",
  "run_id": "string",
  "agent": "jurisdiction-resolver",
  "created_at": "date-time",
  "jurisdictions": [
    {
      "code": "JurisdictionCode",
      "legal_family": "LegalFamily",
      "roles": ["applicable_law_candidate", "forum_candidate", "enforcement", "regulatory", "comparison"],
      "connecting_factors": [
        { "factor": "seat | residence | place_of_performance | place_of_harm | situs | choice_of_law_clause | choice_of_forum_clause | nationality | market_targeted | other", "fact_ref": "FactRef | DocumentRef", "note": "string" }
      ],
      "coverage_tier_expected": "CoverageTier",
      "pack": { "id": "ch", "level": "deep | light | base | none" },
      "mcp_sources": ["fedlex-sparql", "bge-search", "entscheidsuche", "onlinekommentar"]
    }
  ],
  "supranational_frameworks": [
    { "code": "eu | intl", "instrument": "string", "relevance": "string" }
  ],
  "cross_border": true,
  "needs_conflict_analysis": true,
  "missing_information": [
    { "question": "string", "why_it_matters": "string", "blocking": false }
  ],
  "confidence": "Confidence"
}
```

Rules:

- `coverage_tier_expected` is a forecast from pack level + available sources. The final tier is set by the researcher (§5).
- If any `missing_information[].blocking` is `true`, the orchestrator asks the user before continuing.
- `needs_conflict_analysis` is `true` whenever more than one jurisdiction has role `applicable_law_candidate` or `forum_candidate`.
- `mcp_sources` lists packaged source ids from the registry `mcp/sources.json` (the server names in `mcp.json`). The generated schema enumerates them, so a candidate source is never a forecast source; after changing the packaged set, run `npm run generate:contracts`.

---

## 3. `ConflictOfLawsAnalysis` — conflict-of-laws-agent → orchestrator

```json
{
  "contract": "ConflictOfLawsAnalysis",
  "version": "0.1",
  "run_id": "string",
  "agent": "conflict-of-laws-agent",
  "created_at": "date-time",
  "forum_analysis": [
    {
      "forum": "JurisdictionCode",
      "basis": "string — e.g. 'Lugano Convention art. 5(1)(b)'",
      "instrument_source": "SourceRef",
      "jurisdiction_available": "yes | no | uncertain",
      "reasoning": "string"
    }
  ],
  "applicable_law": [
    {
      "issue": "string — e.g. 'contractual obligations', 'tort', 'capacity'",
      "seen_from_forum": "JurisdictionCode",
      "conflict_rule": "string — e.g. 'Rome I art. 4(1)(f)'",
      "conflict_rule_source": "SourceRef",
      "result": "JurisdictionCode | 'uncertain'",
      "mandatory_rules_overriding": [ { "code": "JurisdictionCode", "rule": "string", "source": "SourceRef" } ],
      "reasoning": "string"
    }
  ],
  "recognition_and_enforcement": [
    {
      "from": "JurisdictionCode",
      "to": "JurisdictionCode",
      "decision_type": "judgment | arbitral_award | settlement",
      "instrument": "string — e.g. 'New York Convention 1958'",
      "instrument_source": "SourceRef",
      "assessment": "likely | possible | unlikely | uncertain",
      "obstacles": ["string"]
    }
  ],
  "renvoi_or_divergence": "string | null",
  "confidence": "Confidence",
  "sources": ["SourceRef"]
}
```

Rules:

- Applicable law is always analysed **from the perspective of each possible forum** (`seen_from_forum`), because different forums may apply different conflict rules.
- Every `conflict_rule` must reference a retrieved source; otherwise `result` is `"uncertain"` and the gatekeeper is triggered.

---

## 4. `SourceRecord` — any MCP wrapper / researcher → all

Normalised representation of a retrieved source. All MCP wrappers in `mcp/` return this shape.

```json
{
  "id": "S-lawstronaut-123456",
  "jurisdiction": "JurisdictionCode",
  "type": "legislation | case_law | regulation | guidance | treaty | gazette | commentary | secondary",
  "title": "string",
  "citation": "string — formatted per the country pack",
  "issuing_authority": "string | null",
  "date": "IsoDate | null",
  "in_force": "yes | no | partially | unknown",
  "language": "LanguageCode",
  "official_url": "string (uri) | null",
  "retrieved_via": "lawstronaut | courtlistener | openlaw | swiss-caselaw | ... ",
  "retrieved_at": "date-time",
  "source_document_id": "string — always string, even if upstream returns an integer",
  "excerpt": "string — the passage relied on, original language, max ~1,500 chars",
  "excerpt_locator": "string — article, paragraph, Erwägung, page",
  "licence": "string | null",
  "is_primary": true
}
```

Rules:

- `official_url` must be a stable public URL. Never store presigned/expiring URLs (e.g. Lawstronaut presigned links, valid 1 h) in this field.
- `excerpt` is what the claim relies on; citation verification checks claims against it.

---

## 5. `JurisdictionFinding` — family experts / researcher → drafter, analysts

One per jurisdiction per issue.

```json
{
  "contract": "JurisdictionFinding",
  "version": "0.1",
  "run_id": "string",
  "agent": "string",
  "created_at": "date-time",
  "jurisdiction": "JurisdictionCode",
  "issue": "string",
  "coverage_tier": "CoverageTier",
  "tier_reason": "string — why this tier (e.g. 'statute retrieved, no case law found')",
  "conclusion": "string",
  "claims": [
    {
      "id": "C1",
      "text": "string — one checkable legal proposition",
      "sources": ["SourceRef"],
      "basis": "primary_source | secondary_source | legal_family_principle"
    }
  ],
  "open_points": ["string"],
  "confidence": "Confidence"
}
```

Rules:

- `coverage_tier` = `A` only if every claim has `basis: primary_source`.
- A claim with `basis: legal_family_principle` forces tier `C` for that claim and must be flagged by the gatekeeper.
- No claim without at least one source, except `legal_family_principle` claims.

---

## 6. `AdversarialAssessment` — advocate / adversary / judicial-analyst → orchestrator

```json
{
  "contract": "AdversarialAssessment",
  "version": "0.1",
  "run_id": "string",
  "agent": "string",
  "created_at": "date-time",
  "position_tested": "string",
  "jurisdiction": "JurisdictionCode",
  "reasoning_style": "LegalFamily",
  "arguments_for": [ { "text": "string", "strength": "Confidence", "sources": ["SourceRef"] } ],
  "arguments_against": [ { "text": "string", "strength": "Confidence", "sources": ["SourceRef"] } ],
  "synthesis": "string",
  "success_probability": { "estimate": "Confidence", "range": ["Confidence", "Confidence"], "basis": "string" }
}
```

`reasoning_style` adapts the synthesis structure (e.g. Erwägungen for civil law, ratio/obiter for common law).

---

## 7. `GatekeeperReport` — local-counsel-gatekeeper → orchestrator

```json
{
  "contract": "GatekeeperReport",
  "version": "0.1",
  "run_id": "string",
  "agent": "local-counsel-gatekeeper",
  "created_at": "date-time",
  "flags": [
    {
      "id": "G1",
      "jurisdiction": "JurisdictionCode",
      "claim_ref": "C3",
      "severity": "info | warn | block",
      "reason": "tier_c_claim | unsourced_claim | procedural_local_rule | regulated_activity | upl_risk | outdated_source | religious_vs_state_law",
      "message_for_user": "string — in user_language",
      "recommended_action": "string — e.g. 'Verify limitation period with French counsel before filing'"
    }
  ],
  "delivery_allowed": true
}
```

Rules:

- `delivery_allowed` is `false` if any flag has severity `block`.
- Every tier C claim produces at least a `warn` flag.

---

## 8. `CitationVerification` — citation-content-verify → orchestrator

```json
{
  "contract": "CitationVerification",
  "version": "0.1",
  "run_id": "string",
  "agent": "intl-citation-specialist",
  "created_at": "date-time",
  "results": [
    {
      "claim_ref": "C1",
      "source_ref": "SourceRef",
      "citation_as_written": "string",
      "citation_normalised": "string",
      "exists": "yes | no | unknown",
      "status": "MATCH | PARTIAL | MISMATCH | UNVERIFIED",
      "note": "string",
      "section": "string | null"
    }
  ],
  "summary": { "match": 0, "partial": 0, "mismatch": 0, "unverified": 0 },
  "delivery_allowed": true
}
```

A result may carry `section`: the `heading` of the `Deliverable` section it verifies. Section-scoped results are required for every `{{source:...}}` assertion in a document section (see §9 and the delivery guard); results without `section` are envelope-level and unchanged.

`delivery_allowed` is `false` if `mismatch + unverified > 0`.

---

## 9. `Deliverable` — orchestrator / summarizer → user

```json
{
  "contract": "Deliverable",
  "version": "0.1",
  "run_id": "string",
  "agent": "string",
  "created_at": "date-time",
  "user_language": "LanguageCode",
  "artifact_type": "memo | legal_opinion | nda_skeleton | governing_law_clause",
  "summary": "string — 3 to 5 lines",
  "jurisdiction_table": [
    { "code": "JurisdictionCode", "roles": ["string"], "coverage_tier": "CoverageTier", "key_sources": ["SourceRef"] }
  ],
  "sections": [ { "heading": "string", "body_markdown": "string" } ],
  "conflict_of_laws": "ConflictOfLawsAnalysis | null",
  "risks_and_gaps": ["string"],
  "gatekeeper_flags": ["G1"],
  "sources": ["SourceRecord"],
  "disclaimers": ["string — deduplicated, adapted to user_jurisdiction and jurisdictions covered"],
  "files": [ { "path": "bcc-output/<run_id>/memo.md", "type": "md | docx | html" } ],
  "open_placeholders": ["string — UPPER_SNAKE tokens such as CLIENT_NAME; every [TOKEN] in a section body must be listed here"]
}
```

`open_placeholders` is required (empty list allowed) and `artifact_type` identifies the instrument template used. Documents are drafted from validated content only; every legal assertion in a section cites its source inline as `{{source:<SourceRecord id>}}` and every remaining `[PLACEHOLDER]` is a declared open placeholder — the delivery guard enforces both deterministically.

Delivery precondition: `GatekeeperReport.delivery_allowed && CitationVerification.delivery_allowed`. Otherwise the orchestrator fixes, discloses or escalates (spec §11).

---

## 10. `CountryPackManifest` — frontmatter of `packs/<code>/SKILL.md`

```yaml
---
name: pack-de
description: Germany country pack. Load when the jurisdiction resolver selects "de" or a German Land.
metadata:
  bcc:
    jurisdiction: de
    sub_jurisdictions: [de-by, de-bw, de-nw]
    legal_family: civil_law
    level: light                 # deep | light | base
    default_tier: B
    languages: [de]
    mcp_sources: [lawstronaut]
    lawstronaut_portals: ["<exact portal name>"]   # exact names, from list-portals
    privilege_profile: de
    reviewed_by: "<jurist name>"
    verified: 2026-12-06
---
```

`npm run coverage` builds `docs/coverage-matrix.md` from these fields.

---

## 11. `PrivacyProfile` — `hooks/profiles/<code>.yaml`

```yaml
code: de
legal_basis:
  - "§ 203 StGB"
  - "§ 43a Abs. 2 BRAO"
in_house_privilege: limited        # full | limited | none
detection_terms: [Mandant, Mandantengeheimnis, vertraulich, Anwaltsschreiben]
min_mode: balanced                 # minimum privacy mode when this jurisdiction is involved
```

Effective mode for a run = the most restrictive of the user setting and every involved jurisdiction's `min_mode`.

> Legal bases in profiles must be verified by a jurist before release (see AGENTS.md §6.4).

---

## 12. `AgentError` — any agent → orchestrator

```json
{
  "contract": "AgentError",
  "version": "0.1",
  "run_id": "string",
  "agent": "string",
  "created_at": "date-time",
  "code": "missing_input | source_unavailable | out_of_scope | privacy_blocked | conflict_blocked | matter_unavailable | contract_unfulfillable",
  "message": "string",
  "recoverable": true,
  "suggested_next_step": "string"
}
```

The orchestrator never fabricates a replacement contract after an `AgentError`; it retries, degrades the coverage tier, or asks the user.

---

## 13. `CorporateAnalysis` — corporate-expert → orchestrator

```json
{
  "contract": "CorporateAnalysis",
  "version": "0.1",
  "run_id": "string",
  "agent": "corporate-expert",
  "created_at": "date-time",
  "entity_and_form": [
    {
      "jurisdiction": "JurisdictionCode",
      "form": "string — e.g. 'S.à r.l.', 'Srl', 'GmbH'",
      "capital": "string — e.g. minimum share capital and payment rules, or 'uncertain'",
      "governance": ["string — e.g. mandatory bodies, registration duties"],
      "source": "SourceRef"
    }
  ],
  "transactions": [
    {
      "step": "string — e.g. 'signing', 'closing', 'registration'",
      "requirement": "string",
      "source": "SourceRef"
    }
  ],
  "regulatory_filings": [
    {
      "filing": "string",
      "authority": "string",
      "deadline": "string | 'uncertain'",
      "source": "SourceRef"
    }
  ],
  "open_issues": ["string"],
  "confidence": "Confidence",
  "sources": ["SourceRef"]
}
```

Rules:

- Every entry must reference a retrieved source; otherwise the field value is `"uncertain"` and the gap is flagged in `open_issues`.
- Tax treatment, securities regulation and investment advice are out of scope: a question that is substantially tax or securities is returned as an `open_issue` with a `local_counsel_flag`, not analysed.

---

## 14. `LitigationAssessment` — litigation-expert → orchestrator

```json
{
  "contract": "LitigationAssessment",
  "version": "0.1",
  "run_id": "string",
  "agent": "litigation-expert",
  "created_at": "date-time",
  "claims_and_defences": [
    {
      "issue": "string",
      "claims": ["string — sourced from retrieved records only"],
      "defences": ["string — sourced from retrieved records only"],
      "source": "SourceRef"
    }
  ],
  "procedure_and_forum": [
    {
      "forum": "JurisdictionCode",
      "court_or_tier": "string — e.g. 'district court (first instance)'",
      "key_stages": ["string — e.g. 'summons', 'defence', 'hearing'"],
      "source": "SourceRef"
    }
  ],
  "evidence_and_burden": [
    {
      "issue": "string",
      "burden": "string | 'uncertain'",
      "key_evidence": ["string"],
      "source": "SourceRef"
    }
  ],
  "risk_factors": ["string — qualitative only; never an outcome prediction"],
  "open_issues": ["string — e.g. settlement considerations recorded as open issues, not advice"],
  "confidence": "Confidence",
  "sources": ["SourceRef"]
}
```

Rules:

- No win probability, outcome prediction, or recommendation to file or settle. `risk_factors` are qualitative only.
- Filing decisions and strategy belong to the supervising lawyer; the contract records sourced legal material, not tactical advice.

---

## 15. `DataProtectionAssessment` — data-protection-expert → orchestrator

```json
{
  "contract": "DataProtectionAssessment",
  "version": "0.1",
  "run_id": "string",
  "agent": "data-protection-expert",
  "created_at": "date-time",
  "roles_and_responsibilities": [
    {
      "party": "string",
      "role": "controller | processor | joint_controller | uncertain",
      "basis": "string",
      "level": "eu | national | coe",
      "source": "SourceRef"
    }
  ],
  "lawful_bases": [
    {
      "processing": "string",
      "basis": "string — e.g. 'GDPR art. 6(1)(b)'",
      "level": "eu | national | coe",
      "source": "SourceRef"
    }
  ],
  "data_subjects_rights": [
    {
      "right": "string",
      "conditions": "string",
      "level": "eu | national | coe",
      "source": "SourceRef"
    }
  ],
  "transfers": [
    {
      "transfer": "string — e.g. 'CH → third country'",
      "mechanism": "string | 'uncertain'",
      "level": "eu | national | coe",
      "source": "SourceRef"
    }
  ],
  "breach_and_enforcement": [
    {
      "topic": "string — e.g. 'breach notification deadline'",
      "rule": "string",
      "level": "eu | national | coe",
      "source": "SourceRef"
    }
  ],
  "open_issues": ["string"],
  "confidence": "Confidence",
  "sources": ["SourceRef"]
}
```

Rules:

- Every entry carries a `level` of `eu`, `national` or `coe` (Council of Europe — the CEDU is not an EU institution and its case law is never labelled `eu`). Levels are never merged into one claim. Where only one level is retrieved, the others are reported as an `open_issue`. Role determinations carry the same `level`.
- Security assessments and technical measures are out of scope (not legal analysis).

---

## 16. `EmploymentAnalysis` — employment-expert → orchestrator

```json
{
  "contract": "EmploymentAnalysis",
  "version": "0.1",
  "run_id": "string",
  "agent": "employment-expert",
  "created_at": "date-time",
  "employment_relationship": [
    {
      "jurisdiction": "JurisdictionCode",
      "contract_types": ["string"],
      "probation": "string | 'uncertain'",
      "source": "SourceRef"
    }
  ],
  "terms_and_conditions": [
    {
      "topic": "string — e.g. 'working time', 'minimum leave'",
      "rule": "string",
      "local_counsel_flag": "yes | no",
      "source": "SourceRef"
    }
  ],
  "termination": [
    {
      "aspect": "string — e.g. 'notice period', 'unfair dismissal protection'",
      "rule": "string",
      "local_counsel_flag": "yes | no",
      "source": "SourceRef"
    }
  ],
  "collective_aspects": [
    {
      "aspect": "string — e.g. 'works council consultation'",
      "rule": "string | 'uncertain'",
      "source": "SourceRef"
    }
  ],
  "open_issues": ["string"],
  "confidence": "Confidence",
  "sources": ["SourceRef"]
}
```

Rules:

- Anything beyond general principles carries `local_counsel_flag: "yes"`; the gatekeeper renders it as a "consultare avvocato locale" warning.
- Individual litigation strategy and negotiation tactics are out of scope.

---

## 17. Flow summary

```text
MatterIntake
  → JurisdictionResolution
      → [ConflictOfLawsAnalysis]           if needs_conflict_analysis
      → JurisdictionFinding × n             (with SourceRecord[])
      → [AdversarialAssessment]             if intent = adversarial or complexity ≥ 7
  → GatekeeperReport + CitationVerification
  → Deliverable
```

## 18. Versioning

- Contract changes bump `version` (minor for additive fields, major for removals or meaning changes).
- A change to any contract must update: this file, `schemas/`, every producing and consuming agent prompt, and the golden tests — in the same pull request.
