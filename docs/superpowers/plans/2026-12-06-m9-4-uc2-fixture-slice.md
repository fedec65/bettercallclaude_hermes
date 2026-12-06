# M9.4 UC2 Fixture Slice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Execute the UC2 cross-border contract workflow end to end with recorded official sources, contract-validated role outputs, and a reproducible golden fixture.

**Architecture:** Extend the existing native contract bridge across resolver, research, conflict analysis, civil-law findings, adversarial assessment, gatekeeper, citation verification, and summarization. Store all legal inputs and expected outputs in offline UC2 fixtures. Role skills consume only supplied fixture records; the main-session orchestrator owns all delegation and user clarification.

**Tech Stack:** Python 3.11 `unittest`, Hermes native plugin API, JSON Schema 2020-12, Node 22, YAML for the golden manifest.

## Global Constraints

- No live MCP or legal-source calls during tests or runtime workflow execution.
- Use only recorded excerpts from official Fedlex and EUR-Lex pages already anticipated by the specification.
- Fixture-only legislation/treaty coverage produces tier B, never tier A.
- Coverage tier appears for every jurisdiction; every tier C claim creates a gatekeeper warning.
- `CitationVerification.delivery_allowed` is false for any MISMATCH or UNVERIFIED result. Final delivery requires both gatekeeper and citation approval.
- No legal advice positioning, invented legal facts, invented citations, or invented URLs.
- `tests/golden/uc2.yaml` began as `pending_jurist`; the user reported jurist approval on 2026-12-06, recorded as `approved` with reviewer identity not recorded. Devin and software checks remain required.

## Official Fixture Sources

- `S-LDIP-117`: Swiss PILA/LDIP articles 117(1)–(3), <https://www.fedlex.admin.ch/eli/cc/1988/1776_1776_1776/it>
- `S-ROM-I-4`: Rome I article 4(1)(f), <https://eur-lex.europa.eu/eli/reg/2008/593/oj/eng>
- `S-LUGANO-JURISDICTION`: Lugano 2007 articles 2(1) and 5(1), <https://eur-lex.europa.eu/eli/convention/2007/712/oj>
- `S-LUGANO-ENFORCEMENT`: Lugano 2007 articles 33(1) and 38(1), same official EUR-Lex document.

---

### Task 1: UC2 fixture and golden harness

**Files:**

- Create: `fixtures/uc2/pipeline.json`
- Create: `tests/golden/uc2.yaml`
- Create: `scripts/evaluate.mjs`
- Modify: `package.json`
- Test: `tests/hermes/test_uc2_pipeline.py`

**Interfaces:**

- Consumes: existing `bcc_delegate_contract({contract, goal, context, run_id, agent})`.
- Produces: ordered fixture stages and `npm run eval -- --case uc2`.

- [x] **Step 1: Write the failing fixture-pipeline test**

Load `pipeline.json`, invoke the registered native tool for every stage through the existing Hermes test double, validate each returned payload with its generated schema, and assert the final deliverable contains tier B for CH and FR, a supported conflict result, and both delivery gates enabled.

```python
for stage in fixture['stages']:
    output = run_fixture_stage(stage)
    self.assertEqual(output['contract'], stage['contract'])
self.assertEqual(fixture['deliverable']['jurisdiction_table'][0]['coverage_tier'], 'B')
```

Add a negative fixture mutation with one `UNVERIFIED` citation and assert the harness blocks delivery rather than editing the expected legal result.

- [x] **Step 2: Run the test and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: failure because the UC2 fixture and pipeline test module do not exist.

- [x] **Step 3: Add official recorded source and stage fixtures**

Record exact source excerpts with stable official URLs, retrieval timestamp `2026-12-06`, original excerpt language, and primary-source markers. Use anonymized `PARTY_A` (CH seller) and `PARTY_B` (FR distributor). Include intake, resolution, four sources, conflict analysis, CH/FR findings, adversarial assessment, gatekeeper report, citation verification, and final deliverable.

The legal outcome must remain tied to the excerpts: Rome I article 4(1)(f) points to the distributor's habitual residence; LDIP article 117 uses closest connection and characteristic performance; Lugano supplies defendant-domicile/contract jurisdiction and recognition/application-for-enforcement rules. Uncertain procedure remains flagged for local counsel.

- [x] **Step 4: Implement the golden command**

Add `scripts/evaluate.mjs` and `npm run eval -- --case uc2`. Parse the YAML manifest, require the named fixture, validate structural expectations and delivery gates, and print the recorded review status without treating the initial pending state as a software failure.

- [x] **Step 5: Verify fixture and harness**

Run: `python3 -m unittest discover -s tests/hermes -v && npm run eval -- --case uc2`
Expected: all fixture contracts validate; UC2 reports PASS and the recorded review status.

- [x] **Step 6: Commit the fixture slice**

```bash
git add fixtures/uc2 tests/golden/uc2.yaml tests/hermes/test_uc2_pipeline.py scripts/evaluate.mjs package.json
git commit -m "test(uc2): add fixture pipeline and golden case"
```

### Task 2: Native role skills and SourceRecord delegation

**Files:**

- Create: `skills/intl-legal-researcher/SKILL.md`
- Create: `skills/conflict-of-laws-agent/SKILL.md`
- Create: `skills/civil-law-expert/SKILL.md`
- Create: `skills/adversary/SKILL.md`
- Create: `skills/local-counsel-gatekeeper/SKILL.md`
- Create: `skills/intl-citation-specialist/SKILL.md`
- Create: `skills/intl-summarizer/SKILL.md`
- Modify: `hermes_bcc/contracts.py`
- Modify: `docs/agent-contracts.md`
- Modify: `tests/hermes/test_contracts.py`
- Modify: `tests/hermes/test_registration.py`

