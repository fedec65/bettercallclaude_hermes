import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from hermes_bcc.matter import (
    MatterError,
    conflict_check,
    load_matter,
    matter_dir,
    matter_path,
    matter_store,
    new_matter,
    normalize_party_name,
    register_matter_store,
    save_matter,
    supervision_decision,
)


def _profile_ctx(root, settings=None):
    values = dict(settings or {})
    return SimpleNamespace(
        state=SimpleNamespace(data_dir=Path(root) / "plugin-data" / "bcc"),
        get_config=lambda key, default=None: values.get(key, default),
    )


class MatterCoreTests(unittest.TestCase):
    def test_matter_dir_defaults_to_profile_local_directory(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            ctx_a = _profile_ctx(Path(tmp) / "a")
            ctx_b = _profile_ctx(Path(tmp) / "b")
            dir_a = matter_dir(ctx_a)
            dir_b = matter_dir(ctx_b)
            self.assertEqual(dir_a, ctx_a.state.data_dir / "matters")
            self.assertTrue(dir_a.is_dir())
            self.assertEqual(dir_a.stat().st_mode & 0o777, 0o700)
            self.assertNotEqual(dir_a, dir_b)
            (dir_a / "m-1.matter.json").write_text("{}", encoding="utf-8")
            self.assertFalse((dir_b / "m-1.matter.json").exists())

    def test_matter_dir_explicit_shared_override_requires_existing_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx_a = _profile_ctx(Path(tmp) / "a")
            shared = Path(tmp) / "shared"
            shared.mkdir()
            with patch.dict(os.environ, {"BCC_MATTER_DIR": str(shared)}):
                self.assertEqual(matter_dir(ctx_a), shared)
            with patch.dict(os.environ, {"BCC_MATTER_DIR": str(Path(tmp) / "missing")}):
                with self.assertRaises(MatterError):
                    matter_dir(ctx_a)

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
            path.write_bytes(b"\xff\xfe invalid utf-8")
            with self.assertRaises(MatterError):
                load_matter(path)
            path.write_text(json.dumps({"matter_id": "m-1"}), encoding="utf-8")
            with self.assertRaises(MatterError):
                load_matter(path)
            broken = new_matter("m-1")
            del broken["intake"]["parties"]
            path.write_text(json.dumps(broken), encoding="utf-8")
            with self.assertRaises(MatterError):
                load_matter(path)
            with self.assertRaises(MatterError):
                load_matter(Path(directory) / "missing.matter.json")

    def test_normalization_strips_accents_punctuation_and_legal_forms(self):
        self.assertEqual(normalize_party_name("Sàrl ExampleCo S.à r.l."), "exampleco")
        self.assertEqual(normalize_party_name("ExampleCo GmbH"), "exampleco")
        self.assertEqual(normalize_party_name("EXAMPLECO, Ltd."), "exampleco")
        self.assertEqual(normalize_party_name("Two Words AG"), "two words")

    def test_normalization_keeps_non_latin_names_and_they_conflict_exactly(self):
        self.assertEqual(normalize_party_name("Ромашка"), "ромашка")
        other = {"matter-alpha": {"intake": {"parties": ["Ромашка"], "adverse_parties": []}}}
        result, _ = conflict_check(["NewClient AG"], ["Ромашка"], other)
        self.assertEqual(result, "confirmed_conflict")

    def test_normalization_distinguishes_similar_devanagari_names(self):
        # Vowel signs are significant: these are distinct people and must not
        # collapse to one key.
        self.assertNotEqual(
            normalize_party_name("अमित शर्मा"), normalize_party_name("अमीर शर्मा")
        )
        other = {"matter-alpha": {"intake": {"parties": ["अमित शर्मा"], "adverse_parties": []}}}
        result, _ = conflict_check(["NewClient AG"], ["अमीर शर्मा"], other)
        self.assertEqual(result, "clear")

    def test_normalization_treats_canonically_equivalent_names_as_equal(self):
        composed = "Amélie Müller"
        decomposed = "Amélie Müller"  # NFC vs NFD input forms
        self.assertNotEqual(composed, decomposed)
        self.assertEqual(normalize_party_name(composed), normalize_party_name(decomposed))

    def test_normalization_folds_latin_accents_across_scripts(self):
        # Accented and unaccented Vietnamese spellings are the same person and
        # must confirm; Indic marks stay significant (see the Devanagari test).
        other = {"matter-alpha": {"intake": {"parties": ["Nguyễn Thị Hồng"], "adverse_parties": []}}}
        result, _ = conflict_check(["NewClient AG"], ["Nguyen Thi Hong"], other)
        self.assertEqual(result, "confirmed_conflict")

    def test_leading_form_like_token_is_flagged_for_review_not_confirmed(self):
        # "SA" is a legal form only in suffix position; as a leading token it may
        # be a genuine name component, so an exact block must not rely on it.
        other = {"matter-alpha": {"intake": {"parties": ["Finance Ltd"], "adverse_parties": []}}}
        result, _ = conflict_check(["NewClient AG"], ["SA Finance"], other)
        self.assertEqual(result, "potential_conflict")

    def test_failed_save_leaves_existing_record_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "m-1.matter.json"
            matter = new_matter("m-1")
            matter["research_log"].append({"ref": "original"})
            save_matter(path, matter)
            if os.name != "nt":
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with patch("hermes_bcc.matter.os.replace", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    save_matter(path, new_matter("m-1"))
            self.assertEqual(list(Path(directory).glob("*.tmp")), [])
            self.assertEqual(load_matter(path)["research_log"], [{"ref": "original"}])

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



class MatterStoreToolTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        patcher = patch.dict(
            os.environ,
            {"BCC_MATTER_DIR": self._tmp.name, "BCC_ATTORNEYS": "responsible-attorney"},
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def _file_intake(self, matter_id):
        path = Path(self._tmp.name) / f"{matter_id}.matter.json"
        return json.loads(path.read_text(encoding="utf-8"))["intake"]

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
        self.assertEqual(recorded["matter"]["conflict_check"], "clear")

        for section in ("research_log", "drafts", "decisions"):
            result = json.loads(matter_store({
                "operation": "record", "matter_id": "m-1", "run_id": "r",
                "section": section, "entry": {"ref": section},
            }))
            self.assertTrue(result["success"], result)

        read = json.loads(matter_store({"operation": "read", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(read["matter"], {
            "matter_id": "m-1", "status": "open", "conflict_check": "clear", "conflicts": [],
            "entries": {"research_log": 1, "drafts": 1, "decisions": 1, "supervision": 0},
        })

        closed = json.loads(matter_store({"operation": "close", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(closed["matter"]["status"], "closed")
        self.assertTrue(json.loads(matter_store({"operation": "read", "matter_id": "m-1", "run_id": "r"}))["success"])

    def test_results_carry_no_party_names_or_entry_contents(self):
        from hermes_bcc.matter import matter_summary
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        matter_store({"operation": "open", "matter_id": "m-existing", "run_id": "r"})
        matter_store({
            "operation": "record", "matter_id": "m-existing", "run_id": "r",
            "section": "intake", "entry": {"parties": ["Alpha Beta GmbH"], "adverse_parties": []},
        })
        results = [
            matter_store(payload) for payload in (
                {"operation": "record", "matter_id": "m-1", "run_id": "r", "section": "intake",
                 "entry": {"parties": ["Client Secret Name AG"],
                           "adverse_parties": ["Alpha Beta Gamma AG"]}},
                {"operation": "record", "matter_id": "m-1", "run_id": "r", "section": "drafts",
                 "entry": {"text": "draft body with client facts"}},
                {"operation": "read", "matter_id": "m-1", "run_id": "r"},
            )
        ]
        for raw in results:
            for secret in ("Client Secret Name", "Alpha Beta", "draft body"):
                self.assertNotIn(secret, raw)
        recorded = json.loads(results[0])
        self.assertEqual(recorded["matter"]["conflict_check"], "potential_conflict")
        self.assertEqual(recorded["matter"]["conflicts"], [{"matched_matter": "m-existing", "kind": "fuzzy"}])
        self.assertEqual(
            matter_summary({"matter_id": "x", "status": "open",
                            "intake": {"conflict_check": None, "conflict_detail": []},
                            "research_log": [], "drafts": [{}], "decisions": [], "supervision": []})["entries"],
            {"research_log": 0, "drafts": 1, "decisions": 0, "supervision": 0},
        )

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
        self.assertEqual(second["matter"]["conflict_check"], "confirmed_conflict")
        self.assertEqual(second["matter"]["conflicts"], [{"matched_matter": "m-1", "kind": "exact"}])

    def test_record_intake_merges_new_parties_without_erasing_existing(self):
        matter_store({"operation": "open", "matter_id": "m-existing", "run_id": "r"})
        matter_store({
            "operation": "record", "matter_id": "m-existing", "run_id": "r",
            "section": "intake", "entry": {"parties": ["ExampleCo Ltd"], "adverse_parties": []},
        })
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake", "entry": {"parties": ["NewClient AG"], "adverse_parties": ["ExampleCo"]},
        })
        first = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake", "entry": {"adverse_parties": ["Beta Srl"]},
        }))
        self.assertTrue(first["success"], first)
        self.assertEqual(self._file_intake("m-1")["adverse_parties"], ["ExampleCo", "Beta Srl"])
        self.assertEqual(first["matter"]["conflict_check"], "confirmed_conflict")
        duplicate = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake", "entry": {"adverse_parties": ["exampleco"]},
        }))
        self.assertEqual(
            self._file_intake("m-1")["adverse_parties"], ["ExampleCo", "Beta Srl"]
        )

    def test_empty_intake_record_reruns_conflict_check_after_manual_edit(self):
        matter_store({"operation": "open", "matter_id": "m-existing", "run_id": "r"})
        matter_store({
            "operation": "record", "matter_id": "m-existing", "run_id": "r",
            "section": "intake", "entry": {"parties": ["ExampleCo Ltd"], "adverse_parties": []},
        })
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake", "entry": {"parties": ["NewClient AG"], "adverse_parties": ["ExampleCo"]},
        })
        path = Path(self._tmp.name) / "m-1.matter.json"
        matter = json.loads(path.read_text(encoding="utf-8"))
        matter["intake"]["adverse_parties"] = []
        path.write_text(json.dumps(matter), encoding="utf-8")

        stale = json.loads(matter_store({"operation": "read", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(stale["matter"]["conflict_check"], "confirmed_conflict")
        rerun = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake", "entry": {},
        }))
        self.assertTrue(rerun["success"], rerun)
        self.assertEqual(rerun["matter"]["conflict_check"], "clear")

    def test_record_intake_rejects_malformed_party_lists(self):
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        bad = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake", "entry": {"parties": "Not A List"},
        }))
        self.assertEqual(bad["contract"], "AgentError")
        empty = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake", "entry": {"parties": ["  "]},
        }))
        self.assertEqual(empty["contract"], "AgentError")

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

    def test_supervision_record_fails_closed_without_attorney_allowlist(self):
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        entry = {
            "deliverable_ref": "d1", "decision": "approved",
            "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
        }

        def record():
            return json.loads(matter_store({
                "operation": "record", "matter_id": "m-1", "run_id": "r",
                "section": "supervision", "entry": entry,
            }))

        with patch.dict(os.environ, {"BCC_ATTORNEYS": ""}):
            blocked = record()
        self.assertEqual(blocked["contract"], "AgentError")
        self.assertEqual(blocked["code"], "matter_unavailable")
        self.assertIn("BCC_ATTORNEYS", blocked["message"])
        with patch.dict(os.environ, {"BCC_ATTORNEYS": "someone-else"}):
            unlisted = record()
        self.assertEqual(unlisted["contract"], "AgentError")
        self.assertTrue(record()["success"])

    def test_unknown_operation_fails_closed(self):
        with patch.dict(os.environ, {"BCC_MATTER_DIR": self._tmp.name}):
            bad_op = json.loads(matter_store({"operation": "delete", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(bad_op["contract"], "AgentError")

    def test_open_without_env_uses_profile_local_storage(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx_a = _profile_ctx(self._tmp.name)
            opened = json.loads(matter_store(
                {"operation": "open", "matter_id": "m-profile", "run_id": "r"}, ctx=ctx_a
            ))
            self.assertTrue(opened["success"], opened)
            self.assertTrue(
                (ctx_a.state.data_dir / "matters" / "m-profile.matter.json").is_file()
            )
            # Direct callers without ctx fall back to HERMES_HOME, never a shared global path.
            fallback_home = Path(self._tmp.name) / "hermes-home"
            with patch.dict(os.environ, {"HERMES_HOME": str(fallback_home)}):
                default_dir = matter_dir(None)
            self.assertTrue(str(default_dir).startswith(str(fallback_home)))
            self.assertNotEqual(default_dir, ctx_a.state.data_dir / "matters")

    def test_supervision_allowlist_is_profile_local_unless_explicitly_shared(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx1 = _profile_ctx(Path(self._tmp.name) / "p1", {"reviewers": ["attorney-one"]})
            ctx2 = _profile_ctx(Path(self._tmp.name) / "p2", {"reviewers": ["attorney-two"]})
            ctx_none = _profile_ctx(Path(self._tmp.name) / "p3")

            def supervise(ctx, attorney):
                matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"}, ctx=ctx)
                return json.loads(matter_store({
                    "operation": "record", "matter_id": "m-1", "run_id": "r",
                    "section": "supervision",
                    "entry": {
                        "deliverable_ref": "d1", "decision": "approved",
                        "approved_by": attorney, "approved_at": "2026-12-28T12:00:00Z",
                    },
                }, ctx=ctx))

            self.assertTrue(supervise(ctx1, "attorney-one")["success"])
            self.assertEqual(supervise(ctx2, "attorney-one")["code"], "matter_unavailable")
            self.assertTrue(supervise(ctx2, "attorney-two")["success"])
            unconfigured = supervise(ctx_none, "attorney-one")
            self.assertEqual(unconfigured["code"], "matter_unavailable")
            self.assertIn("reviewers", unconfigured["message"])

            # Cross-profile reviewer settings: p2's allowlist cannot be used in p1.
            self.assertEqual(supervise(ctx1, "attorney-two")["code"], "matter_unavailable")

            # Explicit shared env override wins over profile-local settings.
            with patch.dict(os.environ, {"BCC_ATTORNEYS": "shared-attorney"}):
                self.assertTrue(supervise(ctx1, "shared-attorney")["success"])
                self.assertEqual(supervise(ctx1, "attorney-one")["code"], "matter_unavailable")

            for bad in (42, [123], {"a": 1}):
                bad_ctx = _profile_ctx(Path(self._tmp.name) / "bad", {"reviewers": bad})
                self.assertEqual(supervise(bad_ctx, "attorney-one")["code"], "matter_unavailable")

    def test_gates_and_registered_handlers_receive_profile_context(self):
        from hermes_bcc.delivery import delivery_guard, matter_gate_errors, register_delivery_guard
        from hermes_bcc.research import research_query

        class Context:
            def __init__(self, inner):
                self.state = inner.state
                self._get_config = inner.get_config
                self.handlers = {}

            def get_config(self, key, default=None):
                return self._get_config(key, default)

            def register_tool(self, name, toolset, schema, handler, **kwargs):
                self.handlers[name] = handler

        with patch.dict(os.environ, {}, clear=True):
            ctx = Context(_profile_ctx(Path(self._tmp.name), {"reviewers": ["atty"]}))
            register_matter_store(ctx)
            opened = json.loads(ctx.handlers["bcc_matter_store"](
                {"operation": "open", "matter_id": "m-gate", "run_id": "r"}
            ))
            self.assertTrue(opened["success"], opened)
            self.assertEqual(matter_gate_errors({"matter_id": "m-gate"}, ctx=ctx), [])

            register_delivery_guard(ctx)
            delivered = json.loads(ctx.handlers["bcc_delivery_guard"]({
                "deliverable": {"run_id": "r"}, "findings": [],
                "gatekeeper": {}, "citation": {}, "matter_id": "m-gate",
            }))
            self.assertFalse(any("Matter gate failed closed" in e for e in delivered["errors"]))
            missing_delivery = json.loads(delivery_guard({
                "deliverable": {"run_id": "r"}, "findings": [],
                "gatekeeper": {}, "citation": {}, "matter_id": "m-missing",
            }, ctx=ctx))
            self.assertTrue(any("Matter gate failed closed" in e for e in missing_delivery["errors"]))

            missing_research = json.loads(research_query(ctx, {
                "source": "fedlex-sparql", "tool": "get_article",
                "arguments": {"query": "characteristic performance"},
                "privacy_review": {"status": "public", "confirmed_no_client_data": True},
                "run_id": "r", "matter_id": "m-missing",
            }))
            self.assertIn("Matter gate failed closed", missing_research["message"])

    def test_duplicate_open_fails(self):
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        again = json.loads(matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"}))
        self.assertEqual(again["contract"], "AgentError")

    def test_structurally_invalid_matter_fails_closed_through_tool_and_gates(self):
        import json as _json
        from pathlib import Path as _Path
        broken = new_matter("m-broken")
        del broken["intake"]["parties"]
        (_Path(self._tmp.name) / "m-broken.matter.json").write_text(
            _json.dumps(broken), encoding="utf-8"
        )
        recorded = json.loads(matter_store({
            "operation": "record", "matter_id": "m-broken", "run_id": "r",
            "section": "research_log", "entry": {"ref": "x"},
        }))
        self.assertEqual(recorded["contract"], "AgentError")
        self.assertEqual(recorded["code"], "matter_unavailable")

        import hermes_bcc.research as research_module

        class _GateContext:
            def get_config(self, key, default=None):
                return default
            def call_mcp(self, server, tool, arguments=None, **kwargs):
                return {"ok": True, "result": {"records": []}}

        request = {
            "source": "fedlex-sparql", "tool": "get_article",
            "arguments": {"query": "characteristic performance"},
            "privacy_review": {"status": "public", "confirmed_no_client_data": True},
            "run_id": "r", "matter_id": "m-broken",
        }
        result = json.loads(research_module.research_query(_GateContext(), request))
        self.assertEqual(result["contract"], "AgentError")
        self.assertEqual(result["code"], "privacy_blocked")

        from hermes_bcc.delivery import matter_gate_errors
        self.assertTrue(any("failed closed" in error for error in matter_gate_errors({"matter_id": "m-broken"})))
        from hermes_bcc.delivery import delivery_guard
        blocked = json.loads(delivery_guard({
            "deliverable": {"run_id": "r"}, "findings": [], "gatekeeper": {}, "citation": {},
            "matter_id": "m-broken",
        }))
        self.assertFalse(blocked["delivery_allowed"])

    def test_filesystem_errors_fail_closed_with_envelope(self):
        import stat
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"BCC_MATTER_DIR": directory}):
                read_only = Path(directory) / "read-only"
                read_only.mkdir()
                read_only.chmod(stat.S_IRUSR | stat.S_IXUSR)
                with patch.dict(os.environ, {"BCC_MATTER_DIR": str(read_only)}):
                    result = json.loads(matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"}))
                self.assertEqual(result["contract"], "AgentError")
                self.assertEqual(result["code"], "matter_unavailable")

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


if __name__ == "__main__":
    unittest.main()
