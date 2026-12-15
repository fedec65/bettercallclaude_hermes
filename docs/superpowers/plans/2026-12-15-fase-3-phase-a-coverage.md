# Phase A — Coverage Expansion Implementation Plan (Fase 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn verified candidate MCP sources into packaged live sources and deepen the five light country packs (`nl`, `at`, `be`, `sg`, `ae`) into evidence-backed packs, keeping every coverage claim honest.

**Architecture:** Sources graduate in `mcp/sources.json` from `candidate` to `packaged` only with recorded technical evidence (endpoint reachable, tools listed, one read-only call). Pack depth lives in `packs/<iso>/references/*.md`; the existing validator already requires each reference file to carry at least one `https://` URL and a `verified: YYYY-MM-DD` line, and `<!-- UNREVIEWED -->` markers block release builds until the maintainer reports jurist approval. Live retrieval still runs only through `bcc_research_query`; goldens stay offline.

**Tech Stack:** JSON/YAML edits (`mcp/sources.json`, `.mcp.json`), Markdown pack content, existing Node/Python tooling. No new runtime dependencies.

## Global Constraints

- Work on `dev`; commit each completed task; **no push, merge, tag, release or deploy without a separate explicit maintainer authorization** (maintainer gates G1–G4 below).
- Never invent an endpoint, source, jurisdiction capability or tier. A source without a working, evidence-backed endpoint stays `candidate` and its pack stays at tier C. Honest "no" is a success outcome of Task 1.
- Scouting probes are read-only protocol discovery only (`initialize`, `tools/list`, at most one generic read-only `tools/call`). No legal-content queries during verification, no auth bypass, no client data.
- Unit tests and goldens use synthetic/recorded data only; no live network calls in automated tests. A golden for a newly packaged source asserts *routing/selection* offline, not live retrieval.
- New pack content starts with `<!-- UNREVIEWED -->`; it is removed only after the maintainer reports jurist approval. Never edit approved golden legal expectations to force a pass.
- Every factual statement in a pack carries a source URL and a `verified:` date in the same file (`scripts/lib/packs.mjs` enforces both).
- The portable Agent Plugins v1 package remains routing-only; its `mcp.json` remains `{}`.

## Maintainer gates

- **G1 (after Task 1):** maintainer reviews `docs/source-verification.md` and decides which verified sources get promoted. Task 2 implements exactly that decision — nothing more.
- **G2 (after each pack task 4–8):** maintainer jurist approval of the pack's new content (markers stay until then).
- **G3 (after Task 9):** maintainer approval of the new golden.
- **G4:** merge/push authorization for the PR.

## Grounding facts (verified 2026-12-15)

- All 15 packs are `level: light`, including `packs/de`; every pack's `references/*.md` is a 9–11 line stub with one URL.
- Registry candidates (`mcp/sources.json`): `lawve` (OAuth, provider bug open — out of scope here), `lawstronaut`, `courtlistener`, `openlaw`, `legifrance-judilibre`, `german-federal-law`, `govinfo`, `opensanctions`, `gleif`, `dutch-law` (endpoint `https://dutch-law-mcp.vercel.app/mcp` recorded, unverified).
- `.mcp.json` shape: `{"mcpServers": {"<id>": {"type": "http", "url": "<endpoint>"}}}`; `npm run sync:mcp` regenerates root `mcp.json`.
- The 18 packaged endpoints are asserted in `tests/golden/mvp-catalog.yaml`; promotion changes that count.

---

### Task 1: Source scouting and technical verification

**Files:**

- Create: `docs/source-verification.md`
- Read: `mcp/sources.json` (candidate entries), `.mcp.json`

**Interfaces:**

- Consumes: the 10 `bundle_status: candidate` entries in `mcp/sources.json`.
- Produces: `docs/source-verification.md` with one dated section per candidate and a verdict per source: `verified` | `endpoint-found-unverified-auth` | `no-endpoint-found`. Task 2 consumes only sources with verdict `verified`.

- [ ] **Step 1: Write the evidence document skeleton**

Create `docs/source-verification.md`:

```markdown
# MCP source verification — Phase A (Fase 3)

Probe date: <today>. Operator: agent (read-only protocol discovery).
Verdicts: `verified` | `endpoint-found-unverified-auth` | `no-endpoint-found`.
A verdict of `verified` requires: HTTP endpoint answers the MCP
`initialize` handshake, `tools/list` returns a tool list, and one
read-only call succeeds.

| Source id | Endpoint tested | Auth observed | Tools discovered | Verdict |
|---|---|---|---|---|
| dutch-law | | | | |
| german-federal-law | | | | |
| legifrance-judilibre | | | | |
| courtlistener | | | | |
| govinfo | | | | |
| openlaw | | | | |
| lawstronaut | | | | |
| opensanctions | | | | |
| gleif | | | | |
| lawve | | | | |
```