**Interfaces:**

- Produces: native skills for every UC2 stage and support for schema-valid non-envelope `SourceRecord` results.
- Consumes: `pipeline.json` fixtures only; no host source tools.

- [x] **Step 1: Write failing role and SourceRecord tests**

Assert all eleven native skills register. Validate each contract-bearing role's single `bcc-contract` example and the researcher's raw `SourceRecord` example against their declared contracts. Verify a schema-valid `SourceRecord` can pass through `parse_delegated_result` without inventing a contract envelope.

```python
result = {'schema_valid': True, 'summary': json.dumps(source_record)}
self.assertEqual(parse_delegated_result(result, 'SourceRecord', run_id, agent), source_record)
```

- [x] **Step 2: Run tests and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: missing role skills and SourceRecord identity failure.

- [x] **Step 3: Implement role boundaries and examples**

Each role prompt states inputs, output contract, procedure, do-not boundaries, fixture-only behavior, and one valid example. Researchers select only supplied records. Conflict agents analyze from each possible forum. Civil-law experts use primary-source claims and tier B. Adversary tests only supported positions. Gatekeeper enforces block/warn rules. Citation specialist verifies claim/source entailment from excerpts. Summarizer refuses delivery when either gate blocks.

Change multi-producer contract examples (`JurisdictionFinding`, `AdversarialAssessment`, `Deliverable`) from a fixed example agent to `string`, regenerate schemas, and keep all consumers synchronized.

- [x] **Step 4: Regenerate and verify GREEN**

Run: `npm run generate:contracts && npm run check`
Expected: all role examples and native registration tests pass.

- [x] **Step 5: Commit role workflows**

```bash
git add skills hermes_bcc/contracts.py docs/agent-contracts.md schemas tests/hermes
git commit -m "feat(uc2): add fixture-driven role skills"
```

### Task 3: Activate the UC2 main-session workflow

**Files:**

- Modify: `skills/intl-orchestrator/SKILL.md`
- Modify: `skills/intl-legal/SKILL.md`
- Modify: `skills/intl-jurisdiction/SKILL.md`
- Modify: `plugin.yaml`
- Modify: `plugin.json`
- Test: `tests/hermes/test_uc2_pipeline.py`

**Interfaces:**

- Consumes: all role skills and `bcc_delegate_contract`.
- Produces: native UC2 routing-to-deliverable sequence with explicit fixture provenance and delivery gates.

- [x] **Step 1: Write failing workflow-policy tests**

Assert the orchestrator names every UC2 stage in dependency order, requires `needs_conflict_analysis`, asks blocking questions in the parent, forbids live tools, checks both delivery gates, and labels fixture-only tier B output. Portable paths remain direct routing-only and do not claim the native end-to-end workflow.

- [x] **Step 2: Run tests and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: the M9.3 boundary text and missing stage policy cause failure.

- [x] **Step 3: Replace the M9.3 native boundary with the M9.4 sequence**

Orchestrator order: intake → resolver → fixture researcher → conflict analysis when required → CH/FR findings → adversary → gatekeeper → citation verification → summarizer. Pass complete prior outputs in each child context and use the named output contract. Stop on `AgentError`, blocking clarification, failed gate, or unavailable fixture. Do not add a final deliverable to the portable reduced path.

Update manifest descriptions to distinguish native fixture-driven UC2 from portable routing-only behavior.

- [x] **Step 4: Verify the activated workflow**

Run: `npm run check && npm run eval -- --case uc2`
Expected: all tests and the UC2 golden harness pass; the final golden records jurist approval.

- [x] **Step 5: Commit activation**

```bash
git add skills plugin.yaml plugin.json tests/hermes
git commit -m "feat(uc2): activate native fixture workflow"
```

### Task 4: Documentation, artifact verification, and review gate

**Files:**

- Modify: `docs/AGENTS.md`
- Modify: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`
- Modify: `CHANGELOG.md`
- Modify: `.claude/session-state.md`

- [x] **Step 1: Align documentation**

Document the fixture-only UC2 sequence, four official sources, tier B rationale, `npm run eval -- --case uc2`, role registration, SourceRecord bridge support, and the recorded jurist-approval gate. Update obsolete M9.4 boundary references.

- [x] **Step 2: Run all software checks**

```bash
npm run check
npm run eval -- --case uc2
npm run build
hermes plugins doctor dist/hermes-native --ci
hermes plugins validate dist/hermes-native --install-deps --json
hermes plugins doctor dist/agent-plugins-v1 --ci
hermes plugins validate dist/agent-plugins-v1 --json
```

Expected: all software checks pass with no live source calls and no plugin warnings.

- [x] **Step 3: Exercise the packaged native workflow**

Run every UC2 fixture stage through `dist/hermes-native` in bootstrapped Hermes with the model call replaced by controlled fixture responses. Verify the final contract, both delivery gates, and all official source IDs. Confirm the portable artifact still contains routing skills but not the native orchestrator.

- [x] **Step 4: Commit documentation and open review**

```bash
git add docs CHANGELOG.md .claude/session-state.md
git commit -m "docs: complete M9.4 UC2 fixture slice"
```

Push `dev`, open a PR into `main`, and wait for Devin. Address software findings normally. Do not merge until Devin is clean and a human jurist has approved the UC2 golden legal outcome.
