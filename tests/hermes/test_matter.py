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
            path.write_bytes(b"\xff\xfe invalid utf-8")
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
