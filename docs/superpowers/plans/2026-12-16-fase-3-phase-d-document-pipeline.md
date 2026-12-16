# Phase D — Document pipeline implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** real work products (memo, legal opinion, NDA skeleton, governing-law clause) drafted only from validated content, with deterministic per-section citation verification and placeholder linting in the delivery guard.

**Architecture:** extend in place (design spec `docs/superpowers/specs/2026-12-16-phase-d-document-pipeline-design.md`, approved 2026-12-16). `CitationVerification` results gain an optional `section`; `Deliverable` gains required `open_placeholders` and `artifact_type`; `hermes_bcc/delivery.py` gains two deterministic checks (placeholder lint, section citation coverage); the drafter skill gains a 4-template library; the evaluator gains a `document-pipeline` golden kind.

**Tech Stack:** Markdown skills/templates, Python adapter (`hermes_bcc/delivery.py`), JSON Schema contracts generated from `docs/agent-contracts.md`, Node evaluator (`scripts/evaluate.mjs`), unittest/node --test.

## Global Constraints

- Design spec decisions D-1..D-6 are fixed; do not re-litigate them in tasks.
- New goldens start `review_status: pending_jurist` (gate GD-1, maintainer approval). **Never edit expected outcomes in a golden to make a test pass.**
- Templates contain structure only — no legal facts, no clause text, no jurisdiction content (facts come from retrieved records).
- `npm run check` must be green at the end of every task. No push without explicit maintainer authorization.
- Code, comments, commit messages: English. Conventional Commits (`feat(delivery): ...`, `docs(phase-d): ...`).
- Schemas are GENERATED: never edit `schemas/*.schema.json` by hand; run `npm run generate:contracts`.
- `npm run release:check` is expected to fail closed while the new golden is `pending_jurist` — that is by design, not a bug (same as Phase C gate GC-2).
- Source placeholder identity: `{{source:X}}` matches SourceRecord `id` (e.g. `S-ROM-I-4`); factual placeholders are `[UPPER_SNAKE]` and must be declared in `Deliverable.open_placeholders` (declared without brackets).

---

### Task 1: Contract extensions + schema regeneration + payload updates

**Files:**

- Modify: `docs/agent-contracts.md` (§8 CitationVerification example ~line 354, §9 Deliverable example ~line 375)
- Modify: `scripts/lib/contracts.mjs:137-141` (after the MatterIntake required filter)
- Test: `tests/scripts/contracts.test.mjs:29-45` (extend `generateContractSchemas builds all documented JSON contracts`)
- Modify (mechanical payload updates): `fixtures/uc2/pipeline.json`, `fixtures/practice-corporate/pipeline.json`, `fixtures/practice-data-protection/pipeline.json`, `fixtures/practice-employment/pipeline.json`, `fixtures/practice-litigation/pipeline.json` (deliverable stage only)
- Modify: `skills/intl-legal-drafter/SKILL.md` (example JSON)

**Interfaces:**

- Produces: `Deliverable` schema with required keys `artifact_type` (enum via union string) and `open_placeholders` (array of strings); `CitationVerification` result items with `section` present in properties but NOT in `required` (existing envelope-level results without `section` stay valid).

- [ ] **Step 1: Write the failing schema assertions**

In `tests/scripts/contracts.test.mjs`, inside the existing test `generateContractSchemas builds all documented JSON contracts`, after the MatterIntake assertions (the `assert.deepEqual(... ['adverse_parties', 'conflict_check'])` block) add:

```js
  const citation = schemas.get('CitationVerification');
  assert.ok(
    !citation.properties.results.items.required.includes('section'),
    'section must stay optional on citation results',
  );
  assert.deepEqual(citation.properties.results.items.properties.section, {
    anyOf: [{ type: 'string' }, { type: 'null' }],
  });
  assert.ok(deliverable.required.includes('artifact_type'));
  assert.ok(deliverable.required.includes('open_placeholders'));
  assert.equal(deliverable.properties.open_places?.type, undefined);
  assert.equal(deliverable.properties.open_placeholders.type, 'array');
  assert.equal(deliverable.properties.open_placeholders.items.type, 'string');
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `node --test tests/scripts/contracts.test.mjs`
Expected: FAIL — `section must stay optional on citation results` (section is not yet in the schema at all, so `required` does not include it but `properties.section` is undefined and the first assert on `properties.section` deepEqual fails).

- [ ] **Step 3: Edit the contract document examples**

In `docs/agent-contracts.md` §8, inside the CitationVerification `results` example entry, change:

```json
      "status": "MATCH | PARTIAL | MISMATCH | UNVERIFIED",
      "note": "string"
```

to:

```json
      "status": "MATCH | PARTIAL | MISMATCH | UNVERIFIED",
      "note": "string",
      "section": "string | null"
```

Add a prose line right after the §8 json block (before the `` `delivery_allowed` is `false`... `` line):

```markdown
A result may carry `section`: the `heading` of the `Deliverable` section it verifies. Section-scoped results are required for every `{{source:...}}` assertion in a document section (see §9 and the delivery guard); results without `section` are envelope-level and unchanged.
```

In `docs/agent-contracts.md` §9, change:

```json
  "user_language": "LanguageCode",
  "summary": "string — 3 to 5 lines",
```

to:

```json
  "user_language": "LanguageCode",
  "artifact_type": "memo | legal_opinion | nda_skeleton | governing_law_clause",
  "summary": "string — 3 to 5 lines",
```

and change:

```json
  "disclaimers": ["string — deduplicated, adapted to user_jurisdiction and jurisdictions covered"],
  "files": [ { "path": "bcc-output/<run_id>/memo.md", "type": "md | docx | html" } ]
