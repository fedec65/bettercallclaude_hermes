# M9.5 Privacy and Delivery Guards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Enforce native privacy routing before external tool calls and validate the exact UC2 memo, quality gates, and local-counsel warnings before delivery.

**Architecture:** A focused privacy module classifies synthetic tool payloads using the national edition's strong/weak privilege markers and emits Hermes `block` or `approve` directives. A separate delivery-guard tool validates all contract objects, rejects inconsistent gates, and returns gatekeeper warnings without modifying the reviewed memo. The main-session orchestrator invokes both through native registration.

**Tech Stack:** Python 3.11 standard library, Hermes public plugin API, existing JSON Schemas, `jsonschema` supplied by Hermes and declared for standalone tests.

## Global Constraints

- No live MCP, web, or external-source calls in tests or probes.
- Modes are `strict`, `balanced`, and `cloud`; default is `balanced`.
- `block` always wins over `approve`; approval-gate errors are handled by Hermes fail-closed.
- Ollama MCP calls are exempt only when `local_ollama: true` and no remote endpoint is present. Non-external local file operations are outside the hook's egress scope.
- No client names, facts, or documents may be sent to external sources through an allowed payload; the hook detects known privilege signals and the orchestration prompts retain mandatory anonymization.
- Invalid configuration and privacy-hook failures block external calls rather than downgrading privacy.
- Delivery requires schema-valid exact draft, findings, gatekeeper, and citation report. Any block, MISMATCH, or UNVERIFIED blocks delivery.
- Every tier C claim needs a gatekeeper warning or block. Gatekeeper warnings are returned for display alongside the unchanged memo.
- Agent Plugins v1 remains routing-only and receives neither native hook nor native guard tools.
- No country-specific legal basis or minimum mode is invented; optional jurisdiction mode overrides are configuration, not legal claims.

---

### Task 1: Native pre_tool_call privacy hook

**Files:**

- Create: `hermes_bcc/privacy.py`
- Create: `tests/hermes/test_privacy.py`
- Modify: `hermes_bcc/registration.py`
- Modify: `plugin.yaml`
- Modify: `tests/hermes/test_registration.py`

**Interfaces:**

- Produces: `privacy_decision(tool_name, args, mode, jurisdiction_modes=None) -> dict | None` and `register_privacy_hook(ctx)`.
- Hook callback: `(tool_name, args, **kwargs) -> {"action": "block"|"approve", "message": str, ...} | None`.

- [x] **Step 1: Write failing privacy tests**

Cover public queries, strong DE/FR/IT/EN markers, weak marker plus client/case context, weak marker without context, nested MCP arguments, local Ollama, non-external local reads, and terminal network commands referencing a client path. Assert:

```python
assert privacy_decision('web_search', {'query': 'segreto professionale'}, 'strict')['action'] == 'block'
assert privacy_decision('web_search', {'query': 'attorney-client privilege'}, 'balanced')['action'] == 'approve'
assert privacy_decision('mcp__ollama__query', {'query': 'segreto professionale'}, 'strict') is None
```

Verify invalid modes and extraction/config exceptions fail closed for external calls, jurisdiction overrides choose the most restrictive mode, and registration declares `pre_tool_call`.

- [x] **Step 2: Run tests and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: `hermes_bcc.privacy` is missing.

- [x] **Step 3: Implement minimal native classification**

Port the existing national high-precision strong patterns and weak-plus-context behavior without adding legal claims. Recursively collect string leaves for MCP payloads. Recognize external MCP, web search/fetch, and terminal network commands; preserve the local Ollama exemption. Return:

```python
{'action': 'block', 'message': message}       # strict signal
{'action': 'approve', 'message': message, 'rule_key': tool_name}  # review required
```

Resolve mode with `ctx.get_config('privacy_mode', 'balanced')` and optional `ctx.get_config('jurisdiction_modes', {})`. Wrap classification/configuration errors in a block directive. Declare `provides_hooks: [pre_tool_call]` and register the hook.

- [x] **Step 4: Verify the native hook**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: all privacy and existing tests pass.

- [x] **Step 5: Commit the privacy hook**

```bash
git add hermes_bcc/privacy.py hermes_bcc/registration.py tests/hermes plugin.yaml
git commit -m "feat(privacy): add native egress hook"
```

### Task 2: Native delivery guard

**Files:**

- Create: `hermes_bcc/delivery.py`
- Create: `tests/hermes/test_delivery.py`
- Modify: `hermes_bcc/registration.py`
- Modify: `plugin.yaml`
- Modify: `tests/hermes/test_registration.py`

**Interfaces:**

- Produces: `delivery_guard(args) -> str` and registration of `bcc_delivery_guard`.
- Input: required `deliverable`, `findings`, `gatekeeper`, and `citation` objects.

