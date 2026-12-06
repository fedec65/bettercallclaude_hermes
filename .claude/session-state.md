# Session State

Auto-maintained during conversation. Do not delete.

## Decisions & Architecture

- 2026-12-06: proposed a native Hermes plugin (`plugin.yaml` + `register(ctx)`) over shared skills, country packs, contracts and MCP configuration. Pure Agent Plugins v1 remains a reduced portable package because it cannot carry native agents or privacy hooks. Awaiting user approval before implementation.
- 2026-12-06: user approved the seven-sprint plan and M9.1 was executed. Native Hermes and Agent Plugins v1 must be separate distribution artifacts because Hermes v0.21.6 gives `plugin.yaml` precedence over a sibling `plugin.json`. Canonical native commands use hyphens (`/intl-legal`); Telegram menus use underscores (`/intl_legal`).
- 2026-12-06: M9.2 uses shared root sources with `npm run build` generating isolated `dist/hermes-native/` and `dist/agent-plugins-v1/` artifacts. The root native entry point uses a package-relative import (`.hermes_bcc.registration`) because Hermes does not add the plugin directory to `sys.path`.
- 2026-12-06: user requested Git activation and an initial baseline commit containing the completed and verified M9.1–M9.2 work.
- 2026-12-06: configured `origin` as `https://github.com/fedec65/bettercallclaude_hermes.git`; no push was requested or performed.
- 2026-12-06: created local `dev` from the initially unrelated `origin/main` (license-only), cherry-picked the baseline as commit `474445f`, pushed `origin/dev`, and opened PR #1 (`dev` → `main`): https://github.com/fedec65/bettercallclaude_hermes/pull/1. Merge is explicitly blocked until a Devin review arrives.

## Key Context

- The workspace currently contains documentation only: no implementation, package manifest, tests or Git metadata. Actual document paths are `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` and `docs/agent-contracts.md`, while `docs/AGENTS.md` references the future `docs/spec/` layout.
- Official Hermes documentation confirms Agent Plugins v1 loads skills plus stdio/Streamable HTTP MCP entries. Native Hermes plugins additionally support skill/command registration and blocking `pre_tool_call` hooks.
- Hermes `delegate_task` supports JSON Schema `output_schema`; children start with fresh context, inherit parent toolsets, and cannot ask the user for clarification. Main-session orchestration can keep the default flat delegation depth.
- M9.1 aligned all product/contract references to the actual `docs/` paths and recorded M9.1–M9.7 in `docs/AGENTS.md`. Native and portable spikes passed `hermes plugins doctor --ci` and `hermes plugins validate`; command registration was verified on Hermes v0.21.6. Markdown/npm project checks were unavailable because tooling is not implemented.
- M9.2 added native manifests/registration, installation-only `intl-legal` and `intl-jurisdiction` skills, empty canonical MCP configuration, isolated builds, lint/frontmatter/manifest validation and unit tests. Fresh verification passed: 7 Node tests, 2 Python tests, `npm run check`, and Hermes doctor/validate on both generated artifacts.
- `npm audit` reports four low-severity development-only transitive advisories through KaTeX; npm proposes a markdownlint-cli2 downgrade, which was not applied. Hermes `--install-deps` also emits a pre-existing bundled `solstice`/`httpx` warning while returning successful validation with zero plugin warnings.
- 2026-12-06: Devin PR #1 review identified three M9.2 defects; regression-first fixes now pass native skill metadata through `ctx.register_skill`, validate portable name/author shapes, and copy `LICENSE` into both artifacts. Fresh checks passed: 8 Node tests, 3 Python tests, build, and doctor/validate for both package formats.

## Modified Files
<!-- Files touched this session -->
- `plugin.yaml` (2026-12-06 19:04:53)
- `hermes_bcc/commands.py` (2026-12-06 19:03:17)
- `skills/intl-jurisdiction/SKILL.md` (2026-12-06 19:03:05)
- `skills/intl-legal/SKILL.md` (2026-12-06 19:03:05)
- `skills/intl-orchestrator/SKILL.md` (2026-12-06 19:03:05)
- `hermes_bcc/contracts.py` (2026-12-06 18:59:41)
- `tests/hermes/test_contracts.py` (2026-12-06 18:59:13)
- `scripts/validate.mjs` (2026-12-06 18:58:08)
- `scripts/validate.mjs` (2026-12-06 18:58:08)
- `package.json` (2026-12-06 18:58:08)
- `scripts/generate-contracts.mjs` (2026-12-06 18:58:08)
- `scripts/lib/contracts.mjs` (2026-12-06 18:57:16)
- `tests/scripts/contracts.test.mjs` (2026-12-06 18:56:11)
- `docs/superpowers/plans/2026-12-06-m9-3-contract-bridge.md` (2026-12-06 18:55:23)
- `pyproject.toml` (2026-12-06 18:37:03)
- `scripts/lib/manifests.mjs` (2026-12-06 17:29:41)
- `.gitignore` (2026-12-06 17:17:24)
- `__init__.py` (2026-12-06 15:32:15)
- `.mcp.json` (2026-12-06 15:28:58)
- `plugin.json` (2026-12-06 15:28:58)
- `scripts/lib/skills.mjs` (2026-12-06 15:28:17)
- `tests/scripts/validation.test.mjs` (2026-12-06 15:27:47)
- `hermes_bcc/__init__.py` (2026-12-06 15:26:55)
- `hermes_bcc/registration.py` (2026-12-06 15:26:55)
- `hermes_bcc/skills.py` (2026-12-06 15:26:55)
- `tests/hermes/test_registration.py` (2026-12-06 15:26:31)
- `scripts/build.mjs` (2026-12-06 15:25:43)
- `tests/scripts/build.test.mjs` (2026-12-06 15:25:16)
- `scripts/sync-mcp.mjs` (2026-12-06 15:24:49)
- `tests/scripts/sync-mcp.test.mjs` (2026-12-06 15:24:08)
- `.markdownlint-cli2.jsonc` (2026-12-06 15:23:14)
- `CHANGELOG.md` (2026-12-06 14:56:53)
- `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` (2026-12-06 14:49:56)
- `docs/agent-contracts.md` (2026-12-06 14:49:47)
- `docs/AGENTS.md` (2026-12-06 14:49:47)
- `/tmp/bcc-hermes-m91-command-probe.py` (2026-12-06 14:48:20)
- `/tmp/bcc-hermes-m91-spike/skills/intl-legal/SKILL.md` (2026-12-06 14:46:14)
- `/tmp/bcc-hermes-m91-spike/plugin.yaml` (2026-12-06 14:46:14)
- `.claude/session-state.md` (2026-12-06 14:37:36)