```

to:

```json
  "disclaimers": ["string — deduplicated, adapted to user_jurisdiction and jurisdictions covered"],
  "files": [ { "path": "bcc-output/<run_id>/memo.md", "type": "md | docx | html" } ],
  "open_placeholders": ["string — UPPER_SNAKE tokens such as CLIENT_NAME; every [TOKEN] in a section body must be listed here"]
```

Add a prose line after the §9 json block:

```markdown
`open_placeholders` is required (empty list allowed) and `artifact_type` identifies the instrument template used. Documents are drafted from validated content only; every legal assertion in a section cites its source inline as `{{source:<SourceRecord id>}}` and every remaining `[PLACEHOLDER]` is a declared open placeholder — the delivery guard enforces both deterministically.
```

- [ ] **Step 4: Keep `section` optional in the generator**

In `scripts/lib/contracts.mjs`, after the existing block:

```js
    if (name === 'MatterIntake') {
      schema.required = schema.required.filter((key) => matterIntakeRequired.has(key));
    }
```

add:

```js
    if (name === 'CitationVerification') {
      // Result-level "section" stays optional: envelope-level results without
      // a section remain valid for documents with no section-scoped assertions.
      const results = schema.properties.results.items;
      results.required = results.required.filter((key) => key !== 'section');
    }
```

- [ ] **Step 5: Regenerate schemas and run the contract tests**

Run: `npm run generate:contracts && node --test tests/scripts/contracts.test.mjs`
Expected: PASS (all subtests). `git diff schemas/` shows changes only in `citation-verification.schema.json` (adds `section` property) and `deliverable.schema.json` (adds `artifact_type`, `open_placeholders`).

- [ ] **Step 6: Update the five fixture Deliverable payloads mechanically**

Run:

```bash
python3 - <<'EOF'
import json
from pathlib import Path

for name in ("uc2", "practice-corporate", "practice-data-protection",
             "practice-employment", "practice-litigation"):
    path = Path(f"fixtures/{name}/pipeline.json")
    pipeline = json.loads(path.read_text(encoding="utf-8"))
    for stage in pipeline["stages"]:
        if stage.get("contract") == "Deliverable":
            payload = stage["payload"]
            payload["artifact_type"] = "memo"
            payload["open_placeholders"] = []
    path.write_text(json.dumps(pipeline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"updated {path}")
EOF
```

Expected: five lines `updated fixtures/...`. No other keys touched.

- [ ] **Step 7: Update the drafter skill example**

In `skills/intl-legal-drafter/SKILL.md`, in the example `Deliverable` json block, add after `"user_language": "en",`:

```json
  "artifact_type": "memo",
```

and add before the closing brace (after the `"files": []` line — change that line to):

```json
  "files": [],
  "open_placeholders": ["CLIENT_NAME"]
```

- [ ] **Step 8: Full check**

Run: `npm run check`
Expected: green (Python 121 + Node 43 + lint + validate). The eval step inside `check` is not run by `npm run check`; the schema change affects the evaluator, verified in Task 6.

- [ ] **Step 9: Commit**

```bash
git add docs/agent-contracts.md scripts/lib/contracts.mjs tests/scripts/contracts.test.mjs schemas/ fixtures/ skills/intl-legal-drafter/SKILL.md
git commit -m "feat(contracts): Deliverable artifact_type/open_placeholders; optional citation result section (Phase D1)"
```

---

### Task 2: Placeholder lint gate in the delivery guard

**Files:**

- Modify: `hermes_bcc/delivery.py` (top of file + new function + one call site ~line 91)
- Test: `tests/hermes/test_delivery.py` (new `DocumentPlaceholderTests` class)

**Interfaces:**

- Consumes: Task 1's `Deliverable` keys (`sections[].body_markdown`, `sources[].id`, `open_placeholders`).
- Produces: `document_gate_errors(deliverable) -> list[str]`; called inside `delivery_guard` so every violation is a gate error naming the section.

- [ ] **Step 1: Write the failing tests**

Append to `tests/hermes/test_delivery.py` (after `DeliveryMatterGateTests`, before the `if __name__` guard):

```python
class DocumentPlaceholderTests(unittest.TestCase):
    def _args_with_sections(self, sections, open_placeholders=None, source_ids=None):
        args = valid_args()
        args["deliverable"]["sections"] = sections
        args["deliverable"]["open_placeholders"] = open_placeholders or []
        if source_ids is not None:
            for source in args["deliverable"]["sources"]:
                source["id"] = source_ids[source["id"]]
        return args

    def test_source_placeholder_must_match_a_delivered_source_id(self):
        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Law per {{source:S-ROM-I-4}} here."}]
        )
        self.assertTrue(json.loads(delivery_guard(args))["delivery_allowed"])

        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Law per {{source:S-NOPE-1}} here."}]
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any("S" in error and "S-NOPE-1" in error for error in result["errors"]), result["errors"]
        )

    def test_undeclared_factual_placeholder_blocks_and_declared_passes(self):
        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Claim for [CLIENT_NAME] on [DATE_X]."}]
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("[CLIENT_NAME]" in error for error in result["errors"]))

        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Claim for [CLIENT_NAME] on [DATE_X]."}],
            open_placeholders=["CLIENT_NAME", "DATE_X"],
        )
        self.assertTrue(json.loads(delivery_guard(args))["delivery_allowed"])

    def test_uc2_document_without_placeholders_still_delivers(self):
        result = json.loads(delivery_guard(valid_args()))
        self.assertTrue(result["delivery_allowed"], result["errors"])
