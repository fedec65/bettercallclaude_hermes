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