(`lawve` is re-probed for completeness — expected to stay blocked on the known RFC 8414 provider bug; do not retry OAuth.)

- [ ] **Step 2: Probe each recorded endpoint (dutch-law first, then any candidate with a non-null `endpoint_url`)**

For each non-null `endpoint_url`:

```bash
ENDPOINT="https://dutch-law-mcp.vercel.app/mcp"
curl -sS -i -X POST "$ENDPOINT" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"bcc-probe","version":"0.1.0"}}}'
```

Expected for a working Streamable HTTP server: HTTP 200, an `mcp-session-id` response header, and an `initialize` result containing `serverInfo`.

Then list tools, reusing the session id:

```bash
curl -sS -X POST "$ENDPOINT" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'Mcp-Session-Id: <session-id-from-step-above>' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
```

Record the exact tool names. If the tool list contains only read-only operations, make one generic call (e.g. a search for the word `contract`); record the method name and the result class (hit/miss), never long payloads.

If the endpoint answers `401` with `WWW-Authenticate: Bearer ... resource_metadata=...`, record the auth metadata URL and the verdict `endpoint-found-unverified-auth`. Do not attempt OAuth or key bypass.

- [ ] **Step 3: Scout candidates with null endpoints (german-federal-law, legifrance-judilibre, courtlistener, govinfo, openlaw, lawstronaut, opensanctions, gleif)**

For each, search for an existing Streamable HTTP MCP deployment (official or community): official documentation, GitHub repositories, MCP server directories. Record in the source's section: what exists, who operates it, transport (http vs stdio-only), auth requirements, and the endpoint URL if one is found. Then probe any found endpoint with Step 2. **A server that only exists as a self-hostable stdio package gets `no-endpoint-found`** (the plugin packages only `transport: "http"` sources).

Starting points to verify (do not trust blindly — record what you actually confirmed):

- german-federal-law: rechtsinformationen.bund.de API; any community MCP wrapping it.
- legifrance-judilibre: official Légifrance API (developer account/API key); Judilibre open data; community MCPs.
- courtlistener: Free Law Project — check for an official or blessed MCP endpoint.
- govinfo: GPO — check for an official MCP; community alternatives otherwise.
- openlaw: `github.com/openlawlibrary/openlaw-mcp` — check transport type and licensing.
- lawstronaut: vendor site — check for a public MCP endpoint; `operator` auth may mean operator-provided.
- opensanctions / gleif: check for official or community MCP endpoints vs API-only.

- [ ] **Step 4: Complete the per-source sections**

For each source, a section in `docs/source-verification.md`:

```markdown
## <source id>

- Endpoint tested: <url or "none found">
- Auth observed: <none | oauth | api_key | operator>
- Tools discovered: <exact tool names, or "n/a">
- Read-only sample call: <method + result class, or "n/a">
- Verdict: <verdict>
- Registry action if promoted: endpoint_url, authentication, allowed_tools
```

- [ ] **Step 5: Run the checks and commit**

```bash
npm run lint && npm run check
git add docs/source-verification.md
git commit -m "docs(sources): phase A verification report for candidate MCP sources"
```

Expected: lint and check green (no product files changed yet).

- [ ] **Step 6: Maintainer gate G1**

Present the report to the maintainer. Task 2 proceeds only with the explicit list of sources approved for promotion.

---

### Task 2: Promote the sources approved at gate G1

**Files:**

- Modify: `mcp/sources.json` (approved source entries only)
- Modify: `.mcp.json` (add approved endpoints)
- Modify: `tests/golden/mvp-catalog.yaml` (endpoint count/list only)
- Test: `tests/scripts/mcp-sources.test.mjs`, `tests/hermes/` — modify only if they encode registry facts that changed

**Interfaces:**

- Consumes: the maintainer-approved promotion list and the registry fields recorded in `docs/source-verification.md`.
- Produces: promoted entries with `bundle_status: "packaged"`, `technical_review: "verified"`, `endpoint_url`, `authentication` as observed, and explicit read-only `allowed_tools` (exact tool names from `tools/list`); `.mcp.json` mirrors them.

- [ ] **Step 1: Update `mcp/sources.json` for each approved source**

