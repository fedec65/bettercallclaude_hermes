# MCP source verification — Phase A (Fase 3)

Probe date: 2026-12-15. Operator: agent-assisted read-only protocol discovery (four scouting agents, with independent re-confirmation of every `verified` verdict by a direct `initialize` probe from the controller).

Verdicts: `verified` | `endpoint-found-unverified-auth` | `no-endpoint-found`.
A verdict of `verified` requires: HTTP endpoint answers the MCP
`initialize` handshake, `tools/list` returns a tool list, and one
read-only call succeeds.

| Source id | Endpoint tested | Auth observed | Tools discovered | Verdict |
|---|---|---|---|---|
| dutch-law | <https://dutch-law-mcp.vercel.app/mcp> | n/a (404) | n/a | no-endpoint-found |
| lawve | <https://mcp.lawve.ai/mcp> | oauth (issuer-mismatch bug) | n/a | endpoint-found-unverified-auth |
| german-federal-law | <https://gateway.ansvar.eu/de/mcp> | oauth | n/a (401) | endpoint-found-unverified-auth |
| legifrance-judilibre | <https://justicelibre.org/mcp> | none | 29 (sample listed below) | verified |
| courtlistener | <https://mcp.courtlistener.com/> | oauth | n/a (401) | endpoint-found-unverified-auth |
| govinfo | <https://api.govinfo.gov/mcp> | api_key | documented: searchGovInfo, describePackageOrGranule | endpoint-found-unverified-auth |
| openlaw | <https://openlawmcp.legalaispace.com/v1/mcp> | none | ~14 (listed below) | verified |
| lawstronaut | <https://mcp.lawstronaut.com> | bearer/oauth (paid) | 15 read-only (public list) | endpoint-found-unverified-auth |
| opensanctions | <https://mcp.opensanctions.org/mcp> | bearer/oauth (api key) | n/a (401) | endpoint-found-unverified-auth |
| gleif | <https://mcp.gleif.org/gleif/mcp> | none | gleif_* family (sample listed below) | verified |

## dutch-law

- Endpoint tested: <https://dutch-law-mcp.vercel.app/mcp> (the URL recorded in `mcp/sources.json`)
- HTTP status observed: 404 Not Found (independently re-confirmed)
- Auth observed: n/a
- Tools discovered: n/a
- Read-only sample call: n/a
- Verdict: no-endpoint-found
- Note: the endpoint recorded in the registry is dead. No alternative hosted endpoint was found. Registry correction (endpoint removal/note) belongs to a later registry pass, not this evidence task.
- Registry action if promoted: none.

## lawve

- Endpoint tested: <https://mcp.lawve.ai/mcp>
- HTTP status observed: 401 Unauthorized, `WWW-Authenticate: Bearer` with resource metadata advertised
- Auth observed: OAuth; the protected-resource metadata (`https://mcp.lawve.ai/.well-known/oauth-protected-resource/mcp`) still advertises `authorization_servers: ["https://auth.lawve.ai/"]` (trailing slash) while the authorization-server metadata declares issuer `https://auth.lawve.ai` — the RFC 8414 exact-match bug re-confirmed today, unchanged since 2026-12-13.
- Tools discovered: n/a
- Read-only sample call: n/a
- Verdict: endpoint-found-unverified-auth
- Registry action if promoted: none until the provider fixes the metadata.

## german-federal-law

- Endpoint tested: <https://gateway.ansvar.eu/de/mcp> (Ansvar Systems, Stockholm — Streamable HTTP gateway for German federal law)
- HTTP status observed: 401 Unauthorized (anonymous initialize refused; OAuth challenge)
- Auth observed: oauth (operator/registered-client flow expected)
- Tools discovered: n/a (auth-gated)
- Read-only sample call: n/a
- Other candidates scouted: `wolfgangihloff/rechtsinformationen-bund-de-mcp` (stdio-only, self-hosted), `inooLabs/gesetze-verwaltungsvorschriften-mcp` (streamable HTTP but bound to localhost), `https://german-law-mcp.vercel.app/mcp` (dead, DEPLOYMENT_NOT_FOUND).
- Verdict: endpoint-found-unverified-auth
- Registry action if promoted: `endpoint_url: https://gateway.ansvar.eu/de/mcp`, `authentication: {type: "oauth"}`; operator-side OAuth required.

## legifrance-judilibre

