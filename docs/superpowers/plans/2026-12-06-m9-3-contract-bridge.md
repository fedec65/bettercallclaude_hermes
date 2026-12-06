# M9.3 Contract Bridge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Generate every JSON contract from `docs/agent-contracts.md` and expose operational intake/jurisdiction-routing workflows through a native Hermes delegation bridge.

**Architecture:** A Node generator converts the documented JSON examples and shared types into JSON Schema 2020-12 files. A focused Python adapter loads those schemas, dispatches one synchronous `delegate_task`, and returns either the validated raw JSON contract or an `AgentError`. Shared role skills instruct the main-session orchestrator and the isolated resolver; command skills inject their content into the CLI conversation.

**Tech Stack:** Node 22 built-ins, Python 3.11 standard library, Hermes plugin API, Hermes `hermes_yaml.safe_load`, JSON Schema 2020-12.

## Global Constraints

- Keep `.mcp.json` empty and make no live source calls.
- Native commands remain `/intl-legal` and `/intl-jurisdiction`.
- Delegated responses use raw JSON only because Hermes `output_schema` rejects prose and fences.
- Non-delegated responses carry exactly one `json bcc-contract` fence; prose is never parsed.
- `schema_valid: false`, missing results, malformed JSON, and wrong contract identities become `AgentError` with code `contract_unfulfillable`.
- Children receive complete `goal` and `context`, run synchronously, and never ask the user questions.
- Resolver forecasts use only supplied facts and installed packs. With no packs or MCP sources, use `pack.level: none`, `coverage_tier_expected: C`, and `mcp_sources: []`.
- M9.3 performs intake and jurisdiction routing only. Legal research, legal conclusions, citation verification, and final legal deliverables wait for later milestones.
- Portable builds omit the native orchestrator, select the resolver through the qualified name advertised for the same package, and wait for blocking clarifications before emitting a contract.
- Shared `FactRef` and `DocumentRef` patterns identify arbitrary ordered facts and documents; sample IDs are not enums.

## Assumptions

- Inline execution on the existing `dev` branch is authorized by the user's direct M9.3 request; no subagents or additional worktree are needed.
- CLI command handlers use public `ctx.inject_message`. If a gateway rejects injection, the command returns an explicit skill-loading instruction rather than claiming execution.
- The `skill_view` response exposes `skill_dir`; installed package resources are resolved relative to that path or through the native bridge.

---

### Task 1: Generate and synchronize JSON Schemas

**Files:**

- Create: `scripts/lib/contracts.mjs`
- Create: `scripts/generate-contracts.mjs`
- Create: `tests/scripts/contracts.test.mjs`
- Create: `schemas/*.schema.json`
- Modify: `scripts/validate.mjs`
- Modify: `package.json`

**Interfaces:**

- Consumes: `docs/agent-contracts.md` JSON examples and shared `$defs`.
- Produces: `generateContractSchemas(rootDir)` returning `Map<string, object>`; `writeContractSchemas(rootDir)`; `validateContractSchemas(rootDir)` returning string errors.

- [x] **Step 1: Write failing generator tests**

```javascript
const schemas = generateContractSchemas(PROJECT_ROOT);
assert.equal(schemas.size, 10);
const resolution = schemas.get('JurisdictionResolution');
assert.equal(resolution.$schema, 'https://json-schema.org/draft/2020-12/schema');
assert.equal(resolution.properties.contract.const, 'JurisdictionResolution');
assert.equal(resolution.properties.version.const, '0.1');
assert.deepEqual(resolution.$defs.CoverageTier.enum, ['A', 'B', 'C']);
assert.ok(resolution.required.includes('jurisdictions'));
```

Also test that `MatterIntake` requires only its documented envelope and intake fields, `Deliverable` embeds its `ConflictOfLawsAnalysis` and `SourceRecord` definitions, and `validateContractSchemas` reports a stale generated file.

- [x] **Step 2: Run the tests and verify RED**