Set exactly: `bundle_status: "packaged"`, `technical_review: "verified"`, `endpoint_url` (observed), `authentication` (observed type), `allowed_tools` (array of the exact read-only tool names discovered; never `null` for a packaged source). Leave `legal_review: "approved"` unchanged (the candidates were already jurist-approved; promotion is a technical fact). Update `coverage` to state what is live.

- [ ] **Step 2: Add the endpoints to `.mcp.json`**

One entry per promoted source, mirroring the existing shape:

```json
"dutch-law": {
  "type": "http",
  "url": "https://dutch-law-mcp.vercel.app/mcp"
}
```

- [ ] **Step 3: Regenerate and validate**

```bash
npm run sync:mcp
npm run validate
```

Expected: pass — the validator enforces registry/endpoint coherence (every `packaged` source has a `.mcp.json` endpoint and vice versa).

- [ ] **Step 4: Update the golden's endpoint assertions**

In `tests/golden/mvp-catalog.yaml`, update only the fields that enumerate the packaged endpoint set (count and list), and add a dated note that the change is a technical promotion of jurist-approved candidates (Phase A, Fase 3). Do not touch any legal expectation. Flag the golden for maintainer re-approval (gate G3 covers goldens; this golden change is part of it).

- [ ] **Step 5: Run the full suite**

```bash
npm run check
npm run eval
```

Expected: green. If a unit test hardcodes a registry fact (endpoint count, packaged source list), update the expectation to the new fact — never weaken the assertion being tested.

- [ ] **Step 6: Commit**

```bash
git add mcp/sources.json .mcp.json mcp.json tests/golden/mvp-catalog.yaml <changed tests>
git commit -m "feat(mcp): promote verified candidate sources to packaged (phase A)"
```

---

### Task 3: Populate `sources.md` for packs that gained a live source

**Files:**

- Modify: `packs/<iso>/references/sources.md` for each promoted source's pack (e.g. `packs/de` for german-federal-law, `packs/fr` for legifrance-judilibre, `packs/nl` for dutch-law)

**Interfaces:**

- Consumes: promoted registry entries from Task 2.
- Produces: a `sources.md` that names the live MCP source (id, endpoint, capabilities) alongside the official portal, with a fresh `verified:` date and `<!-- UNREVIEWED -->` at the top.

- [ ] **Step 1: Rewrite each affected `sources.md`**

Structure (exact shape, content per source):

```markdown
<!-- UNREVIEWED -->
# Sources

verified: <today>

- Live MCP source `<registry id>` (<endpoint>): <capabilities from the registry>, transport http, <auth type>.
- Official portal: <provenance URL from the registry>.
```

- [ ] **Step 2: Validate and commit**

```bash
npm run validate && npm run check
git add packs/*/references/sources.md
git commit -m "feat(packs): record promoted live sources in pack sources.md"
```

---

### Tasks 4–8: Deepen one light pack (nl, at, be, sg, ae)

One task per pack, same contract. Task 4 = `nl`, Task 5 = `at`, Task 6 = `be`, Task 7 = `sg`, Task 8 = `ae`.

**Files:**

- Modify: `packs/<iso>/references/{sources,courts,citation,procedure,privilege,glossary}.md`
- Modify: `packs/<iso>/SKILL.md` (body text only — keep `name` and all metadata keys unchanged)

**Interfaces:**

- Consumes: official portals of the jurisdiction (found live during the task, URLs recorded in-file).
- Produces: six reference files where every factual statement carries its source URL in the file and a `verified: <today>` line per file; each file starts with `<!-- UNREVIEWED -->`.

Required content per file (general-principles level; no advice, no unverifiable specifics):

- `sources.md`: the official legislation portal and case-law portal, what each provides, access notes.
- `courts.md`: the top two to three levels of the court hierarchy with official names and the official portal URL.
- `citation.md`: the official/habitual citation form with one or two examples taken from the official portal.
- `procedure.md`: civil-procedure basics at general-principles level with a source.
- `privilege.md`: the attorney-secrecy / legal-professional-privilege concept and its statutory or professional-rule basis, with source.
- `glossary.md`: 5–10 key jurisdiction terms with English glosses.

Starting portals to verify (record what you actually confirmed, replace dead leads):

- nl: wetten.overheid.nl (consolidated legislation), rechtspraak.nl (case law), Advocatenwet (professional framework).
- at: ris.bka.gv.at (RIS — federal law and case law), Rechtsanwaltsordnung (professional framework).
- be: ejustice.just.fgov.be (consolidated legislation), juportal.be / juportal.be case law, professional-secrecy rule in the Code pénal (verify article number on the official source).
- sg: sso.agc.gov.sg (Singapore Statutes Online), e-litigation / judgment portals, Legal Profession Act (verify section on privilege at sso.agc.gov.sg).
- ae: legislation.gov.ae (federal legislation), the relevant emirate portal where applicable, UAE advocate-regulation source.