```

Note: `[S-ROM-I-4]`-style tokens (with dashes) in the existing UC2 section bodies must NOT be treated as factual placeholders — the regex only allows `[A-Z0-9_]` so dashed tokens are ignored; this test pins that.

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `python3 -m unittest tests.hermes.test_delivery.DocumentPlaceholderTests -v`
Expected: FAIL (`test_source_placeholder_must_match...` second half and `test_undeclared_factual_placeholder_blocks...` fail because nothing rejects them yet).

- [ ] **Step 3: Implement the lint**

In `hermes_bcc/delivery.py`, add at the top (after `import json`):

```python
import re

SOURCE_PLACEHOLDER = re.compile(r"\{\{source:([^}]+)\}\}")
FACT_PLACEHOLDER = re.compile(r"\[([A-Z][A-Z0-9_]+)\]")
```

Add after `practice_claim_pairs` (before `validation_errors`):

```python
def document_gate_errors(deliverable):
    """Deterministic drafting-placeholder lint over every document section.

    {{source:X}} must match the id of a delivered SourceRecord; every
    [UPPER_SNAKE] token must be declared in open_placeholders. Dashed tokens
    like [S-ROM-I-4] are citation asides, not placeholders, and are ignored.
    """
    errors = []
    source_ids = {source.get("id") for source in deliverable.get("sources", [])}
    declared = set(deliverable.get("open_placeholders") or [])
    for section in deliverable.get("sections", []):
        heading = section.get("heading", "<unknown>")
        body = section.get("body_markdown", "")
        for reference in SOURCE_PLACEHOLDER.findall(body):
            if reference not in source_ids:
                errors.append(
                    f'Section "{heading}": source placeholder {{{{source:{reference}}}}} '
                    "does not match any delivered source id."
                )
        for token in FACT_PLACEHOLDER.findall(body):
            if token not in declared:
                errors.append(
                    f'Section "{heading}": placeholder [{token}] is not declared '
                    "in open_placeholders."
                )
    return errors
```

In `delivery_guard`, after the practice validation loop and before `if errors:` (the early return at ~line 92), add:

```python
    errors.extend(document_gate_errors(deliverable))
```

- [ ] **Step 4: Run the new tests to verify they pass**

Run: `python3 -m unittest tests.hermes.test_delivery -v`
Expected: PASS for the whole file (DocumentPlaceholderTests + all pre-existing tests — backward compatibility is pinned by `test_uc2_document_without_placeholders_still_delivers`).

- [ ] **Step 5: Full check + commit**

Run: `npm run check` (green), then:

```bash
git add hermes_bcc/delivery.py tests/hermes/test_delivery.py
git commit -m "feat(delivery): deterministic placeholder lint for document sections (Phase D2)"
```

---

### Task 3: Section-scoped citation coverage in the delivery guard

**Files:**

- Modify: `hermes_bcc/delivery.py` (new function + one call site in `delivery_guard`)
- Test: `tests/hermes/test_delivery.py` (new `DocumentSectionCitationTests` class)

**Interfaces:**

- Consumes: Task 1 `section` field on citation results; Task 2's `SOURCE_PLACEHOLDER`.
- Produces: `section_citation_errors(deliverable, citation) -> list[str]`; every error names the section. Whole-document delivery stays fail-closed (spec D-5).

- [ ] **Step 1: Write the failing tests**

Append to `tests/hermes/test_delivery.py`:

```python
class DocumentSectionCitationTests(unittest.TestCase):
    def _document_args(self):
        args = valid_args()
        args["deliverable"]["sections"] = [
            {
                "heading": "Executive summary",
                "body_markdown": "Applicable law per {{source:S-ROM-I-4}}.",
            },
            {
                "heading": "Enforcement outlook",
                "body_markdown": "Enforcement per {{source:S-LUGANO-ENFORCEMENT}}.",
            },
        ]
        return args

    def _section_result(self, claim_ref, source_ref, heading, status="MATCH"):
        return {
            "claim_ref": claim_ref,
            "source_ref": source_ref,
            "citation_as_written": "art. 1",
            "citation_normalised": "Article 1",
            "exists": "yes",
            "status": status,
            "note": "",
            "section": heading,
        }

    def _with_section_results(self, args, results):
        args["citation"]["results"].extend(results)
        args["citation"]["summary"]["match"] += len(results)
        return args

    def test_missing_section_result_blocks_and_names_the_section(self):
        args = self._with_section_results(
            self._document_args(),
            [self._section_result("D1:1", "S-ROM-I-4", "Executive summary")],
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any('Section "Enforcement outlook"' in error and "missing citation result"
                in error for error in result["errors"]),
            result["errors"],
        )

    def test_result_for_wrong_section_does_not_satisfy_the_requirement(self):
        args = self._with_section_results(
            self._document_args(),
            [self._section_result("D1:1", "S-ROM-I-4", "Enforcement outlook")],
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any('Section "Executive summary"' in error for error in result["errors"]),
            result["errors"],
        )

    def test_mismatch_in_section_blocks_with_section_granular_error(self):
        args = self._with_section_results(
            self._document_args(),
            [
                self._section_result("D1:1", "S-ROM-I-4", "Executive summary"),
                self._section_result("D2:1", "S-LUGANO-ENFORCEMENT", "Enforcement outlook",
                                     status="MISMATCH"),
            ],
        )
        args["citation"]["summary"]["match"] -= 1
        args["citation"]["summary"]["mismatch"] = 1
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any('Section "Enforcement outlook"' in error and "MISMATCH" in error.upper()
                for error in result["errors"]),
            result["errors"],
        )

    def test_result_referencing_unknown_section_fails_closed(self):
        args = self._with_section_results(
            self._document_args(),
            [self._section_result("D1:1", "S-ROM-I-4", "No such section")],
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("unknown section" in error for error in result["errors"]))

    def test_fully_verified_document_delivers(self):
        args = self._with_section_results(
            self._document_args(),
            [
                self._section_result("D1:1", "S-ROM-I-4", "Executive summary"),
                self._section_result("D2:1", "S-LUGANO-ENFORCEMENT", "Enforcement outlook"),
            ],
        )
        result = json.loads(delivery_guard(args))
        self.assertTrue(result["delivery_allowed"], result["errors"])
