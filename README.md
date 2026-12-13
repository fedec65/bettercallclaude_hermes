# BetterCallClaude International

An open-source legal AI plugin for **international legal work**: one team of agents that answers questions across jurisdictions and always states how well each jurisdiction is covered by primary sources.

The plugin ships in two independent distribution artifacts:

| Artifact | Folder | What it gives you |
|---|---|---|
| **Native Hermes plugin** | `dist/hermes-native/` | Full orchestration, contract-enforced agent hand-off, live source retrieval through a privacy-guarded tool, and a fail-closed privacy hook |
| **Portable Agent Plugins v1 package** | `dist/agent-plugins-v1/` | A reduced, routing-only package: intake, jurisdiction resolution and the shared skills. No MCP servers, no native enforcement, no hooks |

> This is a research tool. It is not legal advice, and it does not replace counsel licensed in the jurisdiction at hand.

## What's new

### v0.1.6 — the selective MCP source registry

- A validated source registry (`mcp/sources.json` + JSON Schema) now describes every native MCP source with a uniform lifecycle — `candidate` vs `packaged`, `technical_review`, `legal_review` — for all fifteen country packs. `npm run validate` enforces registry/endpoint coherence, and release packaging refuses archives with unreviewed sources.
- New read-only tool `bcc_source_select`: given jurisdiction codes and an intent, it reports configured, candidate, limited and unavailable jurisdictions and the eligible source list — without any network call. It accepts every intake intent, including `conflict`, `adversarial` and `coverage`.
- Nine national MCP candidates (CourtListener, GovInfo, openlaw, Légifrance/Judilibre, rechtsinformationen.bund.de, Dutch Law MCP, Lawstronaut, OpenSanctions, GLEIF) are catalogued as discovery metadata — approved by the maintainer as jurist on 2026-12-13, not activated, no endpoint invented. Packs without a verified candidate honestly stay without a configured source.
- Court of Arbitration for Sport jurisprudence moves behind an explicit `sports_arbitration` capability: it is never offered as generic national case law, and sports-arbitration matters request it explicitly.
- Lawve (`https://mcp.lawve.ai/mcp`) is catalogued as a candidate OAuth method library with exactly two read-only tools; its results are external workflow methods, never legal evidence and never a coverage-tier upgrade. Legal review approved 2026-12-13; activation is blocked on a provider-side fix — its OAuth metadata fails RFC 8414 issuer validation (trailing-slash mismatch).

### v0.1.5 — let a Hermes agent install it

