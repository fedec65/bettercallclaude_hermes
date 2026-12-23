# Catalog Review Fixes (PR NousResearch/hermes-agent#171782, round 2) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the two `CHANGES_REQUESTED` findings from teknium1's 2026-12-22 review: (1) the privacy hook covers `web_extract`, `browser_exec`, `execute_code` and the README describes it as a wording check; (2) a deliverable carrying practice analyses cannot bypass the attorney sign-off by omitting `matter_id`.

**Architecture:** Two small, independent code fixes in the Python adapter, plus the doc wording the reviewer pinned, plus the release mechanics this repo requires: version bump 0.1.11 → 0.1.12, fresh byte-reproducible `dist/hermes-native` commit, full check suite, then the gated pipeline (push dev → PR → Devin → merge → catalog re-pin with sha+version together → review-thread reply).

**Tech Stack:** Python 3.11 (`unittest`), Node scripts (`npm run build/check/eval/release:check`), `gh` CLI / REST for the catalog PR.

**Spec:** teknium1 review of 2026-12-22 on NousResearch/hermes-agent#171782 (review submitted 2026-12-22T21:28:58Z) + catalog policy `NousResearch/hermes-agent/plugin-catalog/README.md`.

## Global Constraints

- Working branch is `dev`; `main` is only reached via PR dev→main → Devin review → merge (established pipeline; every push/PR/merge step below is a maintainer gate requiring explicit user authorization).
- `dist/hermes-native/` is committed and must be byte-reproducible: rebuild after every source change (`npm run build`), verify 0 diff on a second build, commit the subtree with the fix.
- Version must be bumped in all four places together: `plugin.yaml`, `plugin.json`, `package.json`, README badge (`README.md:6`).
- Golden files under `tests/golden/` must not be touched (docs/AGENTS.md §7). No golden change is needed: the `uc2-practice` evaluator path already sets `matter_id` (scripts/evaluate.mjs:313).
- `package-lock.json` stays at its current version (0.1.5) as in every previous release.
- Catalog update = new sha + new version together in `plugin-catalog/bettercallclaude-international.yaml` on fork `fedec65/hermes-agent`, branch `catalog/bettercallclaude`; PR body updated via `gh api -X PATCH repos/NousResearch/hermes-agent/pulls/171782 --input body.json` (`gh pr edit` fails: needs GraphQL `read:org` scope the token lacks).
- No thanks-language in the review reply (established style: state the fixes, mention `@teknium1`).

## Review Focus

- A benign `web_extract`/`browser_exec`/`execute_code` call (no privilege wording) must still pass — the fix adds these tools to the wording check, it must not blanket-block them. Pinned by Task 1 test.
- A `deliverable` with NO practice payloads and no `matter_id` must keep flowing through the unmanaged path unchanged. Pinned by every existing no-matter test in `tests/hermes/test_delivery.py` staying green.
- The matter-requirement error must surface even when the guard early-returns on schema errors (delivery.py:187 merges `gate_errors` into the early return — verified by construction; Task 2 test asserts the error on a payload that also has citation gaps).
- README claims must not exceed what the code does — the exact replacement wording is pinned in Task 1; reviewer re-checks both pinned lines (README.md:230, README.md:273).
- `privacy_decision` on the new tools must still run the full wording pipeline (strict=block, balanced=approve flagged, cloud=pass unless strong) — the new tools reuse the same code path by construction; Task 1 test pins strict/block.

---

### Task 1: Privacy hook covers `web_extract`, `browser_exec`, `execute_code`; README says wording check

**Files:**

- Modify: `hermes_bcc/privacy.py` (one line in `is_external_call`)
- Modify: `README.md` (lines 230 and 273 — identical byte-for-byte in `dist/hermes-native/README.md` after rebuild)
- Test: `tests/hermes/test_privacy.py`

**Interfaces:**

- Consumes: existing `privacy_decision(tool_name, args, mode, jurisdiction_modes=None, allow_ollama_exemption=False)`, `is_external_call(tool_name, args, allow_ollama_exemption=False)`.
- Produces: `is_external_call` returns `True` for the three new tool names (lowercased exact match, same set as `web_search`/`web_fetch`).

- [ ] **Step 1: Write the failing test**

In `tests/hermes/test_privacy.py`: extend the import line to include `is_external_call`:

```python
from hermes_bcc.privacy import is_external_call, privacy_decision, register_privacy_hook
```text

Add to `PrivacyTests`:

```python
    def test_web_extract_browser_exec_execute_code_are_wording_checked(self):
        for tool in ("web_extract", "browser_exec", "execute_code"):
            self.assertTrue(is_external_call(tool, {}))
            self.assertIsNone(privacy_decision(tool, {"prompt": "print(1)"}, "balanced"))
            self.assertEqual(
                privacy_decision(tool, {"prompt": "attorney-client privilege"}, "strict")["action"],
                "block",
            )
```text

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/hermes/test_privacy.py::PrivacyTests::test_web_extract_browser_exec_execute_code_are_wording_checked -v`
Expected: FAIL — `assertTrue(is_external_call(...))` is False for all three tools.

- [ ] **Step 3: Implement** — in `hermes_bcc/privacy.py`, `is_external_call`, replace

```python
    if normalized in {"web_search", "web_fetch"}:
```text

with

```python
    if normalized in {"web_search", "web_fetch", "web_extract", "browser_exec", "execute_code"}:
```text

No other change: `privacy_decision` already applies the full wording pipeline to anything `is_external_call` admits, and the native-legal block in `register_privacy_hook` is unaffected.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/hermes/test_privacy.py -v`
Expected: ALL PASS (new test plus existing suite).

- [ ] **Step 5: Reword README.md:230** — replace the line

```text
- **No client data goes to third-party sources.** Queries carry legal concepts only. The `pre_tool_call` hook enforces this to protect professional secrecy. Don't weaken or disable it.
```text

with

```text
- **Client data stays out of third-party sources by wording check.** Queries should carry legal concepts only. The `pre_tool_call` hook wording-checks `mcp__` tools, `web_search`, `web_fetch`, `web_extract`, `browser_exec`, `execute_code` and network commands in `terminal`/`bash` to protect professional secrecy; it is a wording check, not a guarantee. Don't weaken or disable it.
```text

- [ ] **Step 6: Reword README.md:273** — replace

```text
The fail-closed `pre_tool_call` hook blocks every other egress path, including direct calls to the configured MCP servers.
```text

with

```text
The fail-closed `pre_tool_call` hook wording-checks every covered egress path (`web_search`, `web_fetch`, `web_extract`, `browser_exec`, `execute_code`, network commands in `terminal`/`bash`) and always blocks direct calls to the configured MCP servers; the check matches privilege and confidentiality wording, it is not a guarantee.
```text

- [ ] **Step 7: Commit**

```bash
git add hermes_bcc/privacy.py tests/hermes/test_privacy.py README.md
git commit -m "fix(privacy): wording-check web_extract, browser_exec and execute_code; reword README guarantee"
```text

### Task 2: Practice deliverables require a recorded matter

**Files:**

- Modify: `hermes_bcc/delivery.py` (`matter_gate_errors`)
- Modify: `skills/intl-orchestrator/SKILL.md` (line 39, last sentence)
- Test: `tests/hermes/test_delivery.py`

**Interfaces:**

- Consumes: `valid_args()` helper (no `matter_id`), `_matter_dir()` / `_open_matter()` helpers, `matter_store({"operation": "record", ..., "section": "supervision", "entry": {...}})` — all already in `tests/hermes/test_delivery.py`.
- Produces: `matter_gate_errors` returns exactly one error string containing `requires a recorded matter` when `args["practice"]` is truthy and `args["matter_id"]` is falsy; behavior for non-practice args unchanged.

- [ ] **Step 1: Write the failing tests**

(a) New test:

```python
    def test_practice_without_matter_fails_delivery(self):
        args = valid_args()
        args["practice"] = [{
            "contract": "CorporateAnalysis", "version": "0.1",
            "run_id": "r", "agent": "corporate-expert", "created_at": "2026-12-15T12:00:00Z",
            "entity_and_form": [{"jurisdiction": "ch", "form": "Fixture",
                                 "capital": "uncertain", "governance": [], "source": "S-FIX-1"}],
            "transactions": [], "regulatory_filings": [],
            "open_issues": [], "confidence": 0.4, "sources": ["S-FIX-1"],
        }]
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("requires a recorded matter" in error for error in result["errors"]))
```text

(b) `test_sourced_practice_entries_require_citation_results` currently asserts `delivery_allowed` True after fixing the citation gap, which becomes impossible without a matter. Rework it to run on a clear matter with a recorded approval: after `args = valid_args()` add

```python
        self._matter_dir()
        self._open_matter("m-1", ["Client AG"], ["Opponent Srl"])
        args["matter_id"] = "m-1"
```text

and, after the citation result is appended and `args["citation"]["summary"]["match"] += 1` runs but before the final `assertTrue(result["delivery_allowed"])`, add

```python
        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": args["deliverable"]["run_id"], "decision": "approved",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
            },
        })
```text

(The first assertion block — citation error present, delivery false — stays as is; the sign-off error now appears next to it, which the assertions tolerate.)

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m pytest tests/hermes/test_delivery.py -v`
Expected: `test_practice_without_matter_fails_delivery` FAILS (no such error yet); the reworked citation test FAILS at the final `delivery_allowed` assertion (pending sign-off with no approval recorded).

- [ ] **Step 3: Implement** — in `hermes_bcc/delivery.py`, `matter_gate_errors`, insert before the `if not matter_id: return []` line:

```python
    if args.get("practice") and not matter_id:
        return ["A deliverable carrying practice analyses requires a recorded matter: "
                "pass matter_id (open one with /intl-matter)."]
```text

Note: `delivery_guard` merges `gate_errors` into its schema-error early return (line 187), so this error is reported even when other validation fails — by-design, no extra wiring.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest tests/hermes/test_delivery.py tests/hermes/test_uc2_pipeline.py -v`
Expected: ALL PASS. `test_unknown_practice_contract_fails_delivery` passes unchanged (its assertions survive the extra matter error; leave it untouched).

