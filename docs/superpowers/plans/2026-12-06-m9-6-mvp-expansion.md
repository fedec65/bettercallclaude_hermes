# M9.6 International MVP Expansion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Expand Hermes from the UC2 slice to the international MVP catalog of expert roles, commands, country packs, coverage reporting, and privacy-compatible source configuration.

**Architecture:** Register role skills and pack skills from shared Markdown sources. Keep native source endpoints separate from the portable artifact, which remains routing-only with no MCP servers. Generate coverage data from pack metadata and validate legal packs normally while failing release validation on any `UNREVIEWED` marker.

**Tech Stack:** Python 3.11, Hermes plugin API, Node 22, YAML, JSON Schema, existing native privacy/delivery tools.

## Global Constraints

- No deployment, production-server modification, or live calls in tests/probes.
- No new sources beyond those already listed in spec §9 and existing national read-only configurations.
- No SSE. Do not copy the unpackaged national Ollama stdio entry.
- Native `.mcp.json` may contain existing HTTP endpoints; portable `mcp.json` always contains an empty `mcpServers` object.
- No invented legal facts, citations, court names, URLs, country-specific privilege rules, or minimum privacy modes.
- Every pack factual statement needs source URL and `verified: 2026-12-06`. New legal content began `UNREVIEWED` with `reviewed_by: null`; after the user confirmed jurist approval, markers were removed and `user-maintainer` was recorded. `BCC_RELEASE=1 npm run validate` rejects any remaining unapproved content.
- Portable catalog contains only `intl-legal`, `intl-jurisdiction`, and `jurisdiction-resolver`.
- Existing UC2 golden remains approved and unchanged. The new `mvp-catalog.yaml` golden began `pending_jurist` and is now approved by the user-maintainer on 2026-12-06.
- Privacy hook and delivery guard remain enabled for native workflows. Native live retrieval uses only `bcc_research_query` with explicit privacy review; direct legal MCP calls are blocked.

---

### Task 1: Expand role catalog and native commands

**Files:**

- Create: `skills/common-law-expert/SKILL.md`
- Create: `skills/mixed-systems-expert/SKILL.md`
- Create: `skills/islamic-law-influenced-expert/SKILL.md`
- Create: `skills/eu-supranational-expert/SKILL.md`
- Create: `skills/public-intl-arbitration-expert/SKILL.md`
- Create: `skills/intl-legal-drafter/SKILL.md`
- Create: `skills/legal-translator/SKILL.md`
- Create: `skills/compliance-officer/SKILL.md`
- Create: `skills/advocate/SKILL.md`
- Create: `skills/judicial-analyst/SKILL.md`
- Create: `skills/intl-conflict/SKILL.md`
- Create: `skills/intl-research/SKILL.md`
- Create: `skills/intl-cite/SKILL.md`
- Create: `skills/intl-coverage/SKILL.md`
- Create: `skills/intl-doctor/SKILL.md`
- Create: `skills/intl-privacy/SKILL.md`
- Modify: `hermes_bcc/commands.py`
- Modify: `hermes_bcc/skills.py`
- Test: `tests/hermes/test_mvp_catalog.py`
- Modify: `tests/hermes/test_registration.py`

**Interfaces:**

- Produces: ten additional role skills and native commands `/intl-conflict`, `/intl-research`, `/intl-cite`, `/intl-coverage`, `/intl-doctor`, `/intl-privacy`.
- Existing `/intl-legal` and `/intl-jurisdiction` names remain unchanged.

- [x] **Step 1: Write failing catalog tests**

Assert every new role and command registers, all role examples validate against `JurisdictionFinding`, `AdversarialAssessment`, or `Deliverable`, and every description contains explicit do-not boundaries. Check each command injects the selected skill and preserves the UC2 fixture behavior.

- [x] **Step 2: Run tests and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: missing role/command skills fail registration and example validation.

- [x] **Step 3: Implement role and command prompts**

Expert roles return `JurisdictionFinding` with sourced claims only. Islamic-law-influenced analysis separates state positive law from religious principles. Advocate and judicial analyst return `AdversarialAssessment`; drafter and translator return `Deliverable`; compliance returns sourced gap findings without inventing sanctions content.

Command skills load the corresponding role through the native namespace and retain fixture-only behavior unless a configured native source is explicitly available. Doctor reports configuration status without making a health call; privacy reports configured mode without secrets.

- [x] **Step 4: Verify catalog tests**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: all catalog and existing tests pass.

- [x] **Step 5: Commit the catalog**

```bash
git add skills hermes_bcc tests/hermes
git commit -m "feat(mvp): expand native role catalog"
```

### Task 2: Add native-only existing MCP configuration

**Files:**

- Modify: `.mcp.json`
- Modify: `mcp.json`
- Modify: `scripts/build.mjs`
- Modify: `scripts/sync-mcp.mjs`
- Modify: `plugin.yaml`
- Modify: `plugin.json`
- Test: `tests/scripts/build.test.mjs`
- Test: `tests/scripts/sync-mcp.test.mjs`

**Interfaces:**

- Consumes: existing national HTTP endpoint configurations.
- Produces: native source catalog and guaranteed-empty portable MCP configuration.

- [x] **Step 1: Write failing transport/build tests**

Assert no SSE and no Ollama stdio entry exists. Assert native and portable artifacts differ intentionally: native includes expected national HTTP servers; portable has no servers.

- [x] **Step 2: Run tests and verify RED**

Run: `node --test tests/scripts/build.test.mjs tests/scripts/sync-mcp.test.mjs`
Expected: current shared configuration does not satisfy native-only routing.

- [x] **Step 3: Configure existing HTTP sources and filter portable output**