- The README now tells an operator how to have a **Hermes agent install the plugin on their behalf**: the commands are given verbatim, together with the two things that surprise people — the install needs `--force` (Hermes' install scan reads this repository, including its own design documents), and a plugin installed while a session is running does not expose its tools to that session, so a new session or a gateway restart is needed.
- The catalog counts are refreshed: 30 shared skills and 15 country packs, 45 registered skills in total.

### v0.1.4 — the model requirement and the per-model benchmark

- The README now states the model requirement for the multi-agent pipeline and how an operator pins a different model for the delegated children (`delegation.model` / `delegation.provider` in the Hermes `config.yaml`): the plugin never selects a model, and every delegated child inherits the model of the session that started it.
- `docs/model-benchmark.md` records the first per-model evidence the product specification asks for. The strong model ran the delegated pipeline (18 delegations, 13 accepted, 5 refused fail-closed); the weaker local model satisfied the same output contract without delegating a single stage. Both ended with a valid deliverable the delivery guard accepted: the models differ in process adherence, not in output validity.

### v0.1.3 — the five light country packs

- New light packs for the Netherlands (`nl`), Austria (`at`), Belgium (`be`), Singapore (`sg`) and the United Arab Emirates (`ae`). Each one lists the official source registries and states that only retrieved records may be used: no local legal fact, `light` level, `C` default tier.
- The jurisdiction resolver can select these countries, and the generated coverage matrix now lists all fifteen packs with their legal family, languages, configured sources and review status.
- The five Fase 2 MCP source targets (Légifrance/Judilibre, rechtsinformationen.bund.de, GovInfo, OpenSanctions, GLEIF) are documented with the verification status of each official portal. The servers themselves are operator-provided and are not part of this release.

### v0.1.2 — the Fase 2 commands

- `/intl-compare` — comparative analysis as one table row per country, with the legal family, the rule for the compared question, the source reference, the coverage tier and the local-counsel flag. No row without a retrieved source or an explicit tier C forecast.
- `/intl-horizon` — regulatory watch as dated entries that distinguish a proposal from an adopted text, with the scope asked for rather than invented, and `source_unavailable` with the operator guidance when no permitted source is configured.
- `/intl-draft` — drafting from validated content only, with placeholders for every party and fact, the requested summary length (`--short`, `--medium`, `--long`), and the gatekeeper, citation and delivery gates run on the exact draft before any draft text is shown.

Each command is a thin native wrapper over an existing role skill: no new contract was introduced, the `json bcc-contract` rule and the delivery gates are unchanged, and the portable package stays routing-only.

### v0.1.1 — the skills matched to the contract

- The orchestrator and intake skills state the allowed `AgentError` codes and the single-`json bcc-contract`-block rule, so a live agent cannot emit a code the contract schema rejects; a regression test keeps the prompt and the schema in sync.
- The output rule applies to the outcome of the selected workflow: a run that recovers, for example by degrading to tier C, emits its final outcome, and `AgentError` is reserved for a failure that ends the workflow without a valid outcome.
- README: the verified Hermes install path (the artifact as a git source), the 27 shared skills, the post-install checks, and the shared plugin id that makes the native and portable artifacts mutually exclusive in one Hermes profile.

The light country packs NL, AT, BE, SG and AE were reviewed by the maintainer as jurist and ship from v0.1.3; the additional MCP sources are documented in the product specification and their servers remain operator-provided.

## Requirements

- Node.js **>= 22** — build and validation tooling
- Python **>= 3.11** — native Hermes adapter
- Hermes **>= 0.21.6** — for the native plugin only
- **A Claude-class model** for the multi-agent pipeline — the plugin pins no model, and every delegated stage inherits the model of the session that started it

### Model and delegation

The native plugin never selects a model: the main session runs on the model the operator configured in Hermes, and each delegated child inherits it. Only the orchestration quality depends on that choice — the contract enforcement, the privacy hook, the delivery gates and the coverage tiers are model-independent.

An operator can run the session on one model and the delegated children on another by pinning `delegation.model` (and `delegation.provider`) in the Hermes `config.yaml`. Benchmark a model before enabling it on a multi-agent pipeline: a weaker model may return a delegated output that does not satisfy the contract, and the bridge correctly turns that into an `AgentError` instead of a fabricated contract.

## Install

### 1. Native Hermes plugin (recommended)

```bash
git clone https://github.com/fedec65/bettercallclaude_hermes.git
cd bettercallclaude_hermes
npm install
npm run build
```

`npm run build` recreates `dist/hermes-native/` and `dist/agent-plugins-v1/`. Never point Hermes at the repository root: it carries both manifests and Hermes gives precedence to one of them.

Validate the generated artifact exactly as it will be installed:

```bash
hermes plugins validate dist/hermes-native --install-deps
hermes plugins doctor dist/hermes-native --ci
```

Then install it. Hermes installs from a git source, so the artifact has to be a git repository:

```bash
cd dist/hermes-native
git init -q && git add -A && git commit -qm "bettercallclaude-international release"
hermes plugins install "file://$PWD" --enable --yes-deps
```

`--yes-deps` answers the Python dependency consent automatically; without it the install asks.

The same works from a downloaded release archive, where `<version>` is the version you downloaded:

```bash
mkdir bcc-plugin
tar -xzf bettercallclaude-international-hermes-native-<version>.tar.gz -C bcc-plugin --strip-components=1
cd bcc-plugin && git init -q && git add -A && git commit -qm "bettercallclaude-international release"
hermes plugins install "file://$PWD" --enable --yes-deps
```

Installing the repository root directly is possible but needs `--force`: Hermes' install scan flags 24 findings in this repository's own design documents, so `hermes plugins install https://github.com/fedec65/bettercallclaude_hermes.git` is blocked. The artifact route above installs the same plugin (45 skills, 3 tools, 1 hook) without overriding a security check.

### Let a Hermes agent install it

The plugin is not in the Hermes curated catalog, so there is no catalogue card to click. A Hermes agent with terminal access can install it on your behalf — ask it to run:

```bash
hermes plugins install https://github.com/fedec65/bettercallclaude_hermes.git --force --enable --yes-deps
hermes gateway restart
```

Then open a new session: a plugin installed while a session is running does not expose its tools to that session.

`--force` is needed because the install scan reads the whole repository, and this one carries its own design documents and plans as prose. The artifact route above is the scan-clean alternative and installs the same plugin without any override.

After installation, confirm what Hermes actually registered:

```bash
hermes plugins list
hermes plugins show bettercallclaude-international
hermes plugins doctor ~/.hermes/plugins/bettercallclaude-international --ci
```

`show` reports the installed key, status and source; `doctor` reports the runtime registrations (3 tools, 1 hook). `hermes plugins capabilities` is **not** a check for this plugin: the manifest declares its tools and hooks through `provides_tools` / `provides_hooks`, which the capability-consent view does not read.

### 2. Portable Agent Plugins v1 package

The portable package contains `plugin.json`, three shared skills (`intl-legal`, `intl-jurisdiction`, `jurisdiction-resolver`), the country packs and an **empty** `mcp.json`. Hosts that read Agent Plugins v1 can install it directly; Hermes installs portable packages disabled, so enable it explicitly afterwards.

Portable mode is intentionally reduced: it routes and explains coverage, but it cannot delegate between agents, enforce output schemas, or apply the native privacy hook.

Both artifacts declare the same plugin name (`bettercallclaude-international`), so Hermes gives them the same plugin key: **one Hermes profile holds the native plugin or the portable package, never both**. Installing one over the other replaces it without a warning. The portable package also registers its three skills under a generated namespace (`agent-plugin-bettercallclaude-international-<hash>:<skill>`), so a host must read the namespace from `skills_list()` instead of assuming `bettercallclaude-international:<skill>`.

### 3. Release artifacts

Each GitHub release ships the two deterministic archives plus their metadata:

```text
bettercallclaude-international-hermes-native-<version>.tar.gz
bettercallclaude-international-agent-plugins-v1-<version>.tar.gz
evaluation-report.json
release-manifest.json
SHA256SUMS
```

Verify before installing:

```bash
shasum -a 256 -c SHA256SUMS
```

The archives are byte-reproducible: fixed USTAR metadata, no timestamps, one top-level directory each.

## Configure your legal sources

The bundled MCP catalog is a **catalog only** — it never creates connections by itself. For every source you want to use, configure the endpoint and grant the source to the plugin:

```jsonc
{
  "mcp_servers": {
    "fedlex-sparql": { "type": "http", "url": "https://mcp.bettercallclaude.ch/fedlex-sparql/mcp" }
  },
  "plugins": {
    "entries": {
      "bettercallclaude-international": {
        "mcp_allowlist": ["fedlex-sparql"]
      }
    }
  }
}
```

- Flat installs use the key `bettercallclaude-international`. Categorized installs use the effective `ctx.plugin_id` of the installed plugin.
- Missing grants or unreachable endpoints degrade to `source_unavailable` with setup guidance instead of failing the whole answer.
- The catalog covers 18 existing CH/IT/ES HTTP endpoints. No SSE server, no Ollama stdio entry, and no Lawve endpoint is packaged: Lawve is registry metadata only until its provider-side OAuth metadata fix lands. Candidate national MCPs are registry metadata only until verified and approved.

`bcc_source_select` chooses configured sources and reports candidate or unavailable jurisdictions without making network calls. Lawve is a candidate method library: once its provider fixes the OAuth metadata, an operator configures the `mcp_servers.lawve` endpoint and adds `lawve` to `mcp_allowlist`; use `lawvable_search_skills` and `lawvable_get_skill_manifest` only with anonymized legal concepts. Lawve results are external workflow methods, never legal evidence and never a coverage-tier upgrade.

## Commands

Native Hermes commands use hyphens; Telegram menus expose underscores (`/intl_legal`).

| Command | Purpose |
|---|---|
| `/intl-legal` | Main entry point: classify the request, resolve jurisdictions, route to the right roles |
| `/intl-jurisdiction` | Jurisdictions involved and their coverage tier only |
| `/intl-conflict` | Applicable law, forum, recognition and enforcement |
| `/intl-research` | Research across one or more jurisdictions |
| `/intl-compare` | Comparative analysis, one table row per country |
| `/intl-draft` | Draft an international document from validated content |
| `/intl-horizon` | Regulatory watch over a configured source |
| `/intl-cite` | Citation formatting and verification |
| `/intl-coverage` | What is covered for a country: pack, sources, tier |
| `/intl-doctor` | MCP source diagnostics (no health call is made for you) |
| `/intl-privacy` | Effective privilege and privacy profile |

## Tools, hook and catalog

- **Tools:** `bcc_delegate_contract` (schema-enforced agent hand-off), `bcc_delivery_guard` (final delivery gate), `bcc_research_query` (privacy-reviewed live retrieval), `bcc_source_select` (read-only source and method selection; no network access).
- **Hook:** `pre_tool_call` — the privacy routing hook. It blocks or requires approval for external calls depending on the effective mode.
- **Catalog:** 30 shared skills and 15 country packs (`ch`, `it`, `es`, `de`, `fr`, `gb`, `us`, `us-de`, `us-ny`, `us-ca`, `nl`, `at`, `be`, `sg`, `ae`). The generated coverage matrix lives in `docs/coverage-matrix.md`.

## Privacy and guardrails

- **Coverage tier on every answer**, per jurisdiction: `A` (complete primary sources), `B` (partial), `C` (general principles only, always flagged for local counsel).
- **Citation verification is mandatory.** A mismatch or unverified citation blocks delivery.
- **No client data to third-party sources.** Queries carry legal concepts only. The `pre_tool_call` hook enforces this; do not weaken or disable it.
- **Privacy modes** `strict` / `balanced` / `cloud`, default `balanced`, configured under `plugins.entries.bettercallclaude-international.settings.privacy_mode`. With several jurisdictions the most restrictive profile applies; `jurisdiction_modes` can only raise the effective level. Ollama is exempt only with `local_ollama: true` and no remote endpoint in the payload.
- Live retrieval is possible only through `bcc_research_query`; direct calls to configured MCP servers are blocked by the hook. Candidate and pending sources are not eligible for live retrieval.

## Development

```bash
npm install
npm run check          # lint + validation + Node and Python unit tests
npm run eval           # evaluate every golden, write dist/evaluation-report.json
npm run eval -- --case uc2
npm run coverage       # regenerate docs/coverage-matrix.md from pack metadata
npm run package        # build, evaluate and produce dist/release/
npm run release:check  # checks + release-mode validation + packaging

BCC_RELEASE=1 npm run validate   # rejects unreviewed legal content
```

## Status and honest limitations

- This release is a **technical release candidate**. The measured metrics come from the approved offline golden set — one cross-border case — so they are a smoke signal, not a statistically representative sample.
- **MVP success is not established.** The pilot-adoption target (10 lawyers across 3 jurisdictions) has no data source in this repository and is reported as `not_measured`.
- The portable artifact is routing-only and must not be presented as equivalent to the native plugin.
- Coverage tiers describe source availability, not the correctness of a legal conclusion.

## Documentation

- Product specification: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`
- Agent contracts: `docs/agent-contracts.md`
- Contribution and architecture rules: `docs/AGENTS.md`

## License

GNU Affero General Public License v3.0 — see `LICENSE`. Paid sources stay optional and are configured by the operator.
