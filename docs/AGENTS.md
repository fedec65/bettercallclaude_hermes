# AGENTS.md — BetterCallClaude International

Guidance for AI coding agents (Kimi Code, Claude Code, Codex, others) working in this repository.
Read this file fully before making changes. Subdirectories may contain their own AGENTS.md with narrower rules; the nearest one wins.

## 1. What this project is

`bettercallclaude-international` is an open-source **legal AI plugin**: a team of agents, skills and MCP connections that answers legal questions across jurisdictions worldwide, always stating how well each jurisdiction is covered by primary sources.

It is part of the BetterCallClaude ecosystem (Swiss, Italian and Spanish editions already exist). Maintainer: BetterCallClaude Associazione (Swiss non-profit).

**Product spec:** `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` — the source of truth for *what* to build.
**Agent contracts:** `docs/agent-contracts.md` — the source of truth for *what agents pass to each other*.
If code and spec disagree, stop and ask; do not silently pick one.

Most of this repository is **Markdown prompts** (agents, skills, country packs), not application code. Treat prompt files with the same rigour as code: they are versioned, reviewed and tested.

## 2. Targets and formats

The plugin is built *with* Kimi Code and ships in two distribution artifacts from the same shared sources (skills and country packs). The **native Hermes plugin** is the primary target: full orchestration, contract-enforced delegation, privacy enforcement and live retrieval. Hosts that read the portable **Agent Plugins v1** format get a reduced, routing-only package.

A Claude Code / Claude Desktop target (`.claude-plugin/`, `agents/`, `hooks/`) was part of the original design; those directories are not in the tree and nothing Claude-specific ships today. §2.1 keeps that layout as the historical reference for naming and frontmatter conventions.

### 2.1 Claude plugin layout (historical — designed, never shipped)

```text
.claude-plugin/plugin.json     # name, version, description, author, license
.mcp.json                      # MCP servers (Streamable HTTP or stdio; never SSE)
agents/<agent-name>.md         # one subagent per file
skills/<skill-name>/SKILL.md   # one skill per folder (+ references/, scripts/, templates/)
hooks/hooks.json               # hook registration (PreToolUse privacy routing)
hooks/scripts/                 # hook implementations
```

Agent file frontmatter:

```yaml
---
name: conflict-of-laws-agent          # kebab-case, unique, matches filename
description: One sentence: what it does and WHEN to use it. Include "Do NOT use for: ...".
tools: Read, Grep, Glob, WebFetch     # least privilege; list MCP tools explicitly when needed
model: inherit
---
```

Skill frontmatter:

```yaml
---
name: intl-conflict                   # kebab-case, matches folder name
description: When to trigger and when NOT to trigger. This text decides activation — write it carefully.
---
```

User-facing commands are skills (Skills 2.0 style). The namespace prefix is applied by the host (`bettercallclaude-international:<skill>`).

### 2.2 Agent Plugins v1 layout (secondary)

`plugin.json` (root) + `skills/` + `mcp.json` (root). Only skills and MCP servers are portable; agents and hooks are **not**. Keep the root `mcp.json` in sync with `.mcp.json` (script: see §5). The portable package does not provide native privacy enforcement and MUST NOT be presented as equivalent to the Claude or native Hermes plugin. In M9.3 it omits `intl-orchestrator` and uses direct, current-session jurisdiction routing with one `bcc-contract` block, without native delegation or schema enforcement. Portable instructions resolve the generated skill namespace advertised by `skills_list()` for the same package and ask blocking questions before emitting the contract.

### 2.3 Native Hermes layout (secondary)

```text
plugin.yaml                  # native Hermes manifest
__init__.py                  # registers shared skills, commands and hooks
hermes_bcc/                  # Hermes-only adapter; legal content stays shared
pyproject.toml               # bounded Python dependencies for the adapter: jsonschema (the contract-schema validator Hermes and the delivery guard run at runtime)
```

The native adapter registers the shared skills, hyphenated slash commands, the `bcc_delegate_contract` bridge, the `bcc_delivery_guard` tool and the blocking `pre_tool_call` privacy hook. Multi-agent workflows run from the main session through `bcc_delegate_contract`, which calls synchronous `delegate_task` with contract JSON Schemas as `output_schema`; an invalid delegated result is an `AgentError`, never a contract.

Native Hermes commands use hyphenated names (`/intl-legal`, `/intl-jurisdiction`). Telegram menus expose underscores (`/intl_legal`, `/intl_jurisdiction`). Do not use colon names such as `/intl:legal` as canonical native commands: they work in the CLI but are rewritten inconsistently by gateway menus.

Build native Hermes and Agent Plugins v1 as **separate distribution artifacts** from the same shared sources. Hermes discovery gives `plugin.yaml` precedence over a sibling `plugin.json`; a dual-manifest directory does not expose both variants.