- Endpoint tested: <https://justicelibre.org/mcp> — community open-data server (Dahliyaal / justicelibre.org) covering French and European legislation and case law. **Not** the official Légifrance API — a community mirror over open data (dila/jade/legi/cedh/cjue/kali/jorf/doctrine/cnil pools observed in a generic search).
- HTTP status observed: 200 on `initialize` (independently re-confirmed), `mcp-session-id` header present
- Auth observed: none (anonymous)
- Tools discovered: 29 tools; read-only sample: `search`, `search_case_law`, `search_legislation`, `get_law_article`, `get_decision`, `search_decisions_citing`, `resolve_reference`, `search_recent_admin_decisions`, `search_doctrine`, `check_citations`, `about`. Some account/ticket tools require OAuth.
- Read-only sample call: `search(query="contrat")` → 200, results across the open-data pools.
- Verdict: verified
- Registry action if promoted: `endpoint_url: https://justicelibre.org/mcp`, `authentication: {type: "none"}`, `allowed_tools`: the anonymous read-only set observed above (record the full anonymous list at promotion time). Provenance should note the community operator, not legifrance.gouv.fr. Auth-gated alternatives found and not chosen: OneMCP (`https://api.onemcp.fr/mcp`), Apify actor `dltik/mcp-server-legifrance` (JORF only).

## courtlistener

- Endpoint tested: <https://mcp.courtlistener.com/> — official remote MCP by Free Law Project
- HTTP status observed: 401 Unauthorized (OAuth challenge)
- Auth observed: oauth
- Tools discovered: n/a (auth-gated; capability categories documented: case law/opinions, PACER, citation network, oral arguments, judges, search, alerts, citation verification)
- Read-only sample call: n/a
- Verdict: endpoint-found-unverified-auth
- Registry action if promoted: `endpoint_url: https://mcp.courtlistener.com/`, `authentication: {type: "oauth"}`; operator-side OAuth required.

## govinfo

- Endpoint tested: <https://api.govinfo.gov/mcp> — official GPO GovInfo MCP (public preview)
- HTTP status observed: 401 Unauthorized, `API_KEY_MISSING`
- Auth observed: api_key (api.data.gov / GovInfo API key)
- Tools discovered: `searchGovInfo`, `describePackageOrGranule` (documented in the official MCP docs; not callable without a key)
- Read-only sample call: n/a
- Verdict: endpoint-found-unverified-auth
- Registry action if promoted: `endpoint_url: https://api.govinfo.gov/mcp`, `authentication: {type: "api_key"}`; operator-provided key required.

## openlaw

- Endpoint tested: <https://openlawmcp.legalaispace.com/v1/mcp> — community server (LegalAI Space / `damankaur-dev/openlaw-mcp`), UK- and EU-focused
- HTTP status observed: 200 on `initialize` (independently re-confirmed)
- Auth observed: none
- Tools discovered: ~14 read-only tools, including `search_caselaw`, `fetch_judgment`, `lookup_statute`, `legislation_toc`, `fetch_eurlex`, `fetch_hudoc`, `search_fca_handbook`, `fetch_fca_notice`, `search_ico_guidance`, `fetch_hmrc_manual`, `format_oscola`, `citator_lite`.
- Read-only sample call: `search_caselaw(query="contract")` → 200, UK case results.
- Note: the registry's current provenance link (`github.com/openlawlibrary/openlaw-mcp`) returns 404; the operating repository is `github.com/damankaur-dev/openlaw-mcp`. Provenance correction belongs to the promotion task.
- Verdict: verified
- Registry action if promoted: `endpoint_url: https://openlawmcp.legalaispace.com/v1/mcp`, `authentication: {type: "none"}`, `allowed_tools`: the read-only set above (verify the full list at promotion time).

## lawstronaut

- Endpoint tested: <https://mcp.lawstronaut.com> — official server by Lawstronaut / filerskeepers
- HTTP status observed: 200 on `initialize`; `tools/list` answered anonymously; a `tools/call` returned 401 `Missing bearer token`
- Auth observed: bearer token or OAuth 2.0 (paid subscription)
- Tools discovered: 15 read-only tools publicly listed, including `list_jurisdictions`, `list_portals`, `list_documents`, `get_document_text`, `get_markdown`, `horizon_scan`, `search`.
- Read-only sample call: `list_jurisdictions` → 401 (token required)
- Verdict: endpoint-found-unverified-auth
- Registry action if promoted: `endpoint_url: https://mcp.lawstronaut.com`, `authentication: {type: "operator"}` (bearer token); paid subscription and operator-provided token required.

## opensanctions

- Endpoint tested: <https://mcp.opensanctions.org/mcp> — official OpenSanctions server
- HTTP status observed: 401 Unauthorized, `WWW-Authenticate: Bearer`
- Auth observed: bearer / OAuth (API key)
- Tools discovered: n/a (auth-gated)
- Read-only sample call: n/a
- Verdict: endpoint-found-unverified-auth
- Registry action if promoted: `endpoint_url: https://mcp.opensanctions.org/mcp`, `authentication: {type: "api_key"}`; operator-provided key required.

## gleif