```

- [ ] **Step 2: Run to verify failure**

Run: `python3 -m unittest tests.hermes.test_delivery.DocumentSectionCitationTests -v`
Expected: FAIL (the new checks do not exist yet; `test_fully_verified_document_delivers` passes trivially, the blocking tests fail).

- [ ] **Step 3: Implement the coverage check**

In `hermes_bcc/delivery.py`, add after `document_gate_errors`:

```python
def section_citation_errors(deliverable, citation):
    """Per-section citation coverage for {{source:...}} assertions.

    Every source placeholder in a section body requires a citation result with
    the same source_ref AND section equal to the section heading. A MISMATCH or
    UNVERIFIED section result blocks delivery with a section-granular error.
    Envelope-level results (no section) never satisfy a section requirement.
    """
    errors = []
    results = citation.get("results", [])
    headings = {section.get("heading") for section in deliverable.get("sections", [])}
    for result in results:
        section = result.get("section")
        if section is not None and section not in headings:
            errors.append(
                f'Citation result for claim {result.get("claim_ref")} references '
                f'unknown section "{section}".'
            )
    for section in deliverable.get("sections", []):
        heading = section.get("heading", "<unknown>")
        body = section.get("body_markdown", "")
        for reference in dict.fromkeys(SOURCE_PLACEHOLDER.findall(body)):
            matches = [
                result for result in results
                if result.get("source_ref") == reference and result.get("section") == heading
            ]
            if not matches:
                errors.append(
                    f'Section "{heading}": missing citation result for source {reference}.'
                )
            elif any(match["status"] in {"MISMATCH", "UNVERIFIED"} for match in matches):
                errors.append(
                    f'Section "{heading}": citation verification for source {reference} '
                    "is MISMATCH or UNVERIFIED; delivery is blocked."
                )
    return errors
```

In `delivery_guard`, immediately after `errors.extend(document_gate_errors(deliverable))` (Task 2), add:

```python
    errors.extend(section_citation_errors(deliverable, citation))
```

- [ ] **Step 4: Run to verify pass**

Run: `python3 -m unittest tests.hermes.test_delivery -v`
Expected: PASS (whole file).

- [ ] **Step 5: Full check + commit**

Run: `npm run check` (green), then:

```bash
git add hermes_bcc/delivery.py tests/hermes/test_delivery.py
git commit -m "feat(delivery): per-section citation coverage for document source assertions (Phase D2)"
```

---

### Task 4: Template library + drafter/draft skill updates

**Files:**

- Create: `skills/intl-legal-drafter/templates/memo.md`
- Create: `skills/intl-legal-drafter/templates/legal-opinion.md`
- Create: `skills/intl-legal-drafter/templates/nda-skeleton.md`
- Create: `skills/intl-legal-drafter/templates/governing-law-clause.md`
- Modify: `skills/intl-legal-drafter/SKILL.md` (procedure + example already updated in Task 1)
- Modify: `skills/intl-draft/SKILL.md`

**Interfaces:**

- Consumes: Task 1 placeholder conventions; Task 2/3 gate behavior (documented in templates so the drafter produces gate-passing output).
- Produces: four template files loaded via `skill_view` path convention; no code interfaces.

- [ ] **Step 1: Create the memo template**

Create `skills/intl-legal-drafter/templates/memo.md`:

```markdown
# Template: memo (artifact_type: memo)

Structure only — no legal facts. Draft from validated supplied content only.
Every legal assertion cites its source inline as {{source:<SourceRecord id>}}.
Every party, date, amount or other factual element stays as [PLACEHOLDER] and
must be declared in Deliverable.open_placeholders (without brackets).

<!-- 1. Questions presented: restate the user's questions in legal terms. -->

## Questions presented

[QUESTIONS]

<!-- 2. Executive summary: 3-5 lines, coverage tier per jurisdiction. -->

## Executive summary

[SUMMARY_FACTS] Applicable framework per {{source:<SOURCE_ID>}}.

<!-- 3. Applicable law: one subsection per jurisdiction; tier A/B only from
     retrieved sources; tier C statements stay general principles and are
     flagged by the gatekeeper. -->

## Applicable law

[ANALYSIS_PER_JURISDICTION]

<!-- 4. Risks and gaps: what is missing, what needs local counsel. -->

## Risks and gaps

[GAPS]

<!-- 5. Sources: populated from the validated source records, not from memory. -->

## Sources
```

- [ ] **Step 2: Create the legal opinion template**

Create `skills/intl-legal-drafter/templates/legal-opinion.md`:

```markdown
# Template: legal opinion (artifact_type: legal_opinion)

Structure only — no legal facts. An opinion states conclusions of law on facts
supplied by the instructing lawyer; it never invents facts, parties or clauses.

<!-- 1. Instructions: who instructs, on which facts, under which engagement. -->

## Instructions and scope

[INSTRUCTING_PARTY], [MATTER_REFERENCE]. Scope limits: [SCOPE_LIMITS].

<!-- 2. Facts assumed: only facts supplied and validated; unknowns stay
     [PLACEHOLDER] and are declared in open_placeholders. -->

## Facts assumed

[FACTS_ASSUMED]

