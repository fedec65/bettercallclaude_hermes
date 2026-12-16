# Phase C — Firm functions (conflict check, matter management, supervision) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the three firm functions of Phase C — deterministic conflict check at intake (C1), local-only matter management (C2), responsible-attorney supervision for practice deliverables (C3) — plus goldens and docs (C4).

**Architecture:** One new native tool `bcc_matter_store` (local FS only, zero network) owns matter files and the deterministic conflict check. `bcc_research_query` gains an optional `matter_id` gate that refuses `confirmed_conflict` matters (fail-closed). `bcc_delivery_guard` gains an optional `matter_id` gate blocking `confirmed_conflict` and requiring a supervision approval entry for practice deliverables. Two new slash commands (`/intl-matter`, `/intl-supervise`, TUI-only) wrap the same tool. Two new `firm-gate` goldens exercise the blocked and supervised paths through the offline evaluator.

**Tech Stack:** Python 3 (Hermes native adapter, stdlib only), Node >= 22 (evaluator/validation), JSON Schema 2020-12 generated from `docs/agent-contracts.md`.

**Design spec:** `docs/superpowers/specs/2026-12-16-phase-c-firm-functions-design.md` (maintainer-approved).

## Global Constraints

- Work on branch `dev`. Conventional Commits in English. Prompts/docs in English.
- Never edit files under `schemas/` by hand — always `npm run generate:contracts` after changing `docs/agent-contracts.md`. Enum style in contract examples: `"a | b | c"` with **no comment after the dash** (comment would end up in the last enum value).
- Every property added to a contract example JSON block becomes `required` (generator convention) — update every payload validated against that schema in the same task.
- Never invent legal facts, citations, endpoints. Fixtures stay synthetic (fixture-only sources, `example.invalid`).
- Never weaken the privacy hook (`hermes_bcc/privacy.py`) — it must not change at all in this plan.
- Never edit expected outcomes in an existing golden to make a test pass (`docs/AGENTS.md` §7).
- Count-encoding tests (tools, commands, skills, MatterIntake `required` list, golden case list, citation metrics) are updated to the **new true facts** — never weakened.
- Unit tests never call live APIs; goldens are offline.
- Each task ends with its own tests green and a commit.

---

### Task 1: Extend the `MatterIntake` contract with adverse parties and conflict check

**Files:**

- Modify: `docs/agent-contracts.md:89-115` (§1 example block + Required line + description)
- Modify: `tests/scripts/contracts.test.mjs:68-81` (MatterIntake required assertion)
- Modify: `tests/hermes/test_contracts.py:126-145` (intake test payload)
- Modify: `fixtures/uc2/pipeline.json` (intake payload)
- Modify: `fixtures/practice-corporate/pipeline.json`, `fixtures/practice-data-protection/pipeline.json`, `fixtures/practice-employment/pipeline.json`, `fixtures/practice-litigation/pipeline.json` (intake payloads)
- Generated: `schemas/matter-intake.schema.json`

**Interfaces:**

- Consumes: contract generator conventions (`scripts/lib/contracts.mjs` — every example property becomes required; `"a | b | c"` splits into an anyOf of consts).
- Produces: `MatterIntake.required` gains `adverse_parties` and `conflict_check` (appended at the end of the example object → appended at the end of `required`). `conflict_check` is `"clear | potential_conflict | confirmed_conflict | null"` (null = not yet checked at intake). All later tasks and fixtures rely on these exact names.

- [ ] **Step 1: Write the failing test updates**

In `tests/scripts/contracts.test.mjs`, update the required assertion (lines 70-80):

```js
  assert.deepEqual(schemas.get('MatterIntake').required, [
    'contract',
    'version',
    'run_id',
    'agent',
    'created_at',
    'user_language',
    'privacy_mode',
    'intent',
    'question',
    'adverse_parties',
    'conflict_check',
  ]);
```

In `tests/hermes/test_contracts.py`, extend the `intake` dict in `test_generated_schemas_enforce_literal_choices_and_valid_unions` (line 126):

```python
        intake = {
            "contract": "MatterIntake",
            "version": "0.1",
            "run_id": "2026-12-06-test-run",
            "agent": "intl-orchestrator",
            "created_at": "2026-12-06T14:30:00Z",
            "user_language": "en",
            "user_jurisdiction": None,
            "privacy_mode": "strict",
            "intent": "research",
            "question": "Which jurisdictions are connected?",
            "adverse_parties": [],
            "conflict_check": None,
        }
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `npm test -- tests/scripts/contracts.test.mjs` (or `node --test tests/scripts/contracts.test.mjs`)
Expected: FAIL — `required` does not contain `adverse_parties`/`conflict_check`.

Run: `python3 -m unittest tests.hermes.test_contracts -v`
Expected: FAIL — the extended payload is rejected by the current schema (additional keys allowed, but the schema assert in the Node test is the real gate; the Python test will keep passing until the fixture payloads break — this is expected).

- [ ] **Step 3: Update the contract source**

In `docs/agent-contracts.md` §1, replace the `parties` block and add the two new fields (insert `adverse_parties` and `conflict_check` **after** `parties`, before `documents`):

```json
  "parties": [
    { "placeholder": "PARTY_A", "type": "natural_person | company | state | other", "seat_or_residence": "JurisdictionCode | null" }
  ],
  "adverse_parties": [
    { "placeholder": "ADVERSARY_A", "type": "natural_person | company | state | other", "seat_or_residence": "JurisdictionCode | null" }
  ],
  "conflict_check": "clear | potential_conflict | confirmed_conflict | null",
```

Update the Required line:

```text
Required: envelope, `user_language`, `privacy_mode`, `intent`, `question`, `adverse_parties`, `conflict_check`.
```

Add one sentence to the §1 prose: `adverse_parties` records the opposing side as anonymised placeholders (real names live only in the local matter file, see Phase C); `conflict_check` is filled by the native conflict check (`bcc_matter_store`) and is `null` until the check has run.

- [ ] **Step 4: Regenerate schemas and update fixture intakes**

```bash
npm run generate:contracts
```

In each of the 5 pipeline fixtures, add to the `intake` object (after `"parties"`, mirroring the contract):

```json
    "adverse_parties": [],
    "conflict_check": null,
```

Note: `fixtures/uc2/pipeline.json` intake has `"parties": []` — same addition. `tests/hermes/test_uc2_pipeline.py:83` validates this intake against the schema, so it must be updated in this task.

- [ ] **Step 5: Run all affected tests**

Run: `npm test`
Expected: PASS (contracts.test.mjs green).

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: PASS (test_contracts.py and test_uc2_pipeline.py green).

- [ ] **Step 6: Commit**

```bash
git add docs/agent-contracts.md schemas/ tests/scripts/contracts.test.mjs tests/hermes/test_contracts.py fixtures/
git commit -m "feat(contracts): extend MatterIntake with adverse_parties and conflict_check (Phase C1)"
```

---

### Task 2: Matter store core — files, normalization, deterministic conflict check

**Files:**

- Create: `hermes_bcc/matter.py`
- Test: `tests/hermes/test_matter.py`

**Interfaces:**

- Consumes: nothing (stdlib only).
- Produces (exact signatures used by Tasks 3-5 and the evaluator harness):
  - `class MatterError(Exception)`
  - `matter_dir() -> Path` — resolves `$BCC_MATTER_DIR`, raises `MatterError` if unset/missing
  - `matter_path(matter_id: str) -> Path` — validates `^[A-Za-z0-9][A-Za-z0-9_-]*$`
  - `new_matter(matter_id: str) -> dict`
  - `load_matter(path: Path) -> dict` — raises `MatterError` on missing/corrupt file (never best-effort)
  - `save_matter(path: Path, matter: dict) -> None`
  - `normalize_party_name(name: str) -> str` — NFKD, strip accents, lowercase, alnum tokens, drop legal-form tokens
  - `conflict_check(parties: list, adverse_parties: list, other_matters: dict) -> tuple[str, list]` — returns `(result, detail)` where result is `clear|potential_conflict|confirmed_conflict` and detail is a list of `{"name", "matched_matter", "kind": "exact|fuzzy"}`
  - `supervision_decision(matter: dict, deliverable_ref: str) -> str | None` — last matching entry's `decision`, or `None`

- [ ] **Step 1: Write the failing tests**

Create `tests/hermes/test_matter.py`:

```python
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hermes_bcc.matter import (
    MatterError,
    conflict_check,
    load_matter,
    matter_dir,
    matter_path,
    new_matter,
    normalize_party_name,
    save_matter,
    supervision_decision,
)