Use existing `mcp.bettercallclaude.ch`, `mcp-italia.bettercallclaude.ch`, and `mcp.bettercallclaude.es` HTTP endpoints for the CH/IT/ES services listed in spec §9. Exclude `swiss-caselaw` SSE, Ollama stdio, persona, workflow, and other unneeded services. After native copy, write portable `mcp.json` with only its schema and `mcpServers: {}`.

- [x] **Step 4: Verify configuration without contacting servers**

Run: `npm run check && npm run build`
Expected: build and transport tests pass without network calls.

- [x] **Step 5: Commit source configuration**

```bash
git add .mcp.json mcp.json scripts plugin.yaml plugin.json tests/scripts
git commit -m "feat(mcp): add native national source catalog"
```

### Task 3: Add country packs and coverage generation

**Files:**

- Create: `packs/ch/`, `packs/it/`, `packs/es/`, `packs/de/`, `packs/fr/`, `packs/uk/`, `packs/us/`, `packs/us-de/`, `packs/us-ny/`, `packs/us-ca/`
- Create: `scripts/coverage.mjs`
- Create: `scripts/lib/packs.mjs`
- Create: `docs/coverage-matrix.md`
- Modify: `hermes_bcc/skills.py`
- Modify: `scripts/validate.mjs`
- Modify: `package.json`
- Test: `tests/scripts/packs.test.mjs`

**Interfaces:**

- Produces: `validatePacks(rootDir, {release: false})`, `generateCoverage(rootDir)`, and pack skill registration through `pack-` frontmatter names.

- [x] **Step 1: Write failing pack and release tests**

Assert required reference files, frontmatter jurisdiction/family/level/tier/language/source metadata, source URL plus verified date, deterministic matrix output, native pack registration, and release rejection of `UNREVIEWED`.

- [x] **Step 2: Run tests and verify RED**

Run: `node --test tests/scripts/packs.test.mjs && python3 -m unittest discover -s tests/hermes -v`
Expected: pack modules and pack files are missing.

- [x] **Step 3: Add the ten structured packs**

Deep CH/IT/ES packs delegate to the configured national MCP services without restating national law. Light DE/FR/UK/US and US-DE/NY/CA packs contain only verified official source indexes and explicit unpopulated legal sections; no legal content is inferred. Mark every new pack `UNREVIEWED`, `reviewed_by: null`, and `verified: 2026-12-06`.

- [x] **Step 4: Implement validation and coverage**

Validate structure and metadata in normal builds. When `BCC_RELEASE=1`, reject any unreviewed marker. Generate `docs/coverage-matrix.md` from pack metadata only. Register `packs/*/SKILL.md` in addition to root skills.

- [x] **Step 5: Verify pack tooling**

Run: `npm run coverage && npm run check && BCC_RELEASE=1 npm run validate`
Expected: normal checks pass and release validation fails only on explicitly unreviewed packs.

- [x] **Step 6: Commit packs and coverage**

```bash
git add packs scripts docs/coverage-matrix.md hermes_bcc/skills.py package.json tests
git commit -m "feat(packs): add MVP country catalog"
```

### Task 4: Expand orchestration and golden catalog evaluation

**Files:**

- Modify: `skills/intl-orchestrator/SKILL.md`
- Modify: `skills/intl-legal-researcher/SKILL.md`
- Create: `tests/golden/mvp-catalog.yaml`
- Modify: `scripts/evaluate.mjs`
- Test: `tests/hermes/test_mvp_catalog.py`
- Test: `tests/scripts/evaluate.test.mjs`

**Interfaces:**

- Produces: legal-family expert routing, on-demand pack loading, and `npm run eval -- --case mvp-catalog`.

- [x] **Step 1: Write failing routing/eval tests**

Assert the orchestrator maps common, civil, mixed, Islamic-influenced, EU-supranational, and public-international matters to the correct role without embedding country law. Require pack loading only after resolution. Researcher may use configured native legal-concept queries only after anonymization and privacy-hook enforcement; portable/live paths remain disabled.

- [x] **Step 2: Run tests and verify RED**

Run: `npm test && python3 -m unittest discover -s tests/hermes -v`
Expected: the UC2-only orchestrator and evaluator do not cover the expanded catalog.

- [x] **Step 3: Implement routing and catalog evaluation**

Add role-selection instructions and preserve all UC2 gates. Extend the evaluator with a catalog-kind golden that checks expected skills, packs, native source names, and empty portable MCP. Keep `review_status` visible and do not change UC2 expected outcomes.

- [x] **Step 4: Verify expanded evaluation**

Run: `npm run check && npm run eval -- --case uc2 && npm run eval -- --case mvp-catalog`
Expected: both goldens pass; UC2 is approved and the catalog reports pending jurist.

- [x] **Step 5: Commit orchestration and eval**

```bash
git add skills tests scripts/evaluate.mjs
git commit -m "feat(mvp): route expanded international matters"
```

### Task 5: Documentation and final verification

**Files:**

- Modify: `docs/AGENTS.md`
- Modify: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`
- Modify: `CHANGELOG.md`
- Modify: `.claude/session-state.md`

- [x] **Step 1: Align documentation**

Document the expanded catalog, native-only sources, pack coverage command, release validation, unreviewed legal-content gate, and unchanged portable limitations.

- [x] **Step 2: Run all checks and artifact probes**

Run the complete Node/Python/eval/build/Hermes chain. In a temporary Hermes home, verify native registration of all roles, packs, commands, tools, and hook; verify the portable catalog and empty MCP. Make no live source call.

- [x] **Step 3: Commit and open gated review**

```bash
git add docs CHANGELOG.md .claude/session-state.md
git commit -m "docs: complete M9.6 MVP expansion"
```

Push `dev`, open a PR, and wait for Devin. Do not merge until all Devin threads are resolved and the user reports jurist approval for the new pack/golden content.
