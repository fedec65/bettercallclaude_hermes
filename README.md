# BetterCallClaude International

![BetterCallClaude International: the legal plugin for Hermes agents](docs/assets/banner.webp)

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
![Version](https://img.shields.io/badge/version-0.1.13-informational)
![Status](https://img.shields.io/badge/status-release_candidate-orange)

An open-source legal AI plugin for [Hermes](https://github.com/NousResearch/hermes-agent) agents, built for **international legal work**. A single team of agents answers questions across jurisdictions. For every jurisdiction in an answer, it also reports how well primary sources cover that jurisdiction.

> [!IMPORTANT]
> **This is a research tool and a technical release candidate.** It does not give legal advice and does not replace counsel licensed in the relevant jurisdiction. A coverage tier describes which sources were available. It does not say whether a legal conclusion is correct.
>
> **Positioning:** the plugin is the agent team *of* a law firm — never the firm. It does not practise law; a licensed lawyer supervises and signs every deliverable.

## Contents

- [What an answer looks like](#what-an-answer-looks-like)
- [Coverage at a glance](#coverage-at-a-glance)
- [Two artifacts](#two-artifacts)
- [Requirements](#requirements)
- [Install](#install)
- [Configure your legal sources](#configure-your-legal-sources)
- [Commands](#commands)
- [Privacy and guardrails](#privacy-and-guardrails)
- [Operator environment variables](#operator-environment-variables)
- [Disclosure](#disclosure)
- [Troubleshooting](#troubleshooting)
- [Upgrade and uninstall](#upgrade-and-uninstall)
- [Development](#development)
- [Status and honest limitations](#status-and-honest-limitations)
- [Contributing, security and license](#contributing-security-and-license)

## What an answer looks like

The bundled UC2 fixture replays a jurist-approved golden run — a cross-border distribution contract with a Swiss seller, a French distributor and no choice of law or forum:

```text
/intl-legal --fixture uc2

Jurisdiction  Coverage  Basis                                  Local counsel
CH            B         LDIP, Rome I, Lugano Convention        recommended
FR            B         LDIP, Rome I, Lugano Convention        recommended

Conflict analysis (FR): applicable law, forum, recognition and enforcement.
Sources: S-LDIP-117, S-ROM-I-4, S-LUGANO-JURISDICTION, S-LUGANO-ENFORCEMENT

[analysis, verified citations, open questions]
```

The coverage letters, source identifiers and conflict result are the actual values asserted by the UC2 golden (`tests/golden/uc2.yaml`), abbreviated.

## Coverage at a glance

The catalog has 15 country packs. **Live primary-source retrieval ships for Switzerland, Italy, Spain, France and the United Kingdom**, through 21 packaged HTTP endpoints. The other packs use the official registries they list, and they answer at tier C until the operator configures a source that has been reviewed. The French and British endpoints are community servers over official open data — not the official APIs — and the registry says so on each source.

| Pack | Packaged live sources | Notes |
|---|---|---|
| `ch`, `it`, `es` | Yes | Tier set per answer from retrieved records |
| `fr`, `gb` | Yes (community endpoints) | `legifrance-judilibre` (justicelibre.org) and `openlaw` (legalaispace) are community servers over official open data, not the official APIs |
| `de`, `us`, `us-de`, `us-ny`, `us-ca` | No (candidate MCPs catalogued) | Candidates are metadata only and are never activated automatically; several have auth-gated official endpoints awaiting operator credentials |
| `nl`, `at`, `be`, `sg`, `ae` | No | Light packs with sourced reference sections (court structure, citation, procedure, privilege); tier `C` by default, no local legal facts |

The full matrix (legal family, languages, sources, review status) is in [`docs/coverage-matrix.md`](docs/coverage-matrix.md), which is generated from pack metadata.

## Two artifacts

| Artifact | Folder | What it gives you |
|---|---|---|
| **Native Hermes plugin** (recommended) | `dist/hermes-native/` | Full orchestration, contract-enforced agent hand-off, live retrieval through a privacy-guarded tool, and a fail-closed privacy hook |
| **Portable Agent Plugins v1 package** | `dist/agent-plugins-v1/` | Routing only: intake, jurisdiction resolution and three shared skills. No MCP servers, no native enforcement, no hooks |

> [!WARNING]
> Both artifacts use the same plugin name, `bettercallclaude-international`. **A Hermes profile can hold one of them, never both.** If you install one over the other, the second replaces the first and Hermes gives no warning.

## Requirements

- Node.js **>= 22** for the build and validation tooling
- Python **>= 3.11** for the native Hermes adapter
- Hermes **>= 0.21.6** (native plugin only)
- **A capable model** for the multi-agent pipeline. See [Model and delegation](#model-and-delegation).

### Model and delegation

The plugin never chooses a model. The main session uses the model the operator configured in Hermes, and each delegated child inherits that model. To run the children on a different model, pin `delegation.model` (and `delegation.provider`) in the Hermes `config.yaml`.

The choice of model affects only how well the agents are orchestrated. Contract enforcement, the privacy hook, the delivery gates and the coverage tiers work the same whatever the model. In the [per-model benchmark](docs/model-benchmark.md), the strong model ran the full delegated pipeline. The weaker local model produced a valid deliverable without delegating any stage. When a weak model returns delegated output that doesn't satisfy the contract, the bridge turns it into an `AgentError` instead of inventing a contract. Benchmark a model before you use it for multi-agent work.

## Install

### From the Hermes plugin catalog

Once the plugin is listed in the Hermes plugin catalog (submission in progress), install and enable it by name:

```bash
hermes plugins install bettercallclaude-international
hermes plugins enable bettercallclaude-international
```

Catalog installs are pinned to a reviewed commit and update with `hermes plugins update bettercallclaude-international`.

### Native Hermes plugin: from a release archive (recommended)

Download the native archive, `SHA256SUMS` and `release-manifest.json` from the [latest release](https://github.com/fedec65/bettercallclaude_hermes/releases). Then run:

```bash
sha256sum -c SHA256SUMS --ignore-missing     # macOS: shasum -a 256 -c SHA256SUMS
mkdir bcc-plugin
tar -xzf bettercallclaude-international-hermes-native-<version>.tar.gz -C bcc-plugin --strip-components=1
cd bcc-plugin && git init -q && git add -A && git commit -qm "bettercallclaude-international release"
hermes plugins install "file://$PWD" --enable --yes-deps
```

Hermes installs plugins from a git source, which is why the archive is turned into a git repository first. `--yes-deps` accepts the Python dependency prompt for you. The archives are byte-reproducible: fixed USTAR metadata, no timestamps, and one top-level directory each.

### Native Hermes plugin: from source

```bash
git clone https://github.com/fedec65/bettercallclaude_hermes.git
cd bettercallclaude_hermes
npm install
npm run build                                   # recreates dist/hermes-native/ and dist/agent-plugins-v1/
hermes plugins validate dist/hermes-native --install-deps
hermes plugins doctor dist/hermes-native --ci
cd dist/hermes-native
git init -q && git add -A && git commit -qm "bettercallclaude-international release"
hermes plugins install "file://$PWD" --enable --yes-deps
```

Never point Hermes at the repository root. It contains both manifests, and Hermes will pick one of them for you.

### Let a Hermes agent install it

The plugin isn't in the Hermes curated catalog. An agent that has terminal access can still install it for you. Ask the agent to follow the **release-archive steps above**, including the checksum check, and then to run:

```bash
hermes gateway restart
```

Afterwards, open a **new session**. Tools from a plugin installed during a session don't appear in that session.

**Why not `hermes plugins install <repo-url>`?** Installing straight from the repository URL is blocked. The Hermes install scan reads the whole repository, and it flags this repository's own design documents and plans, which are written as prose. Getting past the block needs `--force`, which turns off a security check. The release-archive route passes the scan and installs the same plugin without that override.

### Verify the installation

```bash
hermes plugins list
hermes plugins show bettercallclaude-international
hermes plugins doctor ~/.hermes/plugins/bettercallclaude-international --ci
```

`show` reports the installed key, status and source. `doctor` should report **5 tools and 1 hook**. Don't use `hermes plugins capabilities` to check this plugin. The manifest declares its tools and hook through `provides_tools` / `provides_hooks`, and the capability-consent view doesn't read those fields.

### Portable Agent Plugins v1 package

The package contains `plugin.json`, three shared skills (`intl-legal`, `intl-jurisdiction`, `jurisdiction-resolver`), the country packs and an **empty** `mcp.json`. Hosts that read Agent Plugins v1 can install it directly. Hermes installs portable packages **disabled**, so enable it yourself afterwards.

The three skills are registered under a generated namespace, `agent-plugin-bettercallclaude-international-<hash>:<skill>`. Hosts should read the namespace from `skills_list()` and not assume `bettercallclaude-international:<skill>`. The portable package explains routing and coverage only. Don't present it as equivalent to the native plugin.

### Release artifacts

Each GitHub release ships:

```text
bettercallclaude-international-hermes-native-<version>.tar.gz
bettercallclaude-international-agent-plugins-v1-<version>.tar.gz
evaluation-report.json
release-manifest.json
SHA256SUMS
```

## Configure your legal sources

The bundled MCP catalog lists sources but **never connects to anything by itself**. For each source you want to use, configure its endpoint and grant it to the plugin:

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

- Flat installs use the key `bettercallclaude-international`. Categorized installs use the installed plugin's `ctx.plugin_id`, which `hermes plugins show` reports.
- If a grant is missing or an endpoint can't be reached, the answer falls back to `source_unavailable` with setup guidance. The rest of the answer still goes through.
- `bcc_source_select` reports which jurisdictions are configured, candidate, limited or unavailable, together with the eligible sources. It makes **no network calls**.
- Candidate national MCPs, the Lawve method library and the sports-arbitration (CAS) capability are recorded in the source registry [`mcp/sources.json`](mcp/sources.json); probe verdicts are in [`docs/source-verification.md`](docs/source-verification.md).

## Commands

Native Hermes commands use hyphens. Messaging gateways such as Telegram show them with underscores (`/intl_legal`).

| Command | Purpose | Example |
|---|---|---|
| `/intl-legal` | Main entry point: classify the request, resolve jurisdictions, route to the right roles | `/intl-legal Can a Dutch employer enforce a non-compete against a Belgian resident?` |
| `/intl-jurisdiction` | Which jurisdictions are involved and their coverage tiers, nothing else | `/intl-jurisdiction CH supplier, ES buyer, goods delivered to FR` |
| `/intl-conflict` | Applicable law, forum, recognition and enforcement | `/intl-conflict Enforce a Swiss judgment in Italy` |
| `/intl-research` | Research across one or more jurisdictions | `/intl-research Limitation periods for defective goods, CH and IT` |
| `/intl-compare` | Comparative analysis, one table row per country | `/intl-compare Minimum share capital, CH IT ES` |
| `/intl-draft` | Draft from validated content only (`--short` / `--medium` / `--long`) | `/intl-draft --short Governing-law clause, CH law, Zurich courts` |
| `/intl-horizon` | Regulatory watch over a configured source | `/intl-horizon Swiss data protection, last 90 days` |
| `/intl-cite` | Format and verify citations | `/intl-cite BGE 145 III 72` |
| `/intl-coverage` | What is covered for a country: pack, sources, tier | `/intl-coverage sg` |
| `/intl-doctor` | Reports MCP source configuration. It doesn't run health checks against your endpoints | `/intl-doctor` |
| `/intl-privacy` | The privilege and privacy profile that applies | `/intl-privacy` |
| `/intl-matter` | Open, continue, or close a local matter (conflict check runs at intake) | `/intl-matter open acme-vs-beta` |
| `/intl-supervise` | Responsible-attorney review of the pending draft, then approval/rejection of a deliverable that needs sign-off (every practice deliverable; any deliverable on a matter with a potential conflict) | `/intl-supervise acme-vs-beta approved 2026-12-06-uc2-alfa-beta` |

Every example above matches a registered command (`hermes_bcc/commands.py`) and the argument shapes documented in the corresponding skill under `skills/`.

## Privacy and guardrails

- **Every answer gives a coverage tier for each jurisdiction:**

  | Tier | Meaning |
  |---|---|
  | `A` | Primary legislation and case law retrieved through a configured, reviewed source |
  | `B` | Some primary sources were retrieved; at least one source category is missing |
  | `C` | General principles only. **Always flagged for local counsel** |

- **Citations must be verified.** A mismatched or unverified citation stops delivery.
- **Documents are verified section by section.** Drafted instruments (memo, legal opinion, NDA skeleton, governing-law clause) come from a structure-only template library; every `{{source:...}}` assertion in a section needs a matching section-scoped citation result and every remaining `[PLACEHOLDER]` must be declared — the delivery guard enforces this deterministically, and one blocked section blocks the whole document.
- **Client data stays out of third-party sources by wording check.** Queries should carry legal concepts only. The `pre_tool_call` hook wording-checks `mcp__` tools, `web_search`, `web_fetch`, `web_extract`, `browser_exec`, `execute_code` and network commands in `terminal`/`bash` to protect professional secrecy; it is a wording check, not a guarantee. Don't weaken or disable it.
- **Privacy modes** are set under `plugins.entries.bettercallclaude-international.settings.privacy_mode`. The default is `balanced`.

  Exact behaviour, from the fail-closed hook in `hermes_bcc/privacy.py`:

  | Mode | External calls |
  |---|---|
  | `strict` | Any call with flagged (privileged or confidential) content is **blocked** |
  | `balanced` | Unflagged calls pass; flagged calls require operator approval before they run |
  | `cloud` | Only strong privilege markers (for example *attorney-client privilege*) require approval; weaker confidentiality signals pass |

  When several jurisdictions are involved, the most restrictive profile applies. `jurisdiction_modes` can only make the level stricter. Ollama is exempt only with `local_ollama: true` and no remote endpoint in the payload.

  Defaults, out of the box: `privacy_mode` is `balanced`, `jurisdiction_modes` is empty and `local_ollama` is `false`, so the hook applies `balanced` to every external call; no legal MCP source is contacted until the operator configures its endpoint and grants it in `mcp_allowlist`. Matter files default to a `matters` folder inside the active profile's plugin data directory, isolated per profile; the reviewer allowlist `settings.reviewers` is profile-local and empty by default, so supervision recording fails closed until reviewers are configured. `BCC_MATTER_DIR` and `BCC_ATTORNEYS` are unset by default and act only as explicit cross-profile shared overrides. `MatterIntake.privacy_mode` is the per-run label the orchestrator records (it defaults to `strict`); the gates enforce the Hermes setting above and do not read that label.
- Live retrieval runs through `bcc_research_query`, which only queries eligible packaged sources (candidate and pending sources can never be used for live retrieval). As a defence-in-depth guardrail, the hook also blocks direct tool calls whose names start with the Hermes-normalized `mcp__<server>__` prefix of a packaged `mcp.json` server — scoped to those exact prefixes: MCP servers configured under a different alias and non-MCP egress tools are outside that block (non-MCP egress is only wording-checked), so the block reduces direct-call mistakes rather than guaranteeing no other egress path exists.

### Tools and hook

| Name | Kind | Role |
|---|---|---|
| `bcc_delegate_contract` | tool | Schema-enforced hand-off between agents |
| `bcc_delivery_guard` | tool | Final delivery gate |
| `bcc_matter_store` | tool | Local matter file management (open/record/continue/close/read). Makes no network calls; returns a state summary to the agent (id, status, conflict result, entry counts — no party names or entry contents) |
| `bcc_research_query` | tool | Live retrieval after a privacy review |
| `bcc_source_select` | tool | Read-only selection of sources and methods (no network) |
| `pre_tool_call` | hook | Privacy routing: blocks external calls or asks for approval |

Catalog: 36 shared skills and 15 country packs, so 51 registered skills.

## Operator environment variables

Matter storage and reviewer configuration are profile-local by default. The reviewer allowlist is read from the plugin setting `plugins.entries.bettercallclaude-international.settings.reviewers` (a list of attorney id strings; a comma-separated string is also accepted) in the active profile's `config.yaml` — an empty or unset list makes supervision recording fail closed. Two environment variables exist only as **explicit shared overrides** when you deliberately want several profiles to share the same matter directory or reviewer allowlist:

| Variable | Effect |
|---|---|
| `BCC_MATTER_DIR` | Optional shared override for the matter directory. Unset: matter files live in `<active profile data dir>/matters` (created on demand with mode `0700`, isolated per profile). Set: every process with this variable reads and writes that directory (which must already exist — a missing directory fails closed); point it at a local directory that never syncs anywhere |
| `BCC_ATTORNEYS` | Optional shared override for the reviewer allowlist (comma-separated attorney ids). When set non-empty it replaces `settings.reviewers` in that environment; when unset or empty the profile-local `settings.reviewers` list applies. Both gates check that `approved_by` is in the allowlist; they cannot verify who supplied the id, so record decisions through `/intl-supervise` in an operator-attended session and keep the allowlist out of the agent's context |

## Disclosure

What leaves the machine, and what does not:

- **No direct network calls.** The plugin code never opens a network connection, runs shell commands or spawns background processes. It extends Hermes only through registered tools, one hook and slash commands.
- **Live retrieval goes through one guarded tool.** `bcc_research_query` sends anonymised legal concepts — no client names, matter data or file paths — to MCP sources the operator explicitly configured and granted. The `pre_tool_call` hook (which fails closed on its own internal errors) wording-checks every covered egress path (`web_search`, `web_fetch`, `web_extract`, `browser_exec`, `execute_code`, network commands in `terminal`/`bash`); that wording check is not a guarantee. It also blocks direct tool calls under the Hermes-normalized `mcp__<server>__` prefix of the 21 packaged `mcp.json` servers, but only those prefixes: MCP aliases chosen by the operator under other names, non-MCP egress tools (wording-checked only), or sessions where the plugin hook is not loaded are outside that protection.
- **Packaged endpoints (operator-configured).** The 21 reviewed sources resolve to 6 hosts: `mcp.bettercallclaude.ch`, `mcp-italia.bettercallclaude.ch` and `mcp.bettercallclaude.es` (project-run MCP servers), `mcp.gleif.org` (official GLEIF; receives entity identifiers only), `justicelibre.org` and `openlawmcp.legalaispace.com` (community servers over official open data, not the official APIs). A host is contacted only after the operator configures the endpoint and grants it in `mcp_allowlist`.
- **Candidate sources are inert.** Registry candidates (for example Lawstronaut, global-law, Lawve) ship as metadata only and are never activated automatically.
- **No stored credentials.** The plugin reads no `.env` files, token stores, browser profiles or other tools' logins. Where a source uses OAuth, Hermes stores and refreshes the token; the plugin never holds it.
- **No telemetry.** The plugin collects no analytics and reports usage nowhere.
- **Matter files stay on disk; a minimal summary reaches the model.** Matter data is written only to local files in the active profile's own matter directory by default, or to `BCC_MATTER_DIR` when the operator explicitly shares a directory across profiles. `bcc_matter_store` makes no network calls and never sends matter content to legal MCP sources, research queries or contracts (placeholders are used instead). It returns only a state summary to the agent — matter id, status, conflict result with the matched matter id and match kind, and entry counts; never party names or the contents of research, draft, decision or supervision entries. That summary is tool output, so the configured model provider processes it like any other tool result. Party names reach the model only as input, when the operator records them through `/intl-matter`.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| The plugin's tools aren't available after install | They don't load into a session that was already running. Run `hermes gateway restart` and open a new session |
| Install from the repository URL is blocked by the scan | Expected. Use the release-archive install |
| `doctor` shows the portable skills when you expected the native plugin (or the other way round) | Only one of the two can be installed in a profile. Reinstall the one you want |
| Answers show `source_unavailable` | The endpoint isn't configured or isn't in `mcp_allowlist`. See [Configure your legal sources](#configure-your-legal-sources) |
| A delegated stage ends in `AgentError` | The model returned output that doesn't satisfy the contract. Try a stronger `delegation.model` |

## Upgrade and uninstall

To upgrade, unpack the new release archive and reinstall with `--force` — Hermes replaces the plugin with the same key. Use an absolute `file://` path: restricted shells don't expand `$PWD` inside quotes.

```bash
hermes plugins install "file:///absolute/path/to/bcc-plugin" --enable --yes-deps --force
```

Don't use `hermes plugins update` for upgrades: it re-pulls from the original install source instead of the new archive. To uninstall, run `hermes plugins remove bettercallclaude-international`.

## Development

```bash
npm install
pip install jsonschema PyYAML   # jsonschema is the runtime dependency declared in pyproject.toml; PyYAML is for the unit tests
npm run check          # lint + validation + Node and Python unit tests
npm run eval           # evaluate every golden case, write dist/evaluation-report.json
npm run eval -- --case uc2
npm run coverage       # regenerate docs/coverage-matrix.md from pack metadata
npm run package        # build, evaluate and produce dist/release/
npm run release:check  # checks + release-mode validation + packaging

BCC_RELEASE=1 npm run validate   # release mode: rejects unreviewed legal content and sources
```

## Status and honest limitations

- The measured metrics come from the offline golden set, which has **13 synthetic cases** (one full cross-border pipeline, practice-group analyses, firm-function gates, and the document pipeline); every golden is jurist-approved before a release. They are a smoke test, not a representative sample.
- **MVP success has not been shown.** The pilot-adoption target (10 lawyers across 3 jurisdictions) has no data source in this repository, so it is reported as `not_measured`.
- The portable artifact only does routing.
- Coverage tiers describe which sources were available, not whether a legal conclusion is correct.

What changed in each release is in [`CHANGELOG.md`](CHANGELOG.md).

## Contributing, security and license

- Architecture and contribution rules: [`docs/AGENTS.md`](docs/AGENTS.md)
- Product specification: [`docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`](docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md)
- Agent contracts: [`docs/agent-contracts.md`](docs/agent-contracts.md)
- Report vulnerabilities privately as described in [`SECURITY.md`](SECURITY.md)

Licensed under the **GNU Affero General Public License v3.0**. See [`LICENSE`](LICENSE). If you offer a modified version to users over a network, for example as an internal firm service, the AGPL may require you to make its source available to those users. Check what this means for your deployment. Paid sources are optional and are configured by the operator.

Maintained by the [BetterCallClaude Association](https://bettercallclaude.ch).