class MatterCoreTests(unittest.TestCase):
    def test_matter_dir_requires_configured_existing_directory(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(MatterError):
                matter_dir()
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"BCC_MATTER_DIR": directory}):
                self.assertEqual(matter_dir(), Path(directory))
            with patch.dict(os.environ, {"BCC_MATTER_DIR": str(Path(directory) / "missing")}):
                with self.assertRaises(MatterError):
                    matter_dir()

    def test_matter_path_rejects_unsafe_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"BCC_MATTER_DIR": directory}):
                with self.assertRaises(MatterError):
                    matter_path("../escape")
                with self.assertRaises(MatterError):
                    matter_path("a b")
                self.assertEqual(matter_path("m-1").name, "m-1.matter.json")

    def test_roundtrip_and_corrupt_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "m-1.matter.json"
            matter = new_matter("m-1")
            save_matter(path, matter)
            self.assertEqual(load_matter(path)["matter_id"], "m-1")
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(MatterError):
                load_matter(path)
            with self.assertRaises(MatterError):
                load_matter(Path(directory) / "missing.matter.json")

    def test_normalization_strips_accents_punctuation_and_legal_forms(self):
        self.assertEqual(normalize_party_name("Sàrl ExampleCo S.à r.l."), "exampleco")
        self.assertEqual(normalize_party_name("ExampleCo GmbH"), "exampleco")
        self.assertEqual(normalize_party_name("EXAMPLECO, Ltd."), "exampleco")
        self.assertEqual(normalize_party_name("Two Words AG"), "two words")

    def test_conflict_check_cross_side_exact_is_confirmed(self):
        other = {"matter-alpha": {"intake": {"parties": ["ExampleCo Ltd"], "adverse_parties": ["Stranger GmbH"]}}}
        result, detail = conflict_check(["NewClient AG"], ["exampleco gmbh"], other)
        self.assertEqual(result, "confirmed_conflict")
        self.assertEqual(detail[0]["matched_matter"], "matter-alpha")
        self.assertEqual(detail[0]["kind"], "exact")

    def test_conflict_check_same_name_both_sides_of_new_intake_is_confirmed(self):
        result, _ = conflict_check(["ExampleCo Ltd"], ["ExampleCo AG"], {})
        self.assertEqual(result, "confirmed_conflict")

    def test_conflict_check_fuzzy_partial_match_is_potential(self):
        other = {"matter-alpha": {"intake": {"parties": ["Alpine Fresh Produce AG"], "adverse_parties": []}}}
        result, detail = conflict_check(["Alpine Produce AG"], ["Unrelated Srl"], other)
        self.assertEqual(result, "potential_conflict")
        self.assertEqual(detail[0]["kind"], "fuzzy")

    def test_conflict_check_no_match_is_clear(self):
        other = {"matter-alpha": {"intake": {"parties": ["Someone Else AG"], "adverse_parties": []}}}
        self.assertEqual(conflict_check(["NewClient AG"], ["Unrelated Srl"], other), ("clear", []))

    def test_supervision_decision_returns_last_matching_entry(self):
        matter = {"supervision": [
            {"deliverable_ref": "d1", "decision": "rejected"},
            {"deliverable_ref": "d1", "decision": "approved"},
            {"deliverable_ref": "d2", "decision": "approved"},
        ]}
        self.assertEqual(supervision_decision(matter, "d1"), "approved")
        self.assertIsNone(supervision_decision(matter, "d3"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.hermes.test_matter -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'hermes_bcc.matter'`.

- [ ] **Step 3: Implement `hermes_bcc/matter.py`**

```python
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path


FORM_TOKENS = {
    "ab", "ad", "ag", "aps", "as", "bv", "cia", "corp", "corporation", "doo",
    "gmbh", "inc", "incorporated", "kgaa", "lda", "llc", "ltd", "ltda", "nv",
    "ood", "oy", "plc", "pty", "sa", "sarl", "sl", "spa", "srl", "sro", "zrt",
}

FUZZY_THRESHOLD = 0.5


class MatterError(Exception):
    pass


def matter_dir():
    configured = os.environ.get("BCC_MATTER_DIR")
    if not configured:
        raise MatterError(
            "BCC_MATTER_DIR is not configured; set it to the operator's local matter directory."
        )
    path = Path(configured).expanduser()
    if not path.is_dir():
        raise MatterError(f"Matter directory {path} does not exist or is not a directory.")
    return path


def matter_path(matter_id):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", matter_id or ""):
        raise MatterError(f"Invalid matter_id {matter_id!r}.")
    return matter_dir() / f"{matter_id}.matter.json"


def new_matter(matter_id):
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "matter_id": matter_id,
        "opened_at": now,
        "status": "open",
        "intake": {
            "parties": [],
            "adverse_parties": [],
            "conflict_check": None,
            "conflict_detail": [],
        },
        "research_log": [],
        "drafts": [],
        "decisions": [],
        "supervision": [],
    }


def load_matter(path):
    try:
        matter = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise MatterError(f"Matter file {path.name} is missing or corrupt: {error}.")
    if not isinstance(matter, dict) or matter.get("matter_id") is None:
        raise MatterError(f"Matter file {path.name} is not a valid matter record.")
    return matter


def save_matter(path, matter):
    path.write_text(json.dumps(matter, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize_party_name(name):
    decomposed = unicodedata.normalize("NFKD", name or "")
    ascii_only = "".join(char for char in decomposed if not unicodedata.combining(char))
    tokens = re.findall(r"[a-z0-9]+", ascii_only.lower())
    return " ".join(token for token in tokens if token not in FORM_TOKENS)


def _tokens(normalized):
    return set(normalized.split())


def _similarity(left, right):
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def conflict_check(parties, adverse_parties, other_matters):
    """Deterministic cross-matter conflict check.

    confirmed_conflict: an exact normalized match where the same name appears
    on opposing sides (new intake vs an existing matter, or both sides of the
    new intake). potential_conflict: fuzzy token overlap only. No LLM involved.
    """
    detail = []
    confirmed = False
    potential = False
    new_party_norms = [(name, normalize_party_name(name)) for name in parties]
    new_adverse_norms = [(name, normalize_party_name(name)) for name in adverse_parties]

    party_set = {norm for _, norm in new_party_norms if norm}
    for name, norm in new_adverse_norms:
        if norm and norm in party_set:
            confirmed = True
            detail.append({"name": name, "matched_matter": None, "kind": "exact"})

    for other_id, other in sorted(other_matters.items()):
        intake = other.get("intake", {})
        other_parties = {normalize_party_name(name) for name in intake.get("parties", [])}
        other_adverse = {normalize_party_name(name) for name in intake.get("adverse_parties", [])}
        for name, norm in new_party_norms:
            if norm and norm in other_adverse:
                confirmed = True
                detail.append({"name": name, "matched_matter": other_id, "kind": "exact"})
        for name, norm in new_adverse_norms:
            if norm and norm in other_parties:
                confirmed = True
                detail.append({"name": name, "matched_matter": other_id, "kind": "exact"})
        others_all = {norm for norm in other_parties | other_adverse if norm}
        for name, norm in new_party_norms + new_adverse_norms:
            if not norm:
                continue
            tokens = _tokens(norm)
            for other_norm in others_all:
                if norm != other_norm and _similarity(tokens, _tokens(other_norm)) >= FUZZY_THRESHOLD:
                    potential = True
                    detail.append({"name": name, "matched_matter": other_id, "kind": "fuzzy"})

    if confirmed:
        return "confirmed_conflict", detail
    if potential:
        return "potential_conflict", detail
    return "clear", detail


def supervision_decision(matter, deliverable_ref):
    for entry in reversed(matter.get("supervision", [])):
        if entry.get("deliverable_ref") == deliverable_ref:
            return entry.get("decision")
    return None
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.hermes.test_matter -v`
Expected: PASS (9 tests).

- [ ] **Step 5: Commit**

```bash
git add hermes_bcc/matter.py tests/hermes/test_matter.py
git commit -m "feat(matter): local matter store core with deterministic conflict check (Phase C1/C2)"
```

---

### Task 3: `bcc_matter_store` tool and registration

**Files:**

- Modify: `hermes_bcc/matter.py` (add `matter_store(args)` handler + `register_matter_store(ctx)`)
- Modify: `hermes_bcc/registration.py` (wire registration)
- Modify: `plugin.yaml` (provides_tools)
- Modify: `tests/hermes/test_registration.py:152-157` (tool set assertion)
- Test: `tests/hermes/test_matter.py` (extend with `MatterStoreToolTests`)

**Interfaces:**

- Consumes: Task 2 functions; `agent_error` from `hermes_bcc/contracts.py`.
- Produces:
  - `matter_store(args: dict) -> str` (JSON). `args`: `operation` (`open|record|continue|close|read`), `matter_id`, optional `section` (`intake|research_log|drafts|decisions|supervision`), optional `entry` (dict), optional `run_id`. Success: `{"success": true, "matter": <matter dict>}`. Failure: an `AgentError` envelope (`code: "matter_unavailable"`).
  - `register_matter_store(ctx)` — registers `bcc_matter_store` in toolset `bettercallclaude-international`.
  - Plugin tool set becomes `{bcc_delegate_contract, bcc_delivery_guard, bcc_matter_store, bcc_research_query, bcc_source_select}`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/hermes/test_matter.py`:

```python
from hermes_bcc.contracts import agent_error  # noqa: F401  (kept for envelope shape reference)
from hermes_bcc.matter import matter_store, register_matter_store


class MatterStoreToolTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        patcher = patch.dict(os.environ, {"BCC_MATTER_DIR": self._tmp.name})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_open_record_read_close_lifecycle(self):
        opened = json.loads(matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"}))
        self.assertTrue(opened["success"])
        self.assertEqual(opened["matter"]["status"], "open")

        recorded = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake",
            "entry": {"parties": ["Client AG"], "adverse_parties": ["Opponent Srl"]},
        }))
        self.assertTrue(recorded["success"])
        self.assertEqual(recorded["matter"]["intake"]["conflict_check"], "clear")

        for section in ("research_log", "drafts", "decisions"):
            result = json.loads(matter_store({
                "operation": "record", "matter_id": "m-1", "run_id": "r",
                "section": section, "entry": {"ref": section},
            }))
            self.assertTrue(result["success"], result)

        read = json.loads(matter_store({"operation": "read", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(read["matter"]["research_log"], [{"ref": "research_log"}])

        closed = json.loads(matter_store({"operation": "close", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(closed["matter"]["status"], "closed")
        # close = archive, file still exists and stays readable
        self.assertTrue(json.loads(matter_store({"operation": "read", "matter_id": "m-1", "run_id": "r"}))["success"])

    def test_record_intake_computes_confirmed_conflict_against_existing_matter(self):
        first = json.loads(matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"}))
        self.assertTrue(first["success"])
        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake", "entry": {"parties": ["ExampleCo Ltd"], "adverse_parties": []},
        })
        matter_store({"operation": "open", "matter_id": "m-2", "run_id": "r"})
        second = json.loads(matter_store({
            "operation": "record", "matter_id": "m-2", "run_id": "r",
            "section": "intake", "entry": {"parties": ["NewClient AG"], "adverse_parties": ["ExampleCo"]},
        }))
        self.assertEqual(second["matter"]["intake"]["conflict_check"], "confirmed_conflict")
        self.assertEqual(second["matter"]["intake"]["conflict_detail"][0]["matched_matter"], "m-1")

    def test_record_supervision_requires_approval_fields(self):
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        bad = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision", "entry": {"decision": "approved"},
        }))
        self.assertEqual(bad["contract"], "AgentError")
        good = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": "d1", "decision": "approved",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
            },
        }))
        self.assertTrue(good["success"], good)

    def test_unknown_operation_and_unconfigured_dir_fail_closed(self):
        bad_op = json.loads(matter_store({"operation": "delete", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(bad_op["contract"], "AgentError")
        with patch.dict(os.environ, {}, clear=True):
            result = json.loads(matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(result["contract"], "AgentError")
        self.assertIn("BCC_MATTER_DIR", result["message"])

    def test_duplicate_open_fails(self):
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        again = json.loads(matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(again["contract"], "AgentError")

    def test_tool_registration(self):
        class Context:
            def register_tool(self, name, toolset, schema, handler, **kwargs):
                self.name = name
                self.toolset = toolset
                self.handler = handler

        context = Context()
        register_matter_store(context)
        self.assertEqual(context.name, "bcc_matter_store")
        self.assertEqual(context.toolset, "bettercallclaude-international")
        result = json.loads(context.handler({"operation": "open", "matter_id": "m-reg", "run_id": "r"}))
        self.assertTrue(result["success"])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.hermes.test_matter -v`
Expected: FAIL with `ImportError: cannot import name 'matter_store'`.

- [ ] **Step 3: Implement the tool handler**

Append to `hermes_bcc/matter.py`:

```python
def _matter_error(run_id, error):
    return {
        "contract": "AgentError",
        "version": "0.1",
        "run_id": run_id or "matter-store",
        "agent": "matter-manager",
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "code": "matter_unavailable",
        "message": str(error),
        "recoverable": True,
        "suggested_next_step": (
            "Correct the matter operation or configure BCC_MATTER_DIR; "
            "do not retry against a corrupt matter file."
        ),
    }


def _other_matters(current_id):
    others = {}
    for path in sorted(matter_dir().glob("*.matter.json")):
        if path.stem.removesuffix(".matter") == current_id:
            continue
        other = load_matter(path)
        others[other["matter_id"]] = other
    return others


def _record(matter, section, entry):
    if section == "intake":
        if not isinstance(entry, dict):
            raise MatterError("intake entry must be an object with parties/adverse_parties.")
        if "parties" in entry:
            matter["intake"]["parties"] = entry["parties"]
        if "adverse_parties" in entry:
            matter["intake"]["adverse_parties"] = entry["adverse_parties"]
        result, detail = conflict_check(
            matter["intake"]["parties"],
            matter["intake"]["adverse_parties"],
            _other_matters(matter["matter_id"]),
        )
        matter["intake"]["conflict_check"] = result
        matter["intake"]["conflict_detail"] = detail
        return
    if section in {"research_log", "drafts", "decisions"}:
        matter[section].append(entry)
        return
    if section == "supervision":
        required = {"deliverable_ref", "decision", "approved_by", "approved_at"}
        if not isinstance(entry, dict) or not required.issubset(entry):
            raise MatterError(f"supervision entry requires {sorted(required)}.")
        if entry["decision"] not in {"approved", "rejected"}:
            raise MatterError("supervision decision must be approved or rejected.")
        matter["supervision"].append(entry)
        return
    raise MatterError(f"Unknown record section {section!r}.")


def matter_store(args):
    run_id = args.get("run_id")
    operation = args.get("operation")
    matter_id = args.get("matter_id")
    try:
        if operation == "open":
            path = matter_path(matter_id)
            if path.exists():
                raise MatterError(f"Matter {matter_id} already exists.")
            matter = new_matter(matter_id)
            save_matter(path, matter)
        elif operation in {"record", "continue", "close", "read"}:
            path = matter_path(matter_id)
            matter = load_matter(path)
            if operation == "record":
                _record(matter, args.get("section"), args.get("entry"))
                save_matter(path, matter)
            elif operation == "close":
                matter["status"] = "closed"
                save_matter(path, matter)
            # continue/read fall through: return the loaded matter
        else:
            raise MatterError(f"Unknown operation {operation!r}.")
    except MatterError as error:
        return json.dumps(_matter_error(run_id, error), ensure_ascii=False)
    return json.dumps({"success": True, "matter": matter}, ensure_ascii=False)


def register_matter_store(ctx):
    ctx.register_tool(
        "bcc_matter_store",
        toolset="bettercallclaude-international",
        schema={
            "name": "bcc_matter_store",
            "description": (
                "Open, record, continue, close, or read a local matter file. "
                "Local filesystem only: this tool never makes network calls."
            ),
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "operation": {"type": "string"},
                    "matter_id": {"type": "string"},
                    "section": {"type": "string"},
                    "entry": {"type": "object"},
                    "run_id": {"type": "string"},
                },
                "required": ["operation", "matter_id"],
            },
        },
        handler=matter_store,
        description="Local-only matter management; never touches the network.",
    )
```

Note: `_matter_error` intentionally mirrors `agent_error` but keeps `code: "matter_unavailable"` — import `agent_error` from `.contracts` instead if you prefer a single source; do not change the code value.

Wire it in `hermes_bcc/registration.py`:

```python
from .matter import register_matter_store
```

and add `register_matter_store(ctx)` after `register_delivery_guard(ctx)`.

Add to `plugin.yaml` `provides_tools` (alphabetical position after `bcc_delivery_guard`):

```yaml
  - bcc_matter_store
```

- [ ] **Step 4: Update the registration test**

In `tests/hermes/test_registration.py`, update the tool set assertion:

```python
        self.assertEqual(set(context.tools), {
            "bcc_delegate_contract",
            "bcc_delivery_guard",
            "bcc_matter_store",
            "bcc_research_query",
            "bcc_source_select",
        })
```

- [ ] **Step 5: Run tests**

Run: `python3 -m unittest tests.hermes.test_matter tests.hermes.test_registration -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add hermes_bcc/matter.py hermes_bcc/registration.py plugin.yaml tests/hermes/test_matter.py tests/hermes/test_registration.py
git commit -m "feat(matter): bcc_matter_store native tool, local-only with zero network (Phase C2)"
```

---

### Task 4: Research conflict gate in `bcc_research_query`

**Files:**

- Modify: `hermes_bcc/research.py:43-58` (tool schema + gate)
- Test: `tests/hermes/test_research.py` (extend)

**Interfaces:**

- Consumes: `matter_path`, `load_matter`, `MatterError` from `hermes_bcc.matter` (Task 2).
- Produces: `bcc_research_query` accepts optional `matter_id`; on `confirmed_conflict` returns an `AgentError` envelope with `code: "conflict_blocked"` and makes **no** `ctx.call_mcp` call; missing/corrupt matter file fails closed with `code: "privacy_blocked"`.

- [ ] **Step 1: Write the failing test**

Append to `tests/hermes/test_research.py`:

```python
import os
import tempfile
from unittest.mock import patch

from hermes_bcc.matter import matter_store


class ResearchMatterGateTests(unittest.TestCase):
    def _open_and_record(self, directory, matter_id, parties, adverse):
        with patch.dict(os.environ, {"BCC_MATTER_DIR": directory}):
            matter_store({"operation": "open", "matter_id": matter_id, "run_id": "r"})
            return json.loads(matter_store({
                "operation": "record", "matter_id": matter_id, "run_id": "r",
                "section": "intake",
                "entry": {"parties": parties, "adverse_parties": adverse},
            }))

    def test_confirmed_conflict_matter_blocks_research_before_mcp(self):
        with tempfile.TemporaryDirectory() as directory:
            self._open_and_record(directory, "m-1", ["ExampleCo Ltd"], [])
            recorded = self._open_and_record(directory, "m-2", ["NewClient AG"], ["ExampleCo"])
            self.assertEqual(recorded["matter"]["intake"]["conflict_check"], "confirmed_conflict")
            with patch.dict(os.environ, {"BCC_MATTER_DIR": directory}):
                context = Context()
                request = public_request()
                request["matter_id"] = "m-2"
                result = json.loads(research_query(context, request))
                self.assertEqual(result["contract"], "AgentError")
                self.assertEqual(result["code"], "conflict_blocked")
                self.assertEqual(context.calls, [])

    def test_clear_matter_researches_normally(self):
        with tempfile.TemporaryDirectory() as directory:
            self._open_and_record(directory, "m-1", ["Client AG"], ["Opponent Srl"])
            with patch.dict(os.environ, {"BCC_MATTER_DIR": directory}):
                context = Context()
                request = public_request()
                request["matter_id"] = "m-1"
                result = json.loads(research_query(context, request))
                self.assertTrue(result["success"])
                self.assertEqual(len(context.calls), 1)

    def test_missing_matter_fails_closed_before_mcp(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"BCC_MATTER_DIR": directory}):
                context = Context()
                request = public_request()
                request["matter_id"] = "missing"
                result = json.loads(research_query(context, request))
                self.assertEqual(result["contract"], "AgentError")
                self.assertEqual(result["code"], "privacy_blocked")
                self.assertEqual(context.calls, [])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.hermes.test_research -v`
Expected: FAIL — `matter_id` is ignored (the conflict test sees `context.calls` non-empty and no `conflict_blocked`).

- [ ] **Step 3: Implement the gate**

In `hermes_bcc/research.py`, extend the tool schema properties with `"matter_id": {"type": "string"}` and insert the gate in `research_query` immediately after the tool-name regex check (before `find_source`):

```python
    matter_id = args.get("matter_id")
    if matter_id:
        from .matter import MatterError, load_matter, matter_path
        try:
            matter = load_matter(matter_path(matter_id))
        except MatterError as error:
            return json.dumps(privacy_error(run_id, f"Matter gate failed closed: {error}"))
        if matter["intake"].get("conflict_check") == "confirmed_conflict":
            return json.dumps(agent_error(
                run_id,
                "intl-legal-researcher",
                f"Matter {matter_id} has a confirmed conflict; live retrieval is blocked for this matter.",
                code="conflict_blocked",
                suggested_next_step=(
                    "Resolve the conflict of interest before any research spend; "
                    "do not retry retrieval on this matter."
                ),
            ))
```

- [ ] **Step 4: Run tests**

Run: `python3 -m unittest tests.hermes.test_research -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add hermes_bcc/research.py tests/hermes/test_research.py
git commit -m "feat(research): block live retrieval on confirmed-conflict matters (Phase C1)"
```

---

### Task 5: Delivery guard — conflict block and supervision gate

**Files:**

- Modify: `hermes_bcc/delivery.py` (tool schema + `matter_gate_errors` + call sites)
- Test: `tests/hermes/test_delivery.py` (extend)

**Interfaces:**

- Consumes: Task 2/3 functions; `valid_args()` pattern already in the test file.
- Produces: `bcc_delivery_guard` accepts optional `matter_id` and `deliverable_ref`. With `matter_id`, the guard (in order, before any schema validation):
  1. matter file missing/corrupt → blocked, error mentions `Matter gate failed closed`
  2. `confirmed_conflict` → blocked, error mentions `confirmed conflict`
  3. non-empty `practice` and `supervision_decision(matter, deliverable_ref or deliverable["run_id"]) != "approved"` → blocked, error mentions `/intl-supervise`
  Without `matter_id` the guard behaves exactly as before (all existing tests keep passing untouched).

- [ ] **Step 1: Write the failing tests**

Append to `tests/hermes/test_delivery.py`:

```python
import os
import tempfile
from unittest.mock import patch

from hermes_bcc.matter import matter_store


class DeliveryMatterGateTests(unittest.TestCase):
    def _matter_dir(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = patch.dict(os.environ, {"BCC_MATTER_DIR": tmp.name})
        patcher.start()
        self.addCleanup(patcher.stop)
        return tmp.name

    def _open_matter(self, matter_id, parties, adverse, with_confirmed_conflict=False):
        matter_store({"operation": "open", "matter_id": matter_id, "run_id": "r"})
        if with_confirmed_conflict:
            matter_store({
                "operation": "record", "matter_id": "m-existing", "run_id": "r",
                "section": "intake", "entry": {"parties": parties, "adverse_parties": []},
            })
            parties, adverse = ["NewClient AG"], parties
        matter_store({
            "operation": "record", "matter_id": matter_id, "run_id": "r",
            "section": "intake", "entry": {"parties": parties, "adverse_parties": adverse},
        })

    def test_confirmed_conflict_matter_blocks_delivery(self):
        self._matter_dir()
        self._open_matter("m-1", ["ExampleCo Ltd"], [], with_confirmed_conflict=True)
        args = valid_args()
        args["matter_id"] = "m-1"
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("confirmed conflict" in error for error in result["errors"]))

    def test_missing_matter_fails_closed(self):
        self._matter_dir()
        args = valid_args()
        args["matter_id"] = "missing"
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("failed closed" in error for error in result["errors"]))

    def test_practice_deliverable_requires_supervision_approval(self):
        self._matter_dir()
        self._open_matter("m-1", ["Client AG"], ["Opponent Srl"])
        practice = [{
            "contract": "CorporateAnalysis", "version": "0.1",
            "run_id": "r", "agent": "corporate-expert", "created_at": "2026-12-15T12:00:00Z",
            "entity_and_form": [{"jurisdiction": "ch", "form": "Fixture",
                                 "capital": "uncertain", "governance": [], "source": "S-FIX-1"}],
            "transactions": [], "regulatory_filings": [],
            "open_issues": [], "confidence": 0.4, "sources": ["S-FIX-1"],
        }]
        args = valid_args()
        args["practice"] = practice
        args["citation"]["results"].append({
            "claim_ref": "P:CorporateAnalysis:entity_and_form:1", "source_ref": "S-FIX-1",
            "citation_as_written": "x", "citation_normalised": "x",
            "exists": "yes", "status": "MATCH", "note": "",
        })
        args["citation"]["summary"]["match"] += 1
        args["matter_id"] = "m-1"
        deliverable_ref = args["deliverable"]["run_id"]

        blocked = json.loads(delivery_guard(args))
        self.assertFalse(blocked["delivery_allowed"])
        self.assertTrue(any("/intl-supervise" in error for error in blocked["errors"]))

        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": deliverable_ref, "decision": "approved",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
            },
        })
        allowed = json.loads(delivery_guard(args))
        self.assertTrue(allowed["delivery_allowed"], allowed["errors"])

    def test_rejected_supervision_blocks_and_absent_matter_id_keeps_old_behavior(self):
        self._matter_dir()
        self._open_matter("m-1", ["Client AG"], ["Opponent Srl"])
        args = valid_args()
        args["matter_id"] = "m-1"
        args["deliverable_ref"] = "d1"
        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": "d1", "decision": "rejected",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
            },
        })
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("/intl-supervise" in error for error in result["errors"]))

        no_matter = json.loads(delivery_guard(valid_args()))
        self.assertTrue(no_matter["delivery_allowed"])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.hermes.test_delivery -v`
Expected: FAIL — `matter_id` is ignored, so the conflict test expects blocked but gets allowed.

- [ ] **Step 3: Implement the gate**

In `hermes_bcc/delivery.py`, add:

```python
def matter_gate_errors(args):
    matter_id = args.get("matter_id")
    if not matter_id:
        return []
    from .matter import MatterError, load_matter, matter_path, supervision_decision
    try:
        matter = load_matter(matter_path(matter_id))
    except MatterError as error:
        return [f"Matter gate failed closed: {error}"]
    errors = []
    if matter["intake"].get("conflict_check") == "confirmed_conflict":
        errors.append(
            f"Matter {matter_id} has a confirmed conflict; delivery is blocked until the conflict is cleared."
        )
    if args.get("practice"):
        deliverable_ref = args.get("deliverable_ref") or args["deliverable"].get("run_id")
        if supervision_decision(matter, deliverable_ref) != "approved":
            state = supervision_decision(matter, deliverable_ref) or "pending"
            errors.append(
                f"Practice deliverable {deliverable_ref} requires responsible-attorney approval "
                f"(current state: {state}); approve or reject with /intl-supervise."
            )
    return errors
```

Call it at the top of `delivery_guard`, before any schema validation:

```python
def delivery_guard(args):
    gate_errors = matter_gate_errors(args)
    if gate_errors:
        return json.dumps({"delivery_allowed": False, "errors": gate_errors, "warnings": []})
    deliverable = args["deliverable"]
    ...
```

Extend the tool schema properties with:

```python
                    "matter_id": {"type": "string"},
                    "deliverable_ref": {"type": "string"},
```

(required stays `["deliverable", "findings", "gatekeeper", "citation"]` — the registration test pins this list.)

- [ ] **Step 4: Run tests**

Run: `python3 -m unittest tests.hermes.test_delivery -v`
Expected: PASS (all pre-existing + 4 new tests).

- [ ] **Step 5: Commit**

```bash
git add hermes_bcc/delivery.py tests/hermes/test_delivery.py
git commit -m "feat(delivery): matter gates — confirmed-conflict block and practice supervision (Phase C1/C3)"
```

---

### Task 6: Slash commands and skills `/intl-matter`, `/intl-supervise`

**Files:**

- Create: `skills/intl-matter/SKILL.md`
- Create: `skills/intl-supervise/SKILL.md`
- Modify: `hermes_bcc/commands.py:4-16` (COMMAND_SKILLS)
- Modify: `tests/hermes/test_registration.py:79-91` (command set assertion)
- Modify: `tests/hermes/test_mvp_catalog.py:22-34` (COMMANDS set)
- Modify: `tests/golden/mvp-catalog.yaml` (native_skills + note)
- Modify: `README.md` (doctor count, tools table, commands table, catalog count)

**Interfaces:**

- Consumes: `skill_invocation` pattern (reads `skills/<command_name>/SKILL.md`); `bcc_matter_store` (Task 3).
- Produces: command set becomes the 11 existing + `intl-matter` + `intl-supervise` = 13. Native shared skills go 34 → 36 (catalog golden fact update).

Naming note: the design doc sketched `/bcc:matter`; the plan uses `/intl-matter` and `/intl-supervise` to comply with the standing command namespace (`docs/AGENTS.md` §2.3/§6.1 — all native commands are `intl-*`). Semantics unchanged.

- [ ] **Step 1: Write the failing test updates**

In `tests/hermes/test_registration.py`, add `"intl-matter"` and `"intl-supervise"` to the command set assertion (keep sorted order).

In `tests/hermes/test_mvp_catalog.py`, add both to the `COMMANDS` set.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.hermes.test_registration tests.hermes.test_mvp_catalog -v`
Expected: FAIL — command sets mismatch.

- [ ] **Step 3: Create the skills**

`skills/intl-matter/SKILL.md`:

```markdown
---
name: intl-matter
description: Use to open, continue, record, or close a local matter file through bcc_matter_store. Do NOT use for legal analysis, research, or any network operation.
---

# Matter management (local only)

Operate the matter file through the native `bcc_matter_store` tool only. It reads and writes `<BCC_MATTER_DIR>/<matter-id>.matter.json` and never makes network calls.

- `open <matter-id>` starts a matter; `record` appends intake parties (which runs the deterministic conflict check), research log entries, drafts, decisions, or supervision entries; `continue`/`read` returns the matter; `close` archives it (status `closed`, file kept).
- Real party names live only in the matter file. The `MatterIntake` contract carries anonymised placeholders; never copy real names into contracts, research queries, or any other tool.
- `confirmed_conflict` blocks live retrieval (`bcc_research_query`) and delivery; `potential_conflict` requires responsible-attorney sign-off before delivery.
```

`skills/intl-supervise/SKILL.md`:

```markdown
---
name: intl-supervise
description: Use for responsible-attorney approval or rejection of a practice deliverable on a matter. Do NOT use for legal analysis or to approve without an explicit human decision.
---

# Responsible-attorney supervision

The responsible attorney approves or rejects a practice deliverable explicitly:

1. Identify the matter (`matter-id`) and the deliverable reference (the `run_id` of the `Deliverable` contract).
2. Record the decision with `bcc_matter_store` (`operation: record`, `section: supervision`) and entry `{"deliverable_ref": "<run_id>", "decision": "approved" | "rejected", "approved_by": "<attorney id>", "approved_at": "<ISO-8601 UTC>"}`.
3. The delivery guard refuses the deliverable until an `approved` entry exists; `rejected` blocks it.

Only an interactive session can run this command, so headless sessions can never self-approve: the gate fails closed. This command records the decision; it never performs legal analysis.
```

- [ ] **Step 4: Register the commands**

In `hermes_bcc/commands.py`, extend `COMMAND_SKILLS`:

```python
COMMAND_SKILLS = {
    "intl-legal": "intl-legal",
    "intl-jurisdiction": "intl-jurisdiction",
    "intl-conflict": "intl-conflict",
    "intl-research": "intl-research",
    "intl-compare": "intl-compare",
    "intl-draft": "intl-draft",
    "intl-horizon": "intl-horizon",
    "intl-cite": "intl-cite",
    "intl-coverage": "intl-coverage",
    "intl-doctor": "intl-doctor",
    "intl-privacy": "intl-privacy",
    "intl-matter": "intl-matter",
    "intl-supervise": "intl-supervise",
}
```

- [ ] **Step 5: Update the catalog golden**

In `tests/golden/mvp-catalog.yaml`: add `intl-matter` and `intl-supervise` to `expected.native_skills` (sorted position: after `intl-legal-researcher` and after `intl-jurisdiction` respectively — keep alphabetical: `intl-legal-researcher`, `intl-legal`, `intl-matter`, `intl-orchestrator`, ... `intl-research`, `intl-summarizer`, `intl-supervise`). Append to the approval `note`: `On 2026-12-16 (Phase C) two operational firm-function command skills (intl-matter, intl-supervise) were added; they wrap the local-only bcc_matter_store tool and carry no legal content — no legal expectation in this golden was changed.`

- [ ] **Step 6: Update README**

- `doctor` line (~line 136): "should report **5 tools and 1 hook**".
- Tools table: add `| \`bcc_matter_store\` | tool | Local-only matter file management (open/record/continue/close); never touches the network |`.
- Commands table: add rows `| \`/intl-matter\` | Open, continue, or close a local matter (conflict check runs at intake) | \`/intl-matter open acme-vs-beta\` |` and `| \`/intl-supervise\` | Responsible-attorney approval/rejection of a practice deliverable | \`/intl-supervise acme-vs-beta approve 2026-12-16-uc2-alfa-beta\` |`.
- Catalog line (~line 235): "Catalog: 36 shared skills and 15 country packs, so 51 registered skills."

- [ ] **Step 7: Run tests**

Run: `python3 -m unittest discover -s tests/hermes -v`
Expected: PASS.

Run: `npm run eval -- --case mvp-catalog`
Expected: PASS.

Run: `npm run lint`
Expected: PASS (new SKILL.md frontmatter must lint).

- [ ] **Step 8: Commit**

```bash
git add skills/intl-matter skills/intl-supervise hermes_bcc/commands.py tests/hermes/test_registration.py tests/hermes/test_mvp_catalog.py tests/golden/mvp-catalog.yaml README.md
git commit -m "feat(commands): /intl-matter and /intl-supervise firm-function commands (Phase C2/C3)"
```

---

### Task 7: Firm-gate evaluator kind + two Phase C goldens

**Files:**

- Modify: `scripts/evaluate.mjs` (new `evaluateFirmGate` + dispatch in `evaluateCase`)
- Create: `fixtures/phase-c-conflict/scenario.json`
- Create: `fixtures/phase-c-supervision/scenario.json`
- Create: `tests/golden/phase-c-conflict.yaml`
- Create: `tests/golden/phase-c-supervision.yaml`
- Modify: `tests/scripts/evaluate.test.mjs:119` (case list)

**Interfaces:**

- Consumes: `matter_store`, `research_query`, `delivery_guard` (Tasks 3-5); `emptySamples` from `scripts/lib/evaluation.mjs`; spawn-python pattern from `evaluateSourceSelection`.
- Produces:
  - golden `kind: firm-gate` with `fixture: fixtures/<id>/scenario.json` and `expected: {conflict_check, research_success, delivery_allowed: [bool, ...], error_contains?: string}`.
  - scenario schema: `{run_id, new_matter_id, parties, adverse_parties, existing_matters?: {id: matter}, delivery_runs: [{args? , base?: "uc2-practice", approvals?: [entry], practice?, extra_citation_results?}]}`.
  - `evaluateCase` dispatches `kind === 'firm-gate'` → `evaluateFirmGate`; returns `{id, kind: 'firm-gate', review_status, status: 'pass', samples: emptySamples()}` so §15 metrics are untouched.

- [ ] **Step 1: Write the failing test update**

In `tests/scripts/evaluate.test.mjs`, update the case list assertion (line 119) — sorted order puts `phase-c-*` before `practice-*` (`h` < `r`):

```js
  assert.deepEqual(report.cases.map((item) => item.id), ['mcp-routing', 'mvp-catalog', 'phase-c-conflict', 'phase-c-supervision', 'practice-corporate', 'practice-data-protection', 'practice-employment', 'practice-litigation', 'routing-fr-legifrance', 'routing-gb-openlaw', 'uc2']);
```

(citation metrics assertions stay `23/23` — firm-gate cases contribute `emptySamples()`.)

- [ ] **Step 2: Run to verify it fails**

Run: `node --test tests/scripts/evaluate.test.mjs`
Expected: FAIL — golden files don't exist yet (`Golden case 'phase-c-conflict' not found`).

- [ ] **Step 3: Create the fixtures**

`fixtures/phase-c-conflict/scenario.json`:

```json
{
  "run_id": "2026-12-16-phase-c-conflict",
  "new_matter_id": "matter-beta",
  "parties": ["NewClient AG"],
  "adverse_parties": ["ExampleCo"],
  "existing_matters": {
    "matter-alpha": {
      "matter_id": "matter-alpha",
      "opened_at": "2026-12-16T09:00:00Z",
      "status": "open",
      "intake": {
        "parties": ["ExampleCo Ltd"],
        "adverse_parties": ["Stranger GmbH"],
        "conflict_check": "clear",
        "conflict_detail": []
      },
      "research_log": [],
      "drafts": [],
      "decisions": [],
      "supervision": []
    }
  },
  "delivery_runs": [
    {
      "args": {
        "deliverable": {"run_id": "2026-12-16-phase-c-conflict"},
        "findings": [],
        "gatekeeper": {},
        "citation": {}
      }
    }
  ]
}
```

`fixtures/phase-c-supervision/scenario.json`:

```json
{
  "run_id": "2026-12-16-phase-c-supervision",
  "new_matter_id": "matter-supervision",
  "parties": ["ClientOne AG"],
  "adverse_parties": ["Opponent Srl"],
  "existing_matters": {},
  "practice_contract": {
    "contract": "CorporateAnalysis",
    "version": "0.1",
    "run_id": "2026-12-16-phase-c-supervision",
    "created_at": "2026-12-16T12:00:00Z",
    "agent": "corporate-expert",
    "entity_and_form": [
      {
        "jurisdiction": "ch",
        "form": "Synthetic AG (fixture value)",
        "capital": "CHF 100,000 minimum (fixture value, not legal advice)",
        "governance": ["Fixture board of directors"],
        "source": "S-FIX-1"
      }
    ],
    "transactions": [],
    "regulatory_filings": [],
    "open_issues": ["Synthetic fixture only; not legal advice."],
    "confidence": 0.4,
    "sources": ["S-FIX-1"]
  },
  "extra_citation_results": [
    {
      "claim_ref": "P:CorporateAnalysis:entity_and_form:1",
      "source_ref": "S-FIX-1",
      "citation_as_written": "Synth. Code art. 1 (fixture)",
      "citation_normalised": "Synth. Code art. 1 (fixture)",
      "exists": "yes",
      "status": "MATCH",
      "note": "Fixture practice entry verified against the synthetic excerpt."
    }
  ],
  "delivery_runs": [
    {"base": "uc2-practice", "approvals": []},
    {
      "base": "uc2-practice",
      "approvals": [
        {
          "deliverable_ref": "2026-12-06-uc2-alfa-beta",
          "decision": "approved",
          "approved_by": "responsible-attorney",
          "approved_at": "2026-12-16T12:00:00Z"
        }
      ]
    }
  ]
}
```

(The uc2 fixture's deliverable `run_id` is `2026-12-06-uc2-alfa-beta` — verified; the supervision entry must match it because the guard falls back to `deliverable["run_id"]` when `deliverable_ref` is absent.)

- [ ] **Step 4: Create the goldens**

`tests/golden/phase-c-conflict.yaml`:

```yaml
id: phase-c-conflict
kind: firm-gate
description: Synthetic firm-function fixture; a new matter whose adverse party is the client of an existing matter yields confirmed_conflict, which blocks live retrieval and delivery.
fixture: fixtures/phase-c-conflict/scenario.json
review_status: pending_jurist
expected:
  conflict_check: confirmed_conflict
  research_success: false
  delivery_allowed: [false]
  error_contains: confirmed conflict
```

`tests/golden/phase-c-supervision.yaml`:

```yaml
id: phase-c-supervision
kind: firm-gate
description: Synthetic firm-function fixture; a practice deliverable on a clear matter is blocked until the responsible attorney records an approved supervision entry, after which delivery passes.
fixture: fixtures/phase-c-supervision/scenario.json
review_status: pending_jurist
expected:
  conflict_check: clear
  research_success: true
  delivery_allowed: [false, true]
  error_contains: /intl-supervise
```

Both are mechanical guardrail fixtures (synthetic parties, fixture-only source S-FIX-1, no legal content). They stay `pending_jurist` until the maintainer approves them (gate GC-2); `npm run eval` accepts `pending_jurist`, and release packaging waits for approval by design.

- [ ] **Step 5: Implement the evaluator**

In `scripts/evaluate.mjs`, add after `evaluateSourceSelection`:

```js
const firmGateHarness = [
  'import copy, json, os, sys',
  'from pathlib import Path',
  'from hermes_bcc.delivery import delivery_guard',
  'from hermes_bcc.matter import matter_store',
  'from hermes_bcc.research import research_query',
  '',
  'scenario = json.load(sys.stdin)',
  'matter_root = Path(os.environ["BCC_MATTER_DIR"])',
  'for matter_id, matter in scenario.get("existing_matters", {}).items():',
  '    (matter_root / f"{matter_id}.matter.json").write_text(json.dumps(matter), encoding="utf-8")',
  '',
  'new_id = scenario["new_matter_id"]',
  'matter_store({"operation": "open", "matter_id": new_id, "run_id": scenario["run_id"]})',
  'recorded = json.loads(matter_store({',
  '    "operation": "record", "matter_id": new_id, "run_id": scenario["run_id"],',
  '    "section": "intake",',
  '    "entry": {',
  '        "parties": scenario["parties"],',
  '        "adverse_parties": scenario["adverse_parties"],',
  '    },',
  '}))',
  '',
  'class ResearchContext:',
  '    def get_config(self, key, default=None):',
  '        return default',
  '    def call_mcp(self, server, tool, arguments=None, **kwargs):',
  '        return {"ok": True, "result": {"records": []}}',
  '',
  'research = json.loads(research_query(ResearchContext(), {',
  '    "source": "fedlex-sparql", "tool": "get_article",',
  '    "arguments": {"query": "characteristic performance"},',
  '    "privacy_review": {"status": "public", "confirmed_no_client_data": True},',
  '    "run_id": scenario["run_id"], "matter_id": new_id,',
  '}))',
  '',
  'def build_args(delivery_args):',
  '    if delivery_args.get("base") == "uc2-practice":',
  '        fixture = json.loads(Path("fixtures/uc2/pipeline.json").read_text(encoding="utf-8"))',
  '        stages = {stage["id"]: stage["payload"] for stage in fixture["stages"]}',
  '        args = {',
  '            "deliverable": copy.deepcopy(stages["deliverable"]),',
  '            "findings": [copy.deepcopy(stages["finding-ch"]), copy.deepcopy(stages["finding-fr"])],',
  '            "gatekeeper": copy.deepcopy(stages["gatekeeper"]),',
  '            "citation": copy.deepcopy(stages["citation"]),',
  '        }',
  '        args["deliverable"]["conflict_of_laws"] = copy.deepcopy(stages["conflict"])',
  '        args["deliverable"]["sources"] = [',
  '            copy.deepcopy(stages[key])',
  '            for key in ("source-ldip", "source-rome-i",',
  '                        "source-lugano-jurisdiction", "source-lugano-enforcement")',
  '        ]',
  '        args["practice"] = [scenario["practice_contract"]]',
  '        args["citation"]["results"].extend(scenario["extra_citation_results"])',
  '        args["citation"]["summary"]["match"] += len(scenario["extra_citation_results"])',
  '        return args',
  '    return json.loads(json.dumps(delivery_args["args"]))',
  '',
  'deliveries = []',
  'for delivery_args in scenario["delivery_runs"]:',
  '    for approval in delivery_args.get("approvals", []):',
  '        matter_store({',
  '            "operation": "record", "matter_id": new_id, "run_id": scenario["run_id"],',
  '            "section": "supervision", "entry": approval,',
  '        })',
  '    args = build_args(delivery_args)',
  '    args["matter_id"] = new_id',
  '    deliveries.append(json.loads(delivery_guard(args)))',
  '',
  'print(json.dumps({',
  '    "conflict_check": recorded["matter"]["intake"]["conflict_check"],',
  '    "research_success": research.get("success", False),',
  '    "deliveries": deliveries,',
  '}))',
].join('\n');

async function evaluateFirmGate(golden, rootDir) {
  const scenario = JSON.parse(await readFile(join(rootDir, golden.fixture), 'utf8'));
  const expected = golden.expected;
  const temporaryDirectory = await mkdtemp(join(tmpdir(), 'bcc-firm-gate-'));
  let actual;
  try {
    actual = await new Promise((resolvePromise, reject) => {
      const child = spawn('python3', ['-c', firmGateHarness], {
        cwd: rootDir,
        env: { ...process.env, BCC_MATTER_DIR: temporaryDirectory },
      });
      child.stdout.setEncoding('utf8');
      child.stderr.setEncoding('utf8');
      let stdout = '';
      let stderr = '';
      const timer = setTimeout(() => {
        child.kill('SIGKILL');
        reject(new Error('firm-gate harness timed out after 30000 ms'));
      }, 30000);
      child.stdout.on('data', (data) => { stdout += data; });
      child.stderr.on('data', (data) => { stderr += data; });
      child.on('error', (error) => { clearTimeout(timer); reject(error); });
      child.on('close', (code) => {
        clearTimeout(timer);
        if (code !== 0) {
          reject(new Error(`firm-gate harness exited ${code}: ${stderr || stdout}`));
          return;
        }
        try {
          resolvePromise(JSON.parse(stdout));
        } catch (error) {
          reject(new Error(`firm-gate harness returned invalid JSON: ${stdout}`));
        }
      });
      child.stdin.write(JSON.stringify(scenario));
      child.stdin.end();
    });
  } finally {
    await rm(temporaryDirectory, { recursive: true, force: true });
  }

  assert.equal(actual.conflict_check, expected.conflict_check);
  assert.equal(actual.research_success, expected.research_success);
  assert.deepEqual(
    actual.deliveries.map((delivery) => delivery.delivery_allowed),
    expected.delivery_allowed,
  );
  if (expected.error_contains) {
    assert.ok(
      actual.deliveries.some((delivery) => delivery.errors.some((error) => error.includes(expected.error_contains))),
      `expected an error containing ${expected.error_contains}`,
    );
  }
  console.log(`${golden.id.toUpperCase()} fixture PASS (review_status: ${golden.review_status})`);
  return {
    id: golden.id,
    kind: 'firm-gate',
    review_status: golden.review_status,
    status: 'pass',
    samples: emptySamples(),
  };
}
```

Dispatch in `evaluateCase` (before the pipeline fallback):

```js
  if (golden.kind === 'firm-gate') {
    return evaluateFirmGate(golden, rootDir);
  }
```

- [ ] **Step 6: Run the goldens**

Run: `npm run eval -- --case phase-c-conflict` and `npm run eval -- --case phase-c-supervision`
Expected: both print `... PASS (review_status: pending_jurist)`.

- [ ] **Step 7: Run the full evaluation and test suites**

Run: `npm run eval`
Expected: `TECHNICAL STATUS: pass`.

Run: `npm test`
Expected: PASS (case-list assertion green, metrics still 23/23).

- [ ] **Step 8: Commit**

```bash
git add scripts/evaluate.mjs tests/scripts/evaluate.test.mjs fixtures/phase-c-conflict fixtures/phase-c-supervision tests/golden/phase-c-conflict.yaml tests/golden/phase-c-supervision.yaml
git commit -m "test(golden): firm-gate evaluator kind with conflict-block and supervised-delivery goldens (Phase C4)"
```

---

### Task 8: Privacy invisibility proof, spec/CHANGELOG, full verification

**Files:**

- Modify: `tests/hermes/test_privacy.py` (append invisibility test)
- Modify: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` (§4 architecture, §11 guardrail — short Phase C paragraphs)
- Modify: `CHANGELOG.md`
- Modify: `.claude/session-state.md`

**Interfaces:**

- Consumes: `is_external_call` and `register_privacy_hook` from `hermes_bcc.privacy` (unchanged); `matter_store` from Task 3.

- [ ] **Step 1: Write the failing privacy test**

Append to `tests/hermes/test_privacy.py`:

```python
    def test_matter_store_is_invisible_to_the_privacy_hook(self):
        import os
        import tempfile
        from unittest.mock import patch

        from hermes_bcc.matter import matter_store

        privileged = {"operation": "record", "matter_id": "m-1", "run_id": "r",
                      "section": "drafts",
                      "entry": {"text": "segreto professionale mandant dossier"}}
        # The tool is not an external call, so the hook never engages with it...
        self.assertIsNone(privacy_decision("bcc_matter_store", privileged, "strict"))
        # ...and with a fully registered hook, matter operations succeed while
        # real egress still gets intercepted.
        class HookContext:
            def __init__(self):
                self.hooks = {}

            def register_hook(self, name, callback):
                self.hooks[name] = callback

            def get_config(self, key, default=None):
                return default

        context = HookContext()
        register_privacy_hook(context)
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"BCC_MATTER_DIR": directory}):
                json.loads(matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"}))
                result = json.loads(matter_store(privileged))
        self.assertTrue(result["success"])
        intercepted = context.hooks["pre_tool_call"](
            "web_search", {"query": "segreto professionale"}
        )
        self.assertEqual(intercepted["action"], "approve")  # balanced default: flagged, needs approval
```

(The last assertion documents that the hook still processes real external calls; `bcc_matter_store` itself never reaches the hook because `is_external_call` returns `False` for it. Add `import json` at the top of the test file if not already present.)

- [ ] **Step 2: Run to verify it fails/passes**

Run: `python3 -m unittest tests.hermes.test_privacy -v`
Expected: PASS already (this is a characterization test proving the design invariant — no production change needed, which is the point: `bcc_matter_store` has no network code for the hook to see). If `privacy_decision` unexpectedly returns a decision for `bcc_matter_store`, STOP and report — that would mean the tool name matches an egress pattern and the design needs revisiting.

- [ ] **Step 3: Update the spec**

In `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`:

- §4 (architecture): add a short subsection — firm functions live in the native adapter only: `bcc_matter_store` (local matter files under the operator's `BCC_MATTER_DIR`, never synced, zero network), a deterministic intake conflict check (`clear | potential_conflict | confirmed_conflict`, local name matching, no LLM), and a responsible-attorney supervision gate between gatekeeper and delivery for practice deliverables (approval recorded in the matter file via the TUI-only `/intl-supervise`; headless sessions fail closed). The portable Agent Plugins v1 package does not provide any of these.
- §11 (guardrail): add one bullet — a matter with a confirmed conflict blocks live retrieval and delivery before any research spend; matter content never leaves the machine and is invisible to the privacy hook because the only tool that touches it makes no external calls.

Keep both additions under ~10 lines each; do not restructure existing spec sections.

- [ ] **Step 4: Update the CHANGELOG**

Add at the top (above `## [0.1.8]`):

```markdown
## [Unreleased]

Phase C (Fase 3) firm functions.

- Add the local-only native `bcc_matter_store` tool (open/record/continue/close/read) operating on matter files under the operator's `BCC_MATTER_DIR`; it never makes network calls, so matter content is invisible to the `pre_tool_call` privacy hook (characterization test).
- Extend the `MatterIntake` contract with `adverse_parties` and `conflict_check` (`clear | potential_conflict | confirmed_conflict | null`); the conflict check is a deterministic local name match (normalisation + legal-form token stripping, no LLM) run at intake and persisted in the matter file.
- `confirmed_conflict` blocks live retrieval (`bcc_research_query`, `conflict_blocked`) and delivery (delivery guard) before any research spend; missing or corrupt matter files fail closed in both gates.
- Practice deliverables require a responsible-attorney supervision entry (`deliverable_ref` + `approved|rejected`) recorded in the matter file via the TUI-only `/intl-supervise` command; headless sessions can never self-approve.
- Add the `/intl-matter` and `/intl-supervise` native commands with their operational skills; catalog 36 shared skills and 15 country packs, 51 registered.
- Add the `firm-gate` golden evaluator kind and two synthetic goldens (`phase-c-conflict`, `phase-c-supervision`), pending jurist approval.
```

- [ ] **Step 5: Full verification**

Run: `npm run check`
Expected: PASS (lint + validate + all Node and Python tests).

Run: `npm run eval`
Expected: `TECHNICAL STATUS: pass`.

Run: `hermes plugins doctor dist/hermes-native --ci` and `hermes plugins validate dist/hermes-native --install-deps` and `hermes plugins validate dist/agent-plugins-v1`
Expected: all pass (rebuild first with `npm run build`).

Note: `npm run release:check` intentionally stays red until the maintainer approves the two `pending_jurist` goldens (fail-closed by design) — approval happens at the review gate, not in this plan.

- [ ] **Step 6: Append the session state and commit**

Append to `.claude/session-state.md` under "Next steps": one line recording plan completion, commit range, and that the two new goldens await maintainer jurist approval (gate GC-2) before release.

```bash
git add tests/hermes/test_privacy.py docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md CHANGELOG.md .claude/session-state.md
git commit -m "docs(phase-c): privacy invisibility proof, spec guardrails, changelog"
```

---

## Self-Review notes (already applied)

- Spec coverage: C1 → Tasks 1, 2, 4, 5; C2 → Tasks 2, 3, 6 (+ privacy proof Task 8); C3 → Tasks 5, 6; C4 → Tasks 7, 8. §7 error handling → Task 2 (`matter_dir`/`load_matter` fail closed) and Task 5 (missing matter gate). Non-goals respected: no retention logic, no DB, no LLM matching, no non-practice supervision.
- Interfaces are consistent across tasks: `conflict_check` returns `(result, detail)`; `supervision_decision(matter, deliverable_ref)`; tool schema optional `matter_id`/`deliverable_ref` (never in `required`); evaluator harness env `BCC_MATTER_DIR`.
- The supervision fixture pins `deliverable_ref` to the uc2 deliverable `run_id` (`2026-12-06-uc2-alfa-beta`) because the guard falls back to `deliverable["run_id"]`.
- Metrics: firm-gate cases return `emptySamples()`, so `citation_accuracy` stays 23/23 and coverage/conflict metrics are unchanged.