Steps per pack:

- [ ] **Step 1: Research and write `sources.md` and `courts.md`** with URLs and `verified:` date, `<!-- UNREVIEWED -->` on top.
- [ ] **Step 2: Research and write `citation.md`, `procedure.md`, `privilege.md`, `glossary.md`** with the same discipline.
- [ ] **Step 3: Update `packs/<iso>/SKILL.md` body** so it points at the populated sections (keep frontmatter identical except the body wording; do not change `name`, `level`, or metadata keys).
- [ ] **Step 4: Verify mechanically**

```bash
npm run validate && npm run check && npm run eval
```

Expected: green. The validator requires each reference file to contain `https://` and a `verified: YYYY-MM-DD` line — that is the acceptance test, plus reviewer judgement at G2.

- [ ] **Step 5: Commit**

```bash
git add packs/<iso>
git commit -m "feat(pack-<iso>): deepen light pack with sourced references (UNREVIEWED)"
```

- [ ] **Step 6: Maintainer gate G2 for this pack** — jurist approval of the content. Markers are removed only in a later commit, after approval, before any release.

---

### Task 9: Routing goldens for the newly packaged sources

**Files:**

- Create: `tests/golden/<source-id>-routing.yaml` (one per newly packaged source; offline)

**Interfaces:**

- Consumes: `bcc_source_select` contract and the `mcp-routing.yaml` golden pattern.
- Produces: one golden per newly packaged source asserting that a matter in that jurisdiction now reports the source as `configured` (and eligible), where before it reported `candidate`/`limited`.

- [ ] **Step 1: Read the existing pattern**

Read `tests/golden/mcp-routing.yaml` and mirror its structure exactly (fixture shape, `review_status` fields, approval note format).

- [ ] **Step 2: Write one routing golden per newly packaged source**

The golden inputs a matter with the source's jurisdiction and an intent the source's capabilities serve; the expected output asserts the source appears in the eligible/configured list. All data synthetic; no network.

- [ ] **Step 3: Run and commit**

```bash
npm run eval -- --case <new-golden-id>
npm run check
git add tests/golden/
git commit -m "test(golden): routing goldens for newly packaged sources (phase A)"
```

- [ ] **Step 4: Maintainer gate G3** — golden approval (together with the `mvp-catalog.yaml` change from Task 2).

---

### Task 10: Documentation — coverage matrix, spec §9, README, UPL, CHANGELOG

**Files:**

- Modify: `docs/coverage-matrix.md` (generated), `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` (§9 + positioning), `README.md` (coverage table + positioning note), `CHANGELOG.md`

**Interfaces:**

- Consumes: final registry state and pack states after Tasks 2–9.
- Produces: docs that match reality exactly; no claim of live coverage beyond what Task 1 verified.

- [ ] **Step 1: Regenerate the coverage matrix**

```bash
npm run coverage
```

Review the diff: newly packaged sources appear in `mcp_sources`; deepened packs show `pending` review status while `<!-- UNREVIEWED -->` markers are present.

- [ ] **Step 2: Update spec §9 and the README coverage table**

Spec §9: add the newly packaged sources with the same fields as existing entries. README "Coverage at a glance": move each promoted pack's row from "No (candidate MCPs catalogued)" to the live row and update the endpoint count sentence.

- [ ] **Step 3: State the UPL positioning principle**

Add to the spec (near the scope/disclaimer section) and to the README's IMPORTANT block: the plugin is the agent team *of* a law firm — it does not practise law; a licensed lawyer supervises and signs every deliverable. Wording must not claim the plugin is or replaces a firm.

- [ ] **Step 4: CHANGELOG entry**

Add an "Unreleased" section entry describing Phase A outcomes exactly: which sources were promoted (or explicitly that none passed verification), which packs were deepened (still UNREVIEWED pending jurist approval), and the honest state of everything else.

- [ ] **Step 5: Full verification and commit**

```bash
npm run lint && npm run check && npm run eval
git add -A
git commit -m "docs: phase A coverage expansion — registry, packs, matrix, spec, README, changelog"
```

Note: `BCC_RELEASE=1 npm run validate` is expected to **fail** while pack content carries `<!-- UNREVIEWED -->`; that is the fail-closed gate working. It must pass only after G2 approvals remove the markers (separate, later commit).

- [ ] **Step 6: Maintainer gate G4** — authorization to push and open the PR `dev` → `main`.