Run: `node --test tests/scripts/contracts.test.mjs`
Expected: module-not-found failure because `scripts/lib/contracts.mjs` does not exist.

- [x] **Step 3: Implement deterministic generation**

Extract the shared `$defs` block and each numbered contract heading's JSON example. Recursively convert values to schemas: objects become typed properties with required children, arrays receive item schemas, known shared types become local `$ref` values, unions become `anyOf`, and the documented integer range and date/date-time/URI formats remain explicit. Use `const` only for `contract`, `version`, and known fixed `agent` values. Set `additionalProperties: true`. Embed referenced contract definitions so every file validates without an external resolver.

```javascript
const match = source.match(/^## \d+\. `([A-Za-z]+)`[\s\S]*?```json\r?\n([\s\S]*?)```/m);
schema.properties.contract = { const: contractName };
schema.properties.version = { const: '0.1' };
```

Write lowercase kebab-case filenames with two-space JSON and a trailing newline. Add `generate:contracts`; `validateContractSchemas` compares exact generated content without modifying files.

- [x] **Step 4: Generate files and verify GREEN**

Run: `node scripts/generate-contracts.mjs && node --test tests/scripts/contracts.test.mjs`
Expected: all contract tests pass and ten schema files exist.

- [x] **Step 5: Commit the generator**

```bash
git add scripts/lib/contracts.mjs scripts/generate-contracts.mjs tests/scripts/contracts.test.mjs schemas package.json scripts/validate.mjs
git commit -m "feat(contracts): generate JSON Schemas"
```

### Task 2: Add the native delegation bridge

**Files:**

- Create: `hermes_bcc/contracts.py`
- Create: `tests/hermes/test_contracts.py`
- Modify: `hermes_bcc/registration.py`
- Modify: `tests/hermes/test_registration.py`
- Modify: `pyproject.toml`

**Interfaces:**

- Produces: `load_contract_schema(name)`, `build_delegation_task(name, goal, context)`, `parse_contract_text(text)`, `parse_delegated_result(result, name, run_id, agent)`, and `register_contract_tool(ctx)`.
- Tool: `bcc_delegate_contract({contract, goal, context, run_id, agent}, parent_agent=None) -> str`.

- [x] **Step 1: Write failing bridge tests**

```python
task = build_delegation_task('JurisdictionResolution', 'Resolve jurisdictions', intake_json)
assert task['goal'] == 'Resolve jurisdictions'
assert task['context'] == intake_json
assert task['background'] is False
assert task['output_schema']['properties']['contract']['const'] == 'JurisdictionResolution'
```

Test fenced parsing with exactly one `bcc-contract`, rejection of prose-only or duplicate blocks, raw JSON acceptance only when `schema_valid is True`, and `AgentError` for `schema_valid: False` even when the summary contains a tempting JSON object. Test the registered tool resolves the active parent, calls public synchronous `delegate_task`, and returns a JSON string.

- [x] **Step 2: Run the tests and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: module-not-found failure for `hermes_bcc.contracts`.

- [x] **Step 3: Implement the bridge and register one tool**