- [ ] **Step 5: Reword `skills/intl-orchestrator/SKILL.md:39`** — replace the final sentence

```text
Matters the user has not recorded carry no `matter_id` and follow the unmanaged path unchanged.
```text

with

```text
Matters the user has not recorded carry no `matter_id`; the unmanaged path applies only while the deliverable carries no practice analyses — before running any practice expert, open a matter with `/intl-matter` and pass its `matter_id` to `bcc_delivery_guard`, which fails a practice deliverable without one.
```text

Step 14 of the same skill needs no change (its sign-off wording already matches the enforced behavior).

- [ ] **Step 6: Commit**

```bash
git add hermes_bcc/delivery.py tests/hermes/test_delivery.py skills/intl-orchestrator/SKILL.md
git commit -m "fix(delivery): require a recorded matter for practice deliverables; align orchestrator skill"
```text

### Task 3: Version 0.1.12, CHANGELOG, fresh dist

**Files:**

- Modify: `plugin.yaml` (`version: 0.1.12`), `plugin.json` (`"version": "0.1.12"`), `package.json` (`"version": "0.1.12"`), `README.md:6` (badge `version-0.1.12-informational`), `CHANGELOG.md`
- Regenerate: `dist/hermes-native/` (committed build output)

- [ ] **Step 1: Bump the version in the four files** (values above, exact).

- [ ] **Step 2: Add the CHANGELOG entry** directly under `## [Unreleased]`:

```markdown
## [0.1.12] — 2026-12-23

Catalog review round 2 fixes (NousResearch/hermes-agent#171782).

- The `pre_tool_call` privacy hook now wording-checks `web_extract`, `browser_exec` and `execute_code` in addition to `mcp__` tools, `web_search`, `web_fetch` and network commands in `terminal`/`bash`; the README states the hook is a wording check on those tools, not a guarantee.
- A deliverable carrying practice analyses requires a recorded matter: `bcc_delivery_guard` fails closed when `practice` is set without `matter_id` (previously the attorney sign-off gate was silently skipped), and the orchestrator skill instructs opening a matter before running practice experts.
```text

- [ ] **Step 3: Rebuild and verify reproducibility**

Run: `npm run build && npm run build && git status --porcelain dist/`
Expected: second build produces zero diff (byte-reproducible; README.md is copied into the artifact by `scripts/build.mjs`).

- [ ] **Step 4: Commit**

```bash
git add plugin.yaml plugin.json package.json README.md CHANGELOG.md dist/hermes-native/
git commit -m "chore(release): 0.1.12 — catalog review round 2 fixes"
```text

### Task 4: Full verification (no gates touched)

**Files:** none (verification only).

- [ ] **Step 1: Run the full suite**

Run: `npm run check`
Expected: PASS — lint (171+ files), all Python tests (~139), all Node tests (43).

Run: `npm run eval`
Expected: 13/13 goldens TECHNICAL pass (no golden changed).

Run: `npm run release:check`
Expected: PASS (all goldens approved; no new golden in this round).

Run: `hermes plugins validate dist/hermes-native --install-deps && hermes plugins doctor dist/hermes-native --ci`
Expected: security scan safe, "1 requirements from pyproject", 5 tools / 1 hook.

- [ ] **Step 2: STOP — maintainer gate**

Report the green suite. Push, PR, merge and catalog re-pin each require explicit user authorization (established pattern; do not proceed without it).

### Task 5 (gated): Pipeline — push, PR, merge, catalog re-pin, reply

**Files:** none locally; remote: fork `fedec65/hermes-agent`, branch `catalog/bettercallclaude`, PR NousResearch/hermes-agent#171782.

- [ ] **Step 1 (auth: push):** push `dev` to origin.
- [ ] **Step 2 (auth: PR):** open PR dev→main on `fedec65/bettercallclaude_hermes`; wait for the Devin review; fix only verified findings with separate commits.
- [ ] **Step 3 (auth: merge):** squash-merge on green; capture the merge SHA — this is the catalog pin. Re-sync `dev` onto `main`.
- [ ] **Step 4 (auth: re-pin):** on the fork branch, update `plugin-catalog/bettercallclaude-international.yaml` via the Contents API (PUT with the file's blob sha — required gotcha): `sha:` = merge SHA, `version: "0.1.12"`.
- [ ] **Step 5:** update the PR body via `gh api -X PATCH repos/NousResearch/hermes-agent/pulls/171782 --input body.json`: pin/version to the merge SHA / 0.1.12, and extend the "Review follow-up" section mapping the two new findings to the fixes.
- [ ] **Step 6:** post the reply comment in the review thread: both findings fixed, per-point mapping, the exact README wording now used, mention `@teknium1` (no thanks; `requested_reviewers` REST 404s on external repos — the mention is the notification channel).
- [ ] **Step 7:** append the round outcome to `.claude/session-state.md` (review state, merge SHA, pin commit, next expected action = teknium1 re-review).
