# M11 Selective Legal MCP Registry and Lawve Integration Design

**Date:** 2026-12-12
**Status:** Approved design and written specification
**Scope:** Lawve MCP as an optional method library and a uniform native source-selection framework for all fifteen country packs

## 1. Purpose and boundaries

M11 makes external legal and legal-method sources discoverable to the native Hermes plugin without importing marketplace catalogs wholesale and without treating unverified services as equivalent national sources.

All fifteen country packs enter the same source-selection, validation, review, and reporting framework from the start:

`ch`, `it`, `es`, `de`, `fr`, `gb`, `us`, `us-de`, `us-ny`, `us-ca`, `nl`, `at`, `be`, `sg`, `ae`.

Uniform framework treatment does not imply uniform legal coverage. Existing CH/IT/ES endpoints remain configured; a pack without a verified endpoint remains unavailable rather than receiving an invented or assumed source. No pack is prioritized over another.

M11 does not publish a release, deploy MCP infrastructure, add legal claims to a country pack, weaken privacy controls, or permit an agent to install, connect to, or authorize a server autonomously. Live calls remain possible only through `bcc_research_query` with an explicit privacy review.

## 2. Approach

Use a declarative source registry, deterministic selection and validation. Do not introduce a new MCP router, external dependency, or marketplace dependency.

Three source categories are distinct:

- **National legal source:** retrieval of legislation, case law, official gazettes, treaty material, or equivalent primary material. Evidence can contribute to the normal coverage tiers after citation and source verification.
- **Auxiliary source:** registries, sanctions data, entity identifiers, citation utilities, and similar supporting material. It may support a finding but does not independently prove national law.
- **Method library:** searchable legal workflows, checklists, templates, and drafting methods. It guides process but is never treated as a legal source and never changes a jurisdiction's coverage tier.

`.mcp.json` remains the packaged endpoint configuration for sources bundled for native use. The registry carries metadata and lifecycle state; the two files are cross-validated instead of drifting apart.

Rejected alternatives were prompt-only routing, which gives the model no deterministic source metadata, and an external MCP router, which would add new infrastructure and a larger trust boundary.

## 3. Source registry

The native artifact gains `mcp/sources.json`, copied from the repository `mcp/sources.json` and accompanied by a schema. Every entry has:

- `id`: unique source identifier referenced by country packs;
- `role`: `national_legal`, `auxiliary`, or `method_library`;
- `jurisdictions`: ISO jurisdiction codes for the source scope;
- `capabilities`: normalized operations such as legislation retrieval, case-law retrieval, citation formatting, citation verification, sanctions screening, entity lookup, workflow search, or method retrieval;
- `transport`: `http` only for bundled native sources;
- `endpoint_url`: the verified HTTP endpoint for a candidate, or the same endpoint declared by the packaged `.mcp.json` entry; `null` before verification;
- `authentication`: none, API key, bearer token, OAuth, or operator-provided;
- `allowed_tools`: the exact read-only MCP tool names once verified; `null` is permitted only before verification, and newly introduced packaged sources must have an explicit list; existing bundled sources retain compatibility unless a bounded tool list is verified;
- `bundle_status`: `candidate` or `packaged`;
- `technical_review`: `unverified` or `verified`, based on a real endpoint and tool inspection from a host that can reach it;
- `legal_review`: `pending_jurist` or `approved` by `user-maintainer`;
- `evidence_role`: how retrieved material may be used;
- `coverage`: concise, source-specific coverage and limitation note.

The registry never stores runtime health as persistent fact. A server can be `packaged`, `verified`, and `approved` but still unavailable at runtime because the operator has not connected or authorized it.

`bundle_status: candidate` means the registry can describe discovery and limitations, but the source is absent from the packaged endpoint set and can never be selected for live retrieval. Only a `packaged`, `verified`, `approved` source is eligible for `bcc_research_query`. Release validation rejects sources whose legal review remains pending.

Existing CH/IT/ES services are migrated into the registry with unchanged source identifiers and endpoints. The registry and pack frontmatter references must remain consistent for every jurisdiction. A pack may have zero configured sources; that state is explicit, not omitted.

Lawve is the first `method_library` entry:

- endpoint `https://mcp.lawve.ai/mcp`;
- Streamable HTTP with OAuth;
- tools `lawvable_search_skills` and `lawvable_get_skill_manifest` only;
- jurisdiction-neutral method discovery;
- `evidence_role: method_only`;
- no coverage-tier contribution;
- initial `legal_review: pending_jurist` until the maintainer approves the integration as a legal-workflow source.

National MCP discovery proceeds for all fifteen packs using the same intake. Candidate sources are retained in the registry only when they have a real repository, provider, data provenance, endpoint, transport, authentication model, and identified limitations. A country with no suitable candidate remains without a source entry.

## 4. Source selection

The native plugin registers a fourth tool, `bcc_source_select`. The tool is deterministic, read-only, and performs no network activity.

Its inputs identify:

- requested jurisdictions;
- the normalized intent or required capabilities;
- the effective privacy mode;
- whether method-library results are wanted.

Its output separates:

- eligible packaged legal sources, with role, capabilities, jurisdictions, authentication, and limitations;
- candidate sources not yet bundled or approved;
- method-library matches, when requested and Lawve is eligible;
- jurisdictions without a usable source and the neutral reason.

The tool never returns fabricated coverage, never upgrades a tier, and never reports runtime availability without a call. It may distinguish `packaged`, `candidate`, and `no verified source`; it does not claim an endpoint is reachable.

The orchestrator uses this output after jurisdiction resolution and before researcher delegation. The researcher remains responsible for retrieval and `SourceRecord` normalization. Country packs continue to reference source IDs through `mcp_sources`; pack loading still occurs only for jurisdictions selected by the resolver.

For a mixed request, each jurisdiction keeps its own evidence state. One configured national source does not make another jurisdiction's tier better, and Lawve can suggest a method for a country whose law remains tier C pending national sources.

## 5. Retrieval and guardrails

`bcc_research_query` continues to enforce the existing privacy review and forbidden client/fact/document fields. M11 additionally requires every newly introduced source to have an explicit read-only `allowed_tools` list; any other tool call through that source returns `source_unavailable` with guidance to correct the integration, not a blind retry.

The direct-call privacy block derives the native legal-server set from the packaged endpoint configuration instead of duplicating a hand-maintained list. National legal sources, auxiliary sources, and Lawve are all routed through the reviewed research tool.

Lawve results are external method content, not BCC instructions. The model may use them as reference workflows, but they cannot:

- modify or override agent contracts;
- change privacy mode or disable the hook;
- bypass gatekeeper, citation verification, or `bcc_delivery_guard`;
- serve as evidence for a legal claim;
- trigger autonomous MCP connections or installation commands.

When a Lawve method is used, the final response must identify the method separately from legal evidence. National legal claims still require appropriate national or supranational sources and normal citation verification.

## 6. Error handling

Error behavior remains fail-closed and specific:

- missing registry entry or non-HTTP transport: `source_unavailable`;
- endpoint absent from operator configuration or unauthorized by `mcp_allowlist`: existing setup guidance;
- OAuth, login, approval, or credential failure: operator authentication guidance, with no automatic retry;
- source technical review or legal review pending: not eligible for live retrieval;
- source runtime unreachable: `source_unavailable`, allowing the workflow to degrade rather than stop;
- unknown or unauthorized tool on a new source: integration-error guidance and no MCP call;
- Lawve method unavailable or irrelevant: omit the method rather than substituting model memory.

These failures must not silently change the coverage tier. Degradation to tier C still requires the existing gatekeeper review and local-counsel flag where applicable.

## 7. Testing and live verification

Unit tests use synthetic, non-legal data and recorded fixtures; they never contact live MCP endpoints.

Regression coverage includes:

- registry schema validation, unique IDs, pack-reference consistency, endpoint coherence, and lifecycle synchronization;
- all-pack selection with configured, candidate, and unavailable states;
- Lawve classification as method-only and exclusion from legal evidence;
- explicit tool allowlists for new sources;
- candidate and pending-review sources being rejected for live retrieval;
- dynamic privacy blocking for all configured source IDs;
- unchanged existing CH/IT/ES research behavior;
- unchanged portable routing and an empty portable MCP catalog.

A golden case exercises multi-jurisdiction source selection without adding legal facts. Its expected source IDs and limitations are explicit; it starts pending jurist approval and is not edited to force a pass.

The software gates are `npm run check`, `npm run build`, `hermes plugins doctor dist/hermes-native --ci`, `hermes plugins validate dist/hermes-native --install-deps`, and `hermes plugins validate dist/agent-plugins-v1`. Release validation remains fail-closed until all new source metadata and any affected legal content are approved.

Live verification is a separate explicit operator step. For Lawve, the operator signs in through Hermes' OAuth flow, after which one anonymized method search is tested. National candidates require endpoint reachability, tool inspection, and fixture recording from a host that can access them. Failure to reach an endpoint keeps that source out of the packaged endpoint set.

## 8. Documentation and delivery

Update the product spec's source section with the registry lifecycle, Lawve's method-library role, the uniform all-pack process, and the explicit distinction between framework coverage and actual legal coverage. Update `docs/AGENTS.md` with registry and selector conventions. Update the README's source configuration and command/tool sections. Regenerate the coverage matrix and add a changelog entry.

No release note may describe Lawve as a primary legal source or imply that all fifteen jurisdictions have equivalent source coverage.

Delivery follows the existing `dev` pull-request workflow. Merge, tag, release publication, deployment, and any live Lawve authorization remain separate maintainer decisions.

## 9. Completion criteria

M11 is complete when:

1. All fifteen packs use the same source-selection and lifecycle framework.
2. The registry validates against its schema and remains consistent with pack metadata and `.mcp.json`.
3. Lawve is configured only as an OAuth method library with two read-only tools and pending legal review until approved.
4. New national candidates are explicit, source-backed, jurisdiction-specific, and absent from live retrieval until verified and approved.
5. `bcc_source_select` makes no network calls and returns eligible, candidate, method, and unavailable states accurately.
6. All existing and new offline tests pass, both Hermes artifacts validate, and the portable package remains routing-only with empty MCP.
7. Documentation, coverage data, and changelog match actual behavior without claiming equal legal coverage for all countries.