`npm run build` recreates `dist/hermes-native/` and `dist/agent-plugins-v1/`. Run Hermes doctor and validation against these generated directories, never against the repository root.

M9.3 registers `intl-legal`, `intl-jurisdiction`, `intl-orchestrator`, and `jurisdiction-resolver`. Native CLI commands inject the shared command skill into the main conversation through `ctx.inject_message`; hosts that reject injection receive an explicit `skill_view` fallback. M9.4 adds `intl-legal-researcher`, `conflict-of-laws-agent`, `civil-law-expert`, `adversary`, `local-counsel-gatekeeper`, `intl-citation-specialist`, and `intl-summarizer` for the native fixture-only UC2 workflow. Live sources remain disabled and the portable package remains routing-only.

## 3. Repository map

```text
.mcp.json                  MCP endpoint catalog (CH/IT/ES HTTP sources; root mcp.json is generated from it)
# The Claude layout (.claude-plugin/, agents/, hooks/) was designed but never shipped — not in the tree.
plugin.yaml              Native Hermes manifest (separate native artifact)
__init__.py              Native Hermes registration entry point
hermes_bcc/              Native Hermes adapter
plugin.json              Agent Plugins v1 manifest (separate portable artifact)
skills/                  Commands and cross-cutting skills (spec §6)
packs/<iso-code>/        Country packs (spec §7) — e.g. packs/de/, packs/us-de/ (Delaware)
mcp/                     MCP source registry: sources.json + schema, candidate/packaged lifecycle (M11)
docs/                    Product spec, agent contracts and architecture
schemas/                 GENERATED — JSON Schema copies of docs/agent-contracts.md; JurisdictionResolution.mcp_sources enumerates the packaged ids from mcp/sources.json
docs/coverage-matrix.md  GENERATED — do not edit by hand
dist/hermes-native/     GENERATED — native Hermes artifact, committed at each release (the Hermes plugin catalog pins a commit and installs this subtree via subdir)
dist/agent-plugins-v1/  GENERATED — portable Agent Plugins v1 artifact
fixtures/uc2/           Packaged native-only UC2 source and stage data
tests/hermes/            Native adapter unit tests
tests/scripts/           Build and validation unit tests
tests/golden/            Golden legal test cases (see §7)
scripts/                 Build, validation and generation scripts
```

## 4. Reference implementation

The Swiss edition is the reference for style and structure. When creating an agent or skill, first look at its Swiss equivalent and follow the same pattern:

| New here | Reference in Swiss edition |
|---|---|
| `intl-legal-researcher` | `swiss-legal-researcher` |
| `intl-citation-specialist` | `citation-specialist` |
| advocate / adversary / judicial analyst | `swiss-legal-advocate`, `swiss-legal-adversary`, `swiss-judicial-analyst` |
| `intl-orchestrator` | `swiss-legal-workflow-orchestrator` + `legal` skill |
| privacy hook | `privacy-routing` skill + hook |
| output conventions | `output-conventions` skill |

Path of the Swiss edition on this machine: `TODO: ../bettercallclaude/` (read-only — never modify it from this repo).

## 5. Commands

```bash
npm install                      # install tooling (Node >= 22)
npm run build                    # recreate dist/hermes-native and dist/agent-plugins-v1
npm run lint                     # markdownlint + frontmatter validation
npm run validate                 # validate manifests, skills and an isolated package build
npm run sync:mcp                 # regenerate root mcp.json from .mcp.json
npm run generate:contracts       # regenerate schemas/ from docs/agent-contracts.md and the packaged registry (mcp/sources.json)
npm test                         # Node unit tests for build and validation scripts
npm run test:hermes              # Python unit tests for native registration and contracts
npm run check                    # lint + validation + all unit tests
npm run eval -- --case uc2      # run one offline golden fixture and report its review_status
npm run eval                     # evaluate every golden and write dist/evaluation-report.json
npm run package                  # build, evaluate and create the release archives in dist/release/
npm run release:check            # lint + validation + tests + release validation + packaging
claude plugin validate .         # Claude plugin validation, if the CLI is available
claude --plugin-dir .            # load the plugin locally in Claude Code for manual testing
```