Use `Path(__file__).resolve().parent.parent / 'schemas'`. Parse only exact raw JSON for delegated results and only ` ```json bcc-contract ` blocks for other agent responses. Validate fenced payloads with `jsonschema` imported inside the validation function; unavailable validation fails closed without affecting plugin import. Never parse an invalid delegated summary.

```python
task = {
    'goal': goal,
    'context': context,
    'background': False,
    'output_schema': load_contract_schema(contract_name),
}
parent_agent = parent_agent or get_active_subagent_parent()
raw = delegate_task(**task, parent_agent=parent_agent)
```

Register an OpenAI-shaped tool schema with required `contract`, `goal`, `context`, `run_id`, and `agent`. Decode Hermes's `results` array and return one contract as JSON. Add `jsonschema>=4.24,<5` to optional test dependencies.

- [x] **Step 4: Run the tests and verify GREEN**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: all existing and new Python tests pass.

- [x] **Step 5: Commit the bridge**

```bash
git add hermes_bcc/contracts.py hermes_bcc/registration.py tests/hermes pyproject.toml
git commit -m "feat(hermes): add contract delegation bridge"
```

### Task 3: Activate role skills and commands

**Files:**

- Create: `skills/intl-orchestrator/SKILL.md`
- Create: `skills/jurisdiction-resolver/SKILL.md`
- Modify: `skills/intl-legal/SKILL.md`
- Modify: `skills/intl-jurisdiction/SKILL.md`
- Modify: `hermes_bcc/commands.py`
- Modify: `tests/hermes/test_registration.py`
- Modify: `tests/hermes/test_contracts.py`

**Interfaces:**

- Consumes: `bcc_delegate_contract` and `skill_view('bettercallclaude-international:<skill>')`.
- Produces: main-session `MatterIntake`, delegated `JurisdictionResolution`, blocking missing-information handling, and explicit M9.4 boundaries.

- [x] **Step 1: Write failing activation tests**

Assert all four skills register with accurate descriptions. Invoke each command with a synthetic question and assert `ctx.inject_message` receives the selected skill content plus the question. Assert empty arguments and rejected injection produce explicit guidance and no legal-analysis claim. Extract each role skill's documented contract example and validate it with the bridge.

- [x] **Step 2: Run the tests and verify RED**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: missing role skills and missing injection surface cause failures.

- [x] **Step 3: Write operational prompts and command injection**

The orchestrator creates an anonymized `MatterIntake`, loads no country facts, calls `bcc_delegate_contract` for `JurisdictionResolution`, asks the user when a blocking `missing_information` item exists, and otherwise presents only routing results and the M9.4 boundary. The resolver uses only provided facts, returns raw JSON when delegated, returns prose plus one `bcc-contract` when direct, and applies the contract's conflict-analysis rule.

Each role prompt includes its required contract fields and one valid example. Command handlers read the shared skill file and call:

```python
accepted = ctx.inject_message(invocation_text)
return None if accepted else fallback_instructions
```

- [x] **Step 4: Run activation tests and verify GREEN**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: all Python tests pass, including prompt examples and command injection.

- [x] **Step 5: Commit the workflows**

```bash
git add skills hermes_bcc/commands.py tests/hermes
git commit -m "feat(hermes): activate routing role skills"
```

### Task 4: Documentation and full verification

**Files:**

- Modify: `docs/AGENTS.md`
- Modify: `docs/agent-contracts.md`
- Modify: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`
- Modify: `CHANGELOG.md`
- Modify: `.claude/session-state.md`

- [x] **Step 1: Align documentation**

Record schema generation commands, raw delegated JSON versus fenced direct output, the native tool contract, the four registered skills, CLI command injection, and the remaining M9.4/M9.5 boundaries. Do not describe portable Agent Plugins v1 as providing native enforcement.

- [x] **Step 2: Run all project and artifact checks**

```bash
npm run check
npm run build
hermes plugins doctor dist/hermes-native --ci
hermes plugins validate dist/hermes-native --install-deps --json
hermes plugins doctor dist/agent-plugins-v1 --ci
hermes plugins validate dist/agent-plugins-v1 --json
```

Expected: 11 or more Node tests, 10 or more Python tests, zero lint/validation errors, and both Hermes formats valid with empty warning arrays.

- [x] **Step 3: Exercise the delivered artifact**

Run the registration probe against `dist/hermes-native`, confirm `bcc_delegate_contract`, all four skills, and both commands, and invoke a mocked delegation through the packaged tool. Confirm no MCP server is configured and no live legal request is made.

- [x] **Step 4: Commit M9.3 completion**

```bash
git add docs CHANGELOG.md .claude/session-state.md
git commit -m "docs: complete M9.3 contract workflows"
```