## Current Focus

- Proposed implementation plan for the Hermes Agents version of BetterCallClaude International; no source implementation has started.
- M9.1 documentation alignment and runtime spike completed; M9.2 scaffold has not started.
- M9.2 native and portable scaffolds, build toolchain and runtime verification completed. No legal orchestration or live MCP source is enabled.

## Next Steps

- Obtain approval for the native-Hermes/shared-core design, then align documentation paths and verify dual native/portable package discovery with `hermes plugins doctor . --ci` before building the scaffold.
- Start M9.2: define separate native and portable source/build layouts, add minimal manifests and registration, then wire the project validation commands.
- Start M9.3: generate the contract JSON Schemas, bridge them to `delegate_task.output_schema`, and replace installation-only skills with the first orchestrator/resolver role workflows. Keep live MCP disabled until the M9.5 privacy hook is complete.
- 2026-12-06: PR #1 now includes review-fix commit `06dbbdb`; wait for a fresh Devin review and successful checks before merging `dev` into `main`.
- 2026-12-06: replied in all three original Devin review threads with the relevant fix, regression coverage, and successful verification for commit `06dbbdb`.
- 2026-12-06: pushed folded-YAML fix `11dfb69`, replied to the new Devin thread with verification evidence, and explicitly requested another review. Merge remains pending.
- 2026-12-06: Devin resolved all review threads on `11dfb69`; PR #1 merged into remote `main` as `39a2319` at 2026-12-06T17:42:04Z. Remote/local `main` is synchronized, local `dev` remains checked out, and the next implementation milestone is M9.3.
- 2026-12-06: M9.3 started on `dev` with inline execution and a green baseline. Detailed plan: `docs/superpowers/plans/2026-12-06-m9-3-contract-bridge.md`. Hermes `output_schema` requires raw JSON, while direct agent output uses one `bcc-contract` fence; the native bridge will force synchronous delegation and return `AgentError` for invalid results.
- 2026-12-06: M9.3 implementation completed in commits `7e03589`, `02bc8ba`, and `a1b2157`: ten generated schemas, registered `bcc_delegate_contract`, four role/command skills, and CLI injection. Native manifest declares `provides_tools: [bcc_delegate_contract]`. Verification passed with 11 Node tests, 15 Python tests, native/portable doctor and validate, plus a packaged tool/command probe using mocked delegation and no live sources.
- 2026-12-06: no automatic Devin re-review arrived within 30 minutes; explicitly requested a review of `06dbbdb` via PR comment and restarted monitoring. `main` remains unchanged pending that review.
- 2026-12-06: Devin's second review marked the original three findings resolved but found folded YAML descriptions were reduced to `>-` by the line parser. Replaced it with Hermes `hermes_yaml.safe_load`; standalone tests use declared optional-test dependency PyYAML. This avoids requiring PyYAML in Hermes's host process, where `doctor` does not load validation-isolated dependencies. Fresh checks passed: 8 Node tests, 4 Python tests, build, and native/portable doctor/validate.
- 2026-12-06: pushed M9.3 through final commit `3ec0448` and opened PR #2 (`dev` → `main`): https://github.com/fedec65/bettercallclaude_hermes/pull/2. Awaiting Devin review before merge.
- 2026-12-06: Devin PR #2 found four issues. Fixes now use public `get_active_subagent_parent` plus direct synchronous `delegate_task`, advertise requested result or `AgentError`, enforce literal unions, and omit the native orchestrator from portable builds with a direct reduced path. Fresh checks: 11 Node tests, 18 Python tests, both Hermes formats, and runtime probes validating success plus preserved `AgentError`.
- 2026-12-06: pushed review fixes as `1c81ad7`, replied to all four Devin threads, and explicitly requested re-review. PR #2 remains unmerged pending the result.
- 2026-12-06: follow-up Devin review resolved those four findings and added three portable/schema cases. Prompts now use the resolver's advertised same-package namespace, wait for blocking questions, and contracts define `FactRef`/`DocumentRef`. Portable-only runtime lookup passed with generated namespace `agent-plugin-bettercallclaude-international-281da3ac`; 19 Python tests and contract generator tests pass.