`npm run eval -- --case uc2` runs the offline UC2 golden fixture and reports its `review_status`. Deliverable validation uses the declared Ajv 2020-12 dev dependency and does not require Python. `npm run coverage` regenerates `docs/coverage-matrix.md` from pack metadata. Normal validation permits explicitly marked unreviewed packs; `BCC_RELEASE=1 npm run validate` rejects them. M9.6 adds ten expert/reused roles, six commands, ten packs, and eighteen existing CH/IT/ES HTTP sources. Native sources are privacy-guarded; portable MCP is always empty and its root-skill catalog remains routing-only. Live native retrieval uses only `bcc_research_query` with explicit `confirmed_no_client_data` and no client/fact/document fields; the hook blocks direct tool calls under packaged servers' Hermes-normalized `mcp__<server>__` prefixes (custom aliases and non-MCP egress are outside that prefix block). Matter storage defaults to the active profile's plugin data directory (`settings.reviewers` is the profile-local reviewer allowlist; `BCC_MATTER_DIR` and `BCC_ATTORNEYS` are optional explicit cross-profile shared overrides). A bundled source is only a catalog entry: the operator must also configure `mcp_servers.<name>.url` and add the source to `plugins.entries.bettercallclaude-international.mcp_allowlist` for a flat install; categorized installs use the effective `ctx.plugin_id`. Missing connections or grants return `source_unavailable` with setup guidance. Identifiable validation failures tell the caller to correct the request or arguments. Authentication and denied approval preserve Hermes's operator-action guidance; unknown envelopes receive neutral review guidance without a blind retry. M11 validates `mcp/sources.json` against `mcp/sources.schema.json`, exposes read-only `bcc_source_select`, packages the source catalog only in the native artifact, and keeps candidate/pending sources out of live retrieval until technical and jurist review are complete; Lawve is method-only external content.

M9.7 adds a measurable offline evaluation and a reproducible release candidate. `npm run eval` evaluates every golden in `tests/golden/` and writes `dist/evaluation-report.json` with the §15 technical metrics: verified citation accuracy (target ≥ 0.95), correct coverage tiers (≥ 0.90), correct cross-border applicable law (≥ 0.85) and tier C claims without a matching gatekeeper flag (0). A metric without eligible samples is reported as `not_measured`, never as 100 %. The report separates `technical_status` from `mvp_success_status`: pilot adoption has no repository data source, so it stays `not_measured` and the MVP success target stays `not_established`. `npm run package` builds fresh artifacts, evaluates all goldens, and writes `dist/release/` with deterministic native and portable `.tar.gz` archives (fixed USTAR metadata, one top-level directory, no timestamps), `evaluation-report.json`, `release-manifest.json` and `SHA256SUMS`. Packaging fails closed: a failed threshold, a golden that is not `approved`, unreviewed pack content, a plugin manifest that disagrees with the package metadata, an unsafe archive path or a checksum error leaves no release directory. `npm run release:check` invalidates any existing release candidate before it validates, so a failed run never leaves a stale candidate behind. Identical inputs produce byte-identical outputs. A passing technical gate does not authorize merge, tagging, publication or deployment. Because the Hermes plugin catalog installs `dist/hermes-native/` from the repository tree at a pinned commit, each release also commits the freshly built `dist/hermes-native/` (and a stale committed copy shows up as a git diff after `npm run build`).

Run `npm run check` before declaring any task done. For Hermes changes, also run:

```bash
hermes plugins doctor dist/hermes-native --ci
hermes plugins validate dist/hermes-native --install-deps
hermes plugins validate dist/agent-plugins-v1
```

## 6. Conventions

### 6.1 Naming

- Files, agents, skills: `kebab-case`. Agent name = filename without `.md`. Skill name = folder name.
- Country packs: ISO 3166-1 alpha-2 lowercase (`de`, `fr`); sub-state with suffix (`us-de`, `us-ny`, `de-by`, `ae-ad`).
- Prefix new international components with `intl-` when a national edition has a same-named component.

### 6.2 Language

- Prompts, code, comments, commit messages: **English**.
- Legal terms stay in the original language with an English gloss on first use: *Anwaltsgeheimnis (attorney–client secrecy)*.
- Agents answer in the **user's language**; quoted sources stay in the original language.

### 6.3 Writing agent and skill prompts

- State role, inputs, outputs, procedure, and "Do NOT" boundaries.
- Every agent's output MUST conform to its contract in `docs/agent-contracts.md`. Reference the contract by name in the prompt and include one valid example.
- Never hard-code legal content that belongs in a country pack. Agents reason by **legal family**; country specifics are loaded from `packs/`.
- Never instruct an agent to state law it has not retrieved. Unretrieved = coverage tier C (see contracts).
- Keep each SKILL.md under ~500 lines; move detail to `references/`.

### 6.4 Country packs

- Structure: `SKILL.md` + `references/{sources,courts,citation,procedure,privilege,glossary}.md`.
- Every factual statement in a pack (court names, citation formats, limitation periods, URLs) needs a source URL and a `verified:` date, and must be reviewed by a human jurist before merge. Mark unreviewed content with `<!-- UNREVIEWED -->`; `npm run validate` must fail on it in release builds.
- `packs/de/` is the hand-written reference pack. Copy its structure for new packs.

### 6.5 MCP servers