- [x] **Step 1: Write failing delivery tests**

Use the approved UC2 fixture and exact assembled memo. Test acceptance, block flags, false delivery flags, MISMATCH/UNVERIFIED results, inconsistent citation counts, missing tier C warnings, malformed contracts, and warning preservation. Assert:

```python
result = json.loads(delivery_guard(valid_args))
assert result['delivery_allowed'] is True
assert result['warnings'][0]['id'] == 'G1'
```

- [x] **Step 2: Run tests and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: `hermes_bcc.delivery` is missing.

- [x] **Step 3: Implement contract and consistency checks**

Import `jsonschema` only inside validation so plugin import remains independent. Validate against `Deliverable`, `JurisdictionFinding`, `GatekeeperReport`, and `CitationVerification`. Recompute block/mismatch/unverified decisions from flags, results, and summary counts rather than trusting `delivery_allowed`. Require every tier C claim to appear in a warn/block gatekeeper flag. Return:

```python
{
  'delivery_allowed': not errors,
  'errors': errors,
  'warnings': gatekeeper['flags'],
}
```

Register `bcc_delivery_guard` with an OpenAI-shaped input schema and declare it in `provides_tools`.

- [x] **Step 4: Verify delivery behavior**

Run: `python3 -m unittest discover -s tests/hermes -v && npm run eval -- --case uc2`
Expected: all guard tests and UC2 golden pass.

- [x] **Step 5: Commit the delivery guard**

```bash
git add hermes_bcc/delivery.py hermes_bcc/registration.py tests/hermes plugin.yaml
git commit -m "feat(guardrails): add native delivery guard"
```

### Task 3: Orchestration and runtime enforcement

**Files:**

- Modify: `skills/intl-orchestrator/SKILL.md`
- Modify: `plugin.yaml`
- Modify: `plugin.json`
- Test: `tests/hermes/test_uc2_pipeline.py`

**Interfaces:**

- Consumes: both native tools and the exact UC2 draft.
- Produces: a checked delivery decision and visible warnings before release.

- [x] **Step 1: Write failing orchestration-policy tests**

Require the exact draft in both gate inputs, a `bcc_delivery_guard` call after both reports, `delivery_allowed: true`, display of `message_for_user` and `recommended_action`, and no release on errors. Keep routing independent of fixtures and portable behavior unchanged.

- [x] **Step 2: Run tests and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: missing native delivery-guard step.

- [x] **Step 3: Add the final native guard step**

Pass `deliverable`, all `JurisdictionFinding` objects, `GatekeeperReport`, and `CitationVerification` to `bcc_delivery_guard`. Release only when the returned `delivery_allowed` is true. Display every returned warning alongside the unchanged reviewed memo; any revision requires the complete gate sequence again. Update manifest descriptions for native privacy/delivery enforcement and portable non-equivalence.

- [x] **Step 4: Verify orchestration**

Run: `npm run check && npm run eval -- --case uc2`
Expected: all tests and the approved UC2 fixture pass.

- [x] **Step 5: Commit orchestration**

```bash
git add skills plugin.yaml plugin.json tests/hermes
git commit -m "feat(uc2): enforce native delivery decision"
```

### Task 4: Documentation and delivered-artifact probes

**Files:**

- Modify: `docs/AGENTS.md`
- Modify: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`
- Modify: `docs/agent-contracts.md`
- Modify: `CHANGELOG.md`
- Modify: `.claude/session-state.md`

- [x] **Step 1: Align documentation**

Document configuration keys, mode precedence, strong/weak limitations, local exemption, fail-closed behavior, native delivery input/output, warning display, portable non-equivalence, and no-live-source boundary.

- [x] **Step 2: Run complete verification**

```bash
npm run check
npm run eval -- --case uc2
npm run build
hermes plugins doctor dist/hermes-native --ci
hermes plugins validate dist/hermes-native --install-deps --json
hermes plugins doctor dist/agent-plugins-v1 --ci
hermes plugins validate dist/agent-plugins-v1 --json
```

Expected: all checks pass and the native manifest declares both tools plus `pre_tool_call`.

- [x] **Step 3: Probe real Hermes hook delivery**

Install `dist/hermes-native` into a temporary Hermes home, enable it with synthetic config, and invoke public pre-tool directive resolution for strict and balanced payloads. Verify strict blocks, balanced requests approval, local Ollama is exempt, and no network call occurs. Invoke the packaged delivery guard with the approved UC2 fixture and verify warnings plus blocked negative cases.

- [x] **Step 4: Commit and open review**

```bash
git add docs CHANGELOG.md .claude/session-state.md
git commit -m "docs: complete M9.5 privacy guardrails"
```

Push `dev`, open a PR into `main`, wait for Devin, address findings, and merge only when all threads are resolved and checks are clean.