- Endpoint tested: <https://mcp.gleif.org/gleif/mcp> — official GLEIF server (sub-endpoints also live: `gleif-api`, `lei-statistics`, `dq-dashboard`)
- HTTP status observed: 200 on `initialize` (independently re-confirmed) and `tools/list`
- Auth observed: none
- Tools discovered: the `gleif_*` read-only family; observed names include `gleif_search_lei_records`, `gleif_search_lei_records_advanced`, `gleif_get_lei_by_id` (record the full list at promotion time).
- Read-only sample call: `gleif_search_lei_records(query="contract")` → 200, 3 LEI records.
- Verdict: verified
- Registry action if promoted: `endpoint_url: https://mcp.gleif.org/gleif/mcp`, `authentication: {type: "none"}`, `allowed_tools`: the observed `gleif_*` read-only set. Identity data only — `evidence_role: "supporting"` stays as catalogued.

## Addendum — global-law (Lexifina), scouted 2026-12-15 after Task 1

Proposed by the maintainer from a marketplace listing ([mcpmarket.com/server/global-law](https://mcpmarket.com/server/global-law)). Verified live by the controller with direct probes (not secondhand).

- Endpoint tested: <https://global-law.lexifina.com/mcp>
- Operator: Lexifina (commercial; free hosted tier, zero configuration)
- HTTP status observed: 200 on `initialize`; `tools/list` returns 18 tools, all annotated `readOnlyHint: true`
- Tools discovered: `list_jurisdictions`, `find_provision`, `read_law`, `world_on_date`, `who_wrote`, `compare_dates`, `provision_history`, `laws_between`, `upcoming_changes`, `search_law`, `changes_between`, `list_provisions`, `search_changes`, `resolve_citations`, `what_else_changes`, `phrase_history`, `case_check`, `law_details`
- Read-only sample call: `list_jurisdictions` → 200; reports 213 countries / 972 corpora with per-country legislation vs case-law counts and in-force date spans
- Coverage claim: statutory history for ~200 countries (provisions as in force on any date, amendment tracing with enacting-law references, links to official texts), plus case-law lookup by citation/docket and citation resolution
- Fit assessment: a multi-jurisdiction **commercial aggregator** — the closest registry analog is `lawstronaut` (supporting/auxiliary, operator-provided). It is not an official national source, so `evidence_role: "primary_law"` would overstate it; the honest role is supporting aggregation with links to official texts. Case-law depth appears thin in the sample (most listed countries show 1 legislation corpus, 0 case law) — per-country depth is exposed by `list_jurisdictions` and must be checked before any tier upgrade. Temporal tools (`world_on_date`, `provision_history`, `changes_between`) are unique in the catalog and directly serve `/intl-horizon`.
- Verdict: verified (technically)
- Registry action if admitted as a candidate: new entry `global-law`, `role: auxiliary`, `jurisdictions: ["*"]`, `capabilities: legislation/case_law/citation_verification` (to be confirmed per corpus), `evidence_role: supporting`, `authentication: none`, `bundle_status: candidate`, `technical_review: verified`, `legal_review: pending_jurist`, plus spec §9 update. Not one of the original ten candidates — maintainer decision required to add.

## Addendum — legal-data-hunter, scouted 2026-12-15 after Task 1

Proposed by the maintainer from a PulseMCP listing ([pulsemcp.com/servers/legal-data-hunter](https://www.pulsemcp.com/servers/legal-data-hunter)). Verified live by the controller with direct probes.

- Endpoint tested: <https://legaldatahunter.com/mcp>
- Operator: GitHub user `ZachLaik` (per the self-maintained server.json `io.github.ZachLaik/legal-data-hunter`). Note: that GitHub repository currently returns 404 — provenance is opaque beyond the listing. "Official" on PulseMCP refers to the listing being self-maintained, not to an institutional source.
- HTTP status observed: 401 `{"error":{"code":-32001,"message":"Authentication required"}}` on `initialize` (API key required, matching the listing). Tools not inspectable without a key.
- Coverage claim (listing): 18M+ legal documents — case law, legislation, doctrine — across 110+ countries; free tier + paid plan; popularity rank #463 on PulseMCP.
- Hygiene note: `www.legaldatahunter.com` serves an **expired TLS certificate** (the apex certificate is valid). Minor, but worth noting for a service handling queries.
- Fit assessment: commercial multi-jurisdiction aggregator — same class as `lawstronaut` and the Lexifina `global-law` addendum: `auxiliary` / `evidence_role: supporting`, never `primary_law`. Breadth claim is comparable to global-law; provenance transparency is worse (no visible repo/operator entity). Verdict: endpoint-found-unverified-auth.
- Registry action if admitted as a candidate: new entry `legal-data-hunter`, `role: auxiliary`, `jurisdictions: ["*"]`, `capabilities: legislation/case_law/legal_doctrine` (to confirm with a key), `evidence_role: supporting`, `authentication: {type: "api_key"}`, `bundle_status: candidate`, `technical_review: unverified` (tools not inspectable anonymously), `legal_review: pending_jurist`, plus spec §9 update. Maintainer decision required.