<!-- 3. Questions: the precise legal questions answered. -->

## Questions

[QUESTIONS]

<!-- 4. Analysis: each legal proposition cites its retrieved source. -->

## Analysis

[ANALYSIS] Conclusion per {{source:<SOURCE_ID>}}.

<!-- 5. Opinion: the answer, qualified by coverage tier and reservations. -->

## Opinion

[OPINION]

<!-- 6. Reservations: tiers, unverified points, local-counsel items. -->

## Reservations

[RESERVATIONS]
```

- [ ] **Step 3: Create the NDA skeleton template**

Create `skills/intl-legal-drafter/templates/nda-skeleton.md`:

```markdown
# Template: NDA skeleton (artifact_type: nda_skeleton)

Structure only — no legal facts and no binding clause text. A skeleton lists
the sections a confidentiality agreement needs; the operative wording is
drafted per matter from validated legal content. Every bracketed factual
element is a declared open placeholder.

<!-- Header line pattern: parties and date are placeholders, never invented. -->

[PARTY_A] and [PARTY_B], dated [EFFECTIVE_DATE].

## 1. Definition of confidential information

[DEFINITION_NOTES] Enforceability limits per {{source:<SOURCE_ID>}}.

## 2. Obligations of the receiving party

[OBLIGATION_NOTES]

## 3. Permitted disclosures

[PERMITTED_DISCLOSURE_NOTES]

## 4. Term and survival

[TERM_NOTES]

## 5. Governing law and forum

[LAW_AND_FORUM_NOTES] Per {{source:<SOURCE_ID>}}.

## 6. Signature blocks

[SIGNATURE_BLOCKS]
```

- [ ] **Step 4: Create the governing-law clause template**

Create `skills/intl-legal-drafter/templates/governing-law-clause.md`:

```markdown
# Template: governing-law clause (artifact_type: governing_law_clause)

Structure only — no legal facts. A choice-of-law or forum clause is a short
instrument; every legal proposition in the drafting notes cites a retrieved
source, and the clause itself uses only placeholders for parties.

## Drafting notes

- Choice of law: what the chosen law governs and what it does not
  (per {{source:<SOURCE_ID>}}).
- Forum / arbitration seat and institution (per {{source:<SOURCE_ID>}}).
- Enforcement path for a resulting judgment (per {{source:<SOURCE_ID>}}).

## Clause

[CLAUSE_TEXT]
```

- [ ] **Step 5: Update the drafter skill procedure**

In `skills/intl-legal-drafter/SKILL.md`, after the first paragraph ("Draft only from validated inputs. ... Draft status does not bypass gatekeeper, citation, or native delivery review."), add:

```markdown
## Templates

When the requested instrument matches a template, load it and follow its
structure: `templates/memo.md` (memo), `templates/legal-opinion.md` (legal
opinion), `templates/nda-skeleton.md` (NDA skeleton),
`templates/governing-law-clause.md` (governing-law clause). Templates are
structure only — they contain no legal facts.

Set `artifact_type` on the Deliverable to the template's artifact type and
`open_placeholders` to every `[UPPER_SNAKE]` token left in the document
(without brackets). The delivery guard rejects any `{{source:X}}` that does
not match a delivered source id, any undeclared `[PLACEHOLDER]`, and any
section whose source assertions lack a matching section-scoped citation
result — so cite inline as you draft, never as a post-pass.
```

- [ ] **Step 6: Update the /intl-draft skill**

In `skills/intl-draft/SKILL.md`, change the first paragraph of the body:

```markdown
Ask what instrument is needed (memo, legal opinion, NDA skeleton, or
governing-law clause), which jurisdictions it has to work in, and for whom,
then load `skill_view("bettercallclaude-international:intl-legal-drafter")`
and follow that skill with the matching template.
```

- [ ] **Step 7: Lint + check + commit**

Run: `npm run lint && npm run check`
Expected: green (markdownlint passes on the new template files; no code changed).

```bash
git add skills/intl-legal-drafter skills/intl-draft
git commit -m "feat(drafter): template library for memo, opinion, NDA skeleton, governing-law clause (Phase D1)"
```

---

### Task 5: Evaluator `document-pipeline` kind + fixture

**Files:**

- Modify: `scripts/evaluate.mjs` (new harness + `evaluateDocumentPipeline` + dispatch after the `firm-gate` branch ~line 412)
- Create: `fixtures/document-memo/pipeline.json`
- Test: existing Node tests must stay green; the kind is exercised end-to-end by the golden in Task 6

**Interfaces:**

- Consumes: Task 1 contract keys; Task 2/3 gate checks (via `delivery_guard`); the packaged UC2 fixture (findings + gatekeeper + base citation).
- Produces:
  - `evaluateDocumentPipeline(golden, rootDir)` in `scripts/evaluate.mjs`, dispatched on `golden.kind === 'document-pipeline'`;
  - fixture shape: `{ "run_id": string, "deliverable_overrides": object, "extra_citation_results": array, "delivery_runs": [{ "flips": [{ "claim_ref": string, "status": string }] }] }`;
  - harness output: `{ "deliveries": [{ "delivery_allowed": bool, "errors": [string] }] }`.

- [ ] **Step 1: Write the fixture**

Create `fixtures/document-memo/pipeline.json`:

```json
{
  "run_id": "2026-12-16-document-memo",
  "deliverable_overrides": {
    "artifact_type": "memo",
    "open_placeholders": ["CLIENT_NAME"],
    "sections": [
      {
        "heading": "Executive summary",
        "body_markdown": "Cross-border distribution claim for [CLIENT_NAME]. Applicable law per {{source:S-ROM-I-4}}; jurisdiction and enforcement rest on the Lugano Convention {{source:S-LUGANO-JURISDICTION}}."
      },
      {
        "heading": "Enforcement outlook",
        "body_markdown": "Swiss enforcement of a French judgment follows {{source:S-LUGANO-ENFORCEMENT}}."
      }
    ]
  },
  "extra_citation_results": [
    {
      "claim_ref": "D1:1",
      "source_ref": "S-ROM-I-4",
      "citation_as_written": "Rome I art. 4(1)(f)",
      "citation_normalised": "Rome I Article 4(1)(f)",
      "exists": "yes",
      "status": "MATCH",
      "note": "Section-level verification of the governing-law assertion.",
      "section": "Executive summary"
    },
    {
      "claim_ref": "D1:2",
      "source_ref": "S-LUGANO-JURISDICTION",
      "citation_as_written": "Lugano art. 2(1)",
      "citation_normalised": "Lugano Convention Article 2(1)",
      "exists": "yes",
      "status": "MATCH",
      "note": "Section-level verification of the jurisdiction assertion.",
      "section": "Executive summary"
    },
    {
      "claim_ref": "D2:1",
      "source_ref": "S-LUGANO-ENFORCEMENT",
      "citation_as_written": "Lugano art. 38",
      "citation_normalised": "Lugano Convention Article 38",
      "exists": "yes",
      "status": "MATCH",
      "note": "Section-level verification of the enforcement assertion.",
      "section": "Enforcement outlook"
    }
  ],
  "delivery_runs": [
    { "flips": [{ "claim_ref": "D1:1", "status": "MISMATCH" }] },
    { "flips": [] }
  ]
}
```

- [ ] **Step 2: Write the failing dispatch test**

In `tests/scripts/evaluate.test.mjs`, add (the golden file itself comes in Task 6, so this test asserts dispatch wiring using a stubbed golden read — simplest is to defer the end-to-end assertion to Task 6 and here only assert the dispatch branch exists by evaluating the real golden after Task 6; for this task, skip the test and rely on Task 6's golden run).

Instead, verify the harness directly. Run from the repo root:

```bash
cat fixtures/document-memo/pipeline.json | python3 - <<'EOF'
import copy, json, sys
from pathlib import Path
from hermes_bcc.delivery import delivery_guard