- Live sources are Streamable HTTP endpoints operated outside this repository (e.g. `mcp.bettercallclaude.ch`, `mcp.bettercallclaude.es`, `mcp-italia.bettercallclaude.ch`); do not modify them (§10). No SSE.
- `mcp/` in this repo holds the source registry (`sources.json` + schema): every native source with a uniform candidate/packaged lifecycle and review state. `bcc_source_select` reads it; `bcc_research_query` enforces it.
- Unit tests never call live APIs; they use inline payloads and the approved offline goldens.

## 7. Testing and definition of done

A task is done only when:

1. `npm run check` passes, plus the Hermes artifact checks in §5 for native or packaging changes.
2. Every new or changed agent has at least one example in `tests/golden/` exercising it, and its output validates against its contract.
3. Golden cases touching the change still pass (`npm run eval`), or failures are explained in the PR.
4. `docs/coverage-matrix.md` is regenerated if packs or MCP config changed.
5. The CHANGELOG has an entry.

Golden cases (`tests/golden/<id>.yaml`) are written or validated by lawyers. **Never edit expected outcomes in a golden case to make a test pass.** If you think a golden case is wrong, report it.

## 8. Safety, privacy and legal guardrails (non-negotiable)

- **Coverage tier on every answer**, per jurisdiction (A / B / C). Tier C claims always carry a local-counsel flag.
- **citation-content-verify is mandatory** before any deliverable. MISMATCH or UNVERIFIED blocks automatic delivery.
- **No client data to third-party sources.** Queries to Lawstronaut, CourtListener and other external MCP servers contain legal concepts only — never names, facts or documents of a client. The privacy hook enforces this; do not weaken, bypass or disable it.
- Privacy modes `strict / balanced / cloud` behave as in the national editions; with multiple jurisdictions the **most restrictive** profile applies.
- In Islamic-law–influenced systems, always separate state positive law from religious principles.
- Disclaimers: the plugin is a research tool, not legal advice. Do not write prompts that make agents present output as legal advice.

## 9. Secrets and credentials

- Credentials live in `.env` (git-ignored) or host secret stores. Never commit tokens, never print them in logs or test output.
- Variables: `LAWSTRONAUT_TOKEN`, `LAWSTRONAUT_ENDPOINT`, `COURTLISTENER_API_TOKEN`, `RAILWAY_TOKEN` (deploy only). Document new ones in `.env.example`.
- `.mcp.json` references secrets via environment variables only.

## 10. What NOT to do

- Do not modify the national editions (Swiss, Italian, Spanish) or the production MCP servers at `mcp.bettercallclaude.ch` / `mcp-italia.bettercallclaude.ch`.
- Do not deploy anything to production; deploys are done by the maintainer.
- Do not add new external data sources or MCP servers without updating spec §9 and asking first.
- Do not invent legal facts, citations, court names or URLs — in prompts, packs, fixtures or tests.
- Do not change the agent contracts without updating `docs/agent-contracts.md` and every consumer in the same change.
- Do not rename agents, skills or commands that are already released.

## 11. Working style

- Start each milestone in plan mode: read the relevant spec section and contracts, propose a plan, wait for approval.
- Small, reviewable changes; one milestone per branch (`feat/m<N>-<slug>`).
- Commit messages: Conventional Commits (`feat(resolver): ...`, `fix(pack-de): ...`).
- When unsure about a legal point, leave a `<!-- QUESTION: ... -->` and ask, instead of guessing.

## 12. Milestones

| # | Milestone | Spec |
|---|---|---|
| M1 | Plugin scaffold, manifests, validation scripts, CI | §12–13 |
| M2 | Lawstronaut MCP wrapper + fixtures + `SourceRecord` normalisation | §9 |
| M3 | `jurisdiction-resolver` + `intl-orchestrator` (`/intl:legal`, `/intl:jurisdiction`) | §4–6 |
| M4 | `conflict-of-laws-agent` (`/intl:conflict`) | §5 |
| M5 | Reference pack `packs/de/`, then UK, US, FR light packs | §7 |
| M6 | Guardrails: coverage tier, `local-counsel-gatekeeper`, citation verification | §8, §11 |
| M7 | Privacy hook with jurisdiction profiles | §10 |
| M8 | Golden-set eval harness (reuse `legal-goal` / `legal-loop`) | §15 |
| M9.1 | Hermes documentation alignment + native/portable discovery and command spike | §12–14 |
| M9.2 | Native Hermes and Agent Plugins v1 scaffolds + validation | §12–13 |
| M9.3 | Contract bridge + Hermes role skills | §4–6 |
| M9.4 | UC2 end-to-end vertical slice | §4–8, Appendix A |
| M9.5 | Native privacy hook + delivery guardrails | §10–11 |
| M9.6 | International MVP expansion on Hermes | §5–9, §14 |
| M9.7 | Evaluation, packaging and release | §12, §15 |
