# Session Context

## Current Work

The M9.1–M9.7 milestone series for `bettercallclaude_hermes` is **complete and released**. v0.1.0 is published (tag `v0.1.0` → `main` `900a4fe`), with a README for installation. No task is open; the next work starts only on request.

## Recent Changes

- M9.7 evaluation/packaging/release: `scripts/evaluate.mjs` + `scripts/lib/evaluation.mjs` (aggregate §15 metrics), `scripts/package.mjs` + `scripts/lib/tar.mjs` + `scripts/invalidate-release.mjs` (atomic packaging, deterministic USTAR/GZIP, checksums), `package.json` (`eval`, `package`, `release:check`).
- Devin findings on PR #6 all fixed in `3a998e2` (release-mode pack/manifest gate inside packaging, stale candidate and stale report invalidation, manifest↔metadata coherence, strict `expected.conflict_results` validation), each with regression tests.
- `README.md` added (English) via PR #7 → `900a4fe`.

## Stable Features

- Native Hermes plugin: 28 skills, 8 commands, 3 tools (`bcc_delegate_contract`, `bcc_delivery_guard`, `bcc_research_query`), `pre_tool_call` privacy hook, 10 country packs, 18 CH/IT/ES HTTP sources as catalog entries.
- Portable Agent Plugins v1 package: routing-only, three skills, always-empty MCP.
- Offline golden evaluation: `tests/golden/uc2.yaml` and `tests/golden/mvp-catalog.yaml` both `approved` (jurist = `user-maintainer`).

## Build

```bash
npm install
npm run check          # lint + validation + 37 Node + 68 Python tests
npm run eval           # all goldens → dist/evaluation-report.json
npm run release:check  # checks + release validation + packaging → dist/release/
hermes plugins doctor dist/hermes-native --ci
hermes plugins validate dist/hermes-native --install-deps
hermes plugins validate dist/agent-plugins-v1
```

## Key Patterns

- Two artifacts, never point Hermes at the repo root (dual manifest).
- Release gate is fail-closed: unreviewed pack content, non-approved golden, manifest↔metadata mismatch, unsafe archive path or checksum error ⇒ no `dist/release/`.
- `technical_status: pass` ≠ MVP success; pilot adoption has no repository data source (`not_measured`).
- Devin reviews each PR asynchronously (~2–10 min): push `dev`, comment `@devin-ai-integration please review …`, then merge only when all threads are resolved.

## Next Steps

1. Nothing pending. If the user wants more, the agreed options are: (a) install the plugin in a real Hermes environment and exercise it end to end; (b) start product spec Fase 2 (light packs NL/AT/BE/SG/AE, new MCP sources, `/intl:compare` and `/intl:horizon`).
2. Any new legal content starts `UNREVIEWED`/`pending_jurist` and needs user-reported jurist approval before merge.
3. Merge, tag, release publication and deployment require explicit user approval each time.

## Cross-Project State

- `/Users/federicocesconi/Dev/.claude/session-state.md` — parent-level template, empty; do not delete or overwrite.
- `~/.claude/CLAUDE.md` — global NEXO rules and user profile (communicate in the user's language).
- Out of scope: the `redact-core` Devin comment belongs to `/Users/federicocesconi/Dev/anonymo.io`; nothing was modified there.