scenario = json.load(sys.stdin)
fixture = json.loads(Path("fixtures/uc2/pipeline.json").read_text(encoding="utf-8"))
stages = {stage["id"]: stage["payload"] for stage in fixture["stages"]}

deliverable = copy.deepcopy(stages["deliverable"])
deliverable.update(copy.deepcopy(scenario["deliverable_overrides"]))

base = copy.deepcopy(stages["citation"])
for extra in scenario["extra_citation_results"]:
    base["results"].append(copy.deepcopy(extra))

def summarize(citation):
    results = citation["results"]
    citation["summary"] = {
        "match": sum(r["status"] == "MATCH" for r in results),
        "partial": sum(r["status"] == "PARTIAL" for r in results),
        "mismatch": sum(r["status"] == "MISMATCH" for r in results),
        "unverified": sum(r["status"] == "UNVERIFIED" for r in results),
    }

args = {
    "deliverable": deliverable,
    "findings": [copy.deepcopy(stages["finding-ch"]), copy.deepcopy(stages["finding-fr"])],
    "gatekeeper": copy.deepcopy(stages["gatekeeper"]),
}
for run in scenario["delivery_runs"]:
    citation = copy.deepcopy(base)
    for flip in run.get("flips", []):
        for result in citation["results"]:
            if result["claim_ref"] == flip["claim_ref"]:
                result["status"] = flip["status"]
    summarize(citation)
    outcome = json.loads(delivery_guard({**args, "citation": citation}))
    print(outcome["delivery_allowed"], outcome["errors"])
EOF
```

Expected output (the checks do not exist yet, so the first run currently also passes — this step only validates the harness wiring; the FAIL-comes-first is covered by the unit tests in Tasks 2/3):

```text
True []
True []
```

- [ ] **Step 3: Implement the harness and evaluator kind in `scripts/evaluate.mjs`**

After the `firmGateHarness` definition block, add:

```js
const documentPipelineHarness = [
  'import copy, json, sys',
  'from pathlib import Path',
  'try:',
  '    import jsonschema  # noqa: F401',
  'except ImportError:',
  '    sys.stderr.write(',
  '        "document-pipeline evaluation requires the Python package `jsonschema`"',
  '        " (pip install jsonschema).\\n"',
  '    )',
  '    raise SystemExit(2)',
  'from hermes_bcc.delivery import delivery_guard',
  '',
  'scenario = json.load(sys.stdin)',
  'fixture = json.loads(Path("fixtures/uc2/pipeline.json").read_text(encoding="utf-8"))',
  'stages = {stage["id"]: stage["payload"] for stage in fixture["stages"]}',
  '',
  'deliverable = copy.deepcopy(stages["deliverable"])',
  'deliverable.update(copy.deepcopy(scenario["deliverable_overrides"]))',
  '',
  'base = copy.deepcopy(stages["citation"])',
  'for extra in scenario["extra_citation_results"]:',
  '    base["results"].append(copy.deepcopy(extra))',
  '',
  'def summarize(citation):',
  '    results = citation["results"]',
  '    citation["summary"] = {',
  '        "match": sum(r["status"] == "MATCH" for r in results),',
  '        "partial": sum(r["status"] == "PARTIAL" for r in results),',
  '        "mismatch": sum(r["status"] == "MISMATCH" for r in results),',
  '        "unverified": sum(r["status"] == "UNVERIFIED" for r in results),',
  '    }',
  '',
  'args = {',
  '    "deliverable": deliverable,',
  '    "findings": [copy.deepcopy(stages["finding-ch"]), copy.deepcopy(stages["finding-fr"])],',
  '    "gatekeeper": copy.deepcopy(stages["gatekeeper"]),',
  '}',
  'deliveries = []',
  'for run in scenario["delivery_runs"]:',
  '    citation = copy.deepcopy(base)',
  '    for flip in run.get("flips", []):',
  '        for result in citation["results"]:',
  '            if result["claim_ref"] == flip["claim_ref"]:',
  '                result["status"] = flip["status"]',
  '    summarize(citation)',
  '    deliveries.append(json.loads(delivery_guard({**args, "citation": citation})))',
  '',
  'print(json.dumps({"deliveries": deliveries}))',
].join('\n');
```

After `evaluateFirmGate`, add:

```js
async function evaluateDocumentPipeline(golden, rootDir) {
  const scenario = JSON.parse(await readFile(join(rootDir, golden.fixture), 'utf8'));
  const expected = golden.expected;
  const temporaryDirectory = await mkdtemp(join(tmpdir(), 'bcc-document-'));
  let actual;
  try {
    actual = await new Promise((resolvePromise, reject) => {
      const child = spawn('python3', ['-c', documentPipelineHarness], {
        cwd: rootDir,
        env: { ...process.env, BCC_MATTER_DIR: temporaryDirectory },
      });
      child.stdout.setEncoding('utf8');
      child.stderr.setEncoding('utf8');
      let stdout = '';
      let stderr = '';
      const timer = setTimeout(() => {
        child.kill('SIGKILL');
        reject(new Error('document-pipeline harness timed out after 30000 ms'));
      }, 30000);
      child.stdout.on('data', (data) => { stdout += data; });
      child.stderr.on('data', (data) => { stderr += data; });
      child.on('error', (error) => { clearTimeout(timer); reject(error); });
      child.on('close', (code) => {
        clearTimeout(timer);
        if (code !== 0) {
          reject(new Error(`document-pipeline harness exited ${code}: ${stderr || stdout}`));
          return;
        }
        try {
          resolvePromise(JSON.parse(stdout));
        } catch {
          reject(new Error(`document-pipeline harness returned invalid JSON: ${stdout}`));
        }
      });
      child.stdin.write(JSON.stringify(scenario));
      child.stdin.end();
    });
  } finally {
    await rm(temporaryDirectory, { recursive: true, force: true });
  }

  assert.deepEqual(
    actual.deliveries.map((delivery) => delivery.delivery_allowed),
    expected.delivery_allowed,
  );
  if (expected.error_contains) {
    assert.ok(
      actual.deliveries.some(
        (delivery) => (delivery.errors ?? []).some((error) => error.includes(expected.error_contains)),
      ),
      `expected an error containing ${expected.error_contains}`,
    );
  }
  console.log(`${golden.id.toUpperCase()} fixture PASS (review_status: ${golden.review_status})`);
  return {
    id: golden.id,
    kind: 'document-pipeline',
    review_status: golden.review_status,
    status: 'pass',
    samples: emptySamples(),
  };
}
```

In `evaluateCase`, after the `firm-gate` branch:

```js
  if (golden.kind === 'document-pipeline') {
    return evaluateDocumentPipeline(golden, rootDir);
  }
```

- [ ] **Step 4: Run Node tests + check**

Run: `npm test`
Expected: PASS (43 tests; no behavior change for existing kinds).

- [ ] **Step 5: Commit**

```bash
git add scripts/evaluate.mjs fixtures/document-memo/pipeline.json
git commit -m "test(evaluate): document-pipeline golden kind with section-verified memo fixture (Phase D3)"
```

---

### Task 6: Golden `document-memo` + end-to-end eval

**Files:**

- Create: `tests/golden/document-memo.yaml`

**Interfaces:**

- Consumes: everything from Tasks 1-5.
- Produces: golden `document-memo` (kind `document-pipeline`), `review_status: pending_jurist` (gate GD-1).

- [ ] **Step 1: Write the golden**

Create `tests/golden/document-memo.yaml`:

```yaml
id: document-memo
kind: document-pipeline
description: Synthetic multi-section memo drafted from the packaged UC2 fixture sources; a MISMATCH in the Executive summary section blocks delivery with section-granular errors, a fully section-verified memo passes.
fixture: fixtures/document-memo/pipeline.json
review_status: pending_jurist
expected:
  delivery_allowed: [false, true]
  error_contains: Executive summary
```

- [ ] **Step 2: Update the aggregate test's expected case list**

In `tests/scripts/evaluate.test.mjs`, test `all-golden evaluation writes measured aggregate metrics`, update the expected sorted id list — `document-memo` sorts first:

```js
  assert.deepEqual(report.cases.map((item) => item.id), ['document-memo', 'mcp-routing', 'mvp-catalog', 'phase-c-conflict', 'phase-c-supervision', 'practice-corporate', 'practice-data-protection', 'practice-employment', 'practice-litigation', 'routing-fr-legifrance', 'routing-gb-openlaw', 'uc2']);
```

The §15 metric numerators are unchanged: `document-pipeline` returns `emptySamples()`, so `citation_accuracy` stays 23/23 and the other assertions in that test stay as they are.

Run: `node --test tests/scripts/evaluate.test.mjs`
Expected: `all-golden evaluation...` now FAILs only if the golden file is missing; with the golden present (Step 1) it passes.

- [ ] **Step 3: Run the golden**

Run: `npm run eval -- --case document-memo`
Expected: `DOCUMENT-MEMO fixture PASS (review_status: pending_jurist)`.

- [ ] **Step 4: Run the full evaluation**

Run: `npm run eval 2>&1 | tail -10`
Expected: 12 fixtures PASS (11 pre-existing + DOCUMENT-MEMO), `TECHNICAL STATUS: pass`.

- [ ] **Step 5: Commit**

```bash
git add tests/golden/document-memo.yaml tests/scripts/evaluate.test.mjs
git commit -m "test(golden): document-memo multi-section pipeline golden, pending jurist (Phase D3, gate GD-1)"
```

---

### Task 7: Docs, benchmark check, final verification

**Files:**

- Modify: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` (§6 drafter note + §11 verification note)
- Modify: `README.md` (golden count and Phase D feature line)
- Modify: `CHANGELOG.md` (`[Unreleased]` Phase D entry)
- Modify: `docs/model-benchmark.md` (only if the drafter section is affected)
- Modify: `skills/intl-coverage/references/coverage-matrix.md` only if packs changed (they did not — skip)

**Interfaces:**

- Consumes: all prior tasks.
- Produces: documentation consistent with the shipped behavior.

- [ ] **Step 1: Spec updates**

In `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` §6 (skills), extend the drafter entry (or add a sentence where `intl-legal-drafter` is described): the drafter now has a four-template library (`memo`, `legal opinion`, `NDA skeleton`, `governing-law clause`); templates are structure-only; documents cite sources inline as `{{source:<id>}}` and declare remaining placeholders in `Deliverable.open_placeholders`.

In §11 (quality gates), add: the delivery guard verifies documents section-by-section — every `{{source:...}}` assertion in a section requires a matching section-scoped citation result, unresolved source placeholders and undeclared factual placeholders block delivery, and the whole document stays fail-closed (a blocked section blocks the document).

- [ ] **Step 2: README updates**

Find the feature/golden count lines (grep `golden` in `README.md`): update the golden count (11 → 12) and add a Phase D line to the feature list: document pipeline — template library (memo, legal opinion, NDA skeleton, governing-law clause), inline `{{source:}}` citations with per-section verification, deterministic placeholder lint in the delivery guard.

- [ ] **Step 3: CHANGELOG**

Add under `## [Unreleased]`:

```markdown
Phase D (Fase 3) document pipeline.

- Add the `intl-legal-drafter` template library (`memo`, `legal-opinion`, `nda-skeleton`, `governing-law-clause`): structure only, no legal facts; `/intl-draft` asks for the instrument and loads the matching template.
- Extend `Deliverable` with `artifact_type` and required `open_placeholders`; extend `CitationVerification` results with an optional `section` for section-scoped verification.
- The delivery guard now verifies documents section-by-section: every `{{source:<id>}}` assertion needs a matching section-scoped citation result, every `[PLACEHOLDER]` must be declared, and the whole document fails closed on any blocked section.
- Add the `document-pipeline` golden kind and the `document-memo` synthetic golden (multi-section memo from the UC2 fixture), pending jurist approval (gate GD-1).
```

- [ ] **Step 4: Benchmark check**

Run: `grep -n -i "draft\|document" docs/model-benchmark.md | head`
If the document/drafter pipeline is covered there, refresh the affected numbers by rerunning the documented benchmark commands; if it is not covered, leave the file untouched and say so in the commit message.

- [ ] **Step 5: Final verification**

Run: `npm run check && npm run eval 2>&1 | grep -cE "PASS"` — expected: green check, 12 PASS.
Run: `npm run release:check` — expected: FAIL closed on the `pending_jurist` golden (by design; same as Phase C before GC-2). State this explicitly in the final report.
Run: `hermes plugins doctor dist/hermes-native --ci` after `npm run build` — expected: 5 tools, 1 hook.

- [ ] **Step 6: Commit**

```bash
git add docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md README.md CHANGELOG.md docs/model-benchmark.md
git commit -m "docs(phase-d): spec/README/CHANGELOG for the document pipeline"
```

---

## Self-review notes (kept with the plan)

- Spec coverage: D-1 → Task 4; D-2 → Tasks 1/3/5/6; D-3 → Tasks 2/4; D-4 (no files) → enforced by absence of any file-writing step; D-5 → Task 3 (`test_fully_verified...` plus fail-closed semantics in `section_citation_errors`); D-6 → Task 1 Step 6 (payloads) with expected outcomes untouched.
- Backward compatibility pinned by `test_uc2_document_without_placeholders_still_delivers` and the whole pre-existing delivery test suite.
- Known by-design state after this plan: `npm run release:check` red until gate GD-1 (jurist approval of `document-memo`) — same lifecycle as GC-2 in Phase C.

## Errata (found during execution, 2026-12-16)

- Task 1 Step 1: the MatterIntake `deepEqual` block lives in the second test (`preserves field requirements and local definitions`); the new assertions were added there, using its existing `deliverable` const.
- Task 1 Step 7: the plan listed only `skills/intl-legal-drafter/SKILL.md`, but `skills/intl-summarizer/SKILL.md` and `skills/legal-translator/SKILL.md` also embed `Deliverable` examples validated by `test_role_skill_contract_examples_validate` / `test_expanded_roles_register_and_examples_validate`; both were updated the same mechanical way (`artifact_type: "memo"`, `open_placeholders: []`).
- The plan file itself needed markdownlint fixes (MD032/MD040) so `npm run check` stays green; fixed in a separate docs commit.
- Task 2/3 interaction: Task 3's rule (every `{{source:...}}` assertion needs a section-scoped result) broke Task 2's positive case as written. Fixed by giving Task 2's cases a section-scoped result (positive: MATCH on the real source id; negative: MATCH on the unknown id, so only the Task 2 lint rejects it and the assertion pins the right error).
