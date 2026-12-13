import json
import unittest
from pathlib import Path

from hermes_bcc.sources import (
    is_source_eligible,
    load_source_registry,
    register_source_selector,
    select_sources,
    source_select,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PACKS = sorted(path.name for path in (PROJECT_ROOT / "packs").iterdir() if path.is_dir())


class SourceSelectionTests(unittest.TestCase):
    def test_all_country_packs_receive_one_uniform_status(self):
        result = select_sources(PACKS, "research", include_methods=True)

        self.assertEqual(set(result["jurisdiction_status"]), set(PACKS))
        self.assertEqual(
            result["jurisdiction_status"]["ch"],
            {
                "state": "configured",
                "source_ids": [
                    "bge-search",
                    "entscheidsuche",
                    "fedlex-sparql",
                    "onlinekommentar",
                ],
            },
        )
        self.assertEqual(result["jurisdiction_status"]["it"]["state"], "configured")
        self.assertEqual(result["jurisdiction_status"]["nl"]["state"], "candidate")
        self.assertEqual(
            result["jurisdiction_status"]["nl"]["candidate_ids"],
            ["dutch-law"],
        )
        self.assertEqual(result["jurisdiction_status"]["de"]["state"], "candidate")
        self.assertEqual(
            result["jurisdiction_status"]["de"]["candidate_ids"],
            ["german-federal-law"],
        )
        self.assertEqual(
            {item["jurisdiction"] for item in result["unavailable"]},
            {"ae", "at", "be", "sg", "us-ca", "us-de", "us-ny"},
        )

    def test_candidates_and_pending_methods_are_never_eligible(self):
        result = select_sources(["nl"], "research", include_methods=True)
        candidate_ids = [source["id"] for source in result["candidate_sources"]]
        method_candidate_ids = [source["id"] for source in result["method_candidates"]]
        method_source_ids = [source["id"] for source in result["method_sources"]]
        registry = load_source_registry()
        lawve = next(source for source in registry["sources"] if source["id"] == "lawve")

        self.assertIn("dutch-law", candidate_ids)
        self.assertFalse(any(source["id"] == "lawve" for source in result["eligible_sources"]))
        if is_source_eligible(lawve):
            self.assertIn("lawve", method_source_ids)
            self.assertNotIn("lawve", method_candidate_ids)
        else:
            self.assertIn("lawve", method_candidate_ids)
            self.assertNotIn("lawve", method_source_ids)

    def test_lawve_method_library_is_method_only(self):
        registry = load_source_registry()
        lawve = next(source for source in registry["sources"] if source["id"] == "lawve")

        self.assertFalse(is_source_eligible(lawve))
        self.assertEqual(lawve["role"], "method_library")
        self.assertEqual(lawve["evidence_role"], "method_only")
        self.assertEqual(
            lawve["allowed_tools"],
            ["lawvable_search_skills", "lawvable_get_skill_manifest"],
        )

    def test_selector_performs_no_network_call(self):
        class ExplodingContext:
            def call_mcp(self, *args, **kwargs):
                raise AssertionError("source selection must not call MCP")

        result = json.loads(source_select(ExplodingContext(), {
            "jurisdictions": ["ch", "nl"],
            "intent": "research",
            "include_methods": True,
            "privacy_mode": "strict",
        }))
        self.assertTrue(result["success"])
        self.assertEqual(result["jurisdiction_status"]["ch"]["state"], "configured")
        self.assertEqual(result["jurisdiction_status"]["nl"]["state"], "candidate")

    def test_tas_jurisprudence_is_not_eligible_for_generic_research(self):
        result = select_sources(["at"], "research")
        eligible_ids = [source["id"] for source in result["eligible_sources"]]
        self.assertNotIn("tas-jurisprudence", eligible_ids)

    def test_tas_jurisprudence_surfaces_only_with_explicit_sports_arbitration_capability(self):
        result = select_sources(["ch"], "research", capabilities=["sports_arbitration"])
        eligible_ids = [source["id"] for source in result["eligible_sources"]]
        self.assertIn("tas-jurisprudence", eligible_ids)

    def test_every_matter_intake_intent_yields_configured_ch(self):
        for intent in [
            "research", "conflict", "compare", "draft",
            "adversarial", "cite", "horizon", "coverage",
        ]:
            with self.subTest(intent=intent):
                result = select_sources(["ch"], intent)
                if intent == "cite":
                    # Switzerland has no national citation source; only the
                    # jurisdiction-agnostic legal-citations auxiliary exists.
                    self.assertIn(
                        result["jurisdiction_status"]["ch"]["state"],
                        ("configured", "limited"),
                    )
                else:
                    self.assertEqual(result["jurisdiction_status"]["ch"]["state"], "configured")

    def test_tool_schema_requires_jurisdictions_and_intent(self):
        context = RecordingSelectorContext()
        register_source_selector(context)
        self.assertEqual(context.tool["name"], "bcc_source_select")
        self.assertEqual(
            context.tool["schema"]["parameters"]["required"],
            ["jurisdictions", "intent"],
        )
        result = json.loads(context.tool["handler"]({
            "jurisdictions": ["ch"],
            "intent": "research",
        }))
        self.assertTrue(result["success"])


class RecordingSelectorContext:
    def __init__(self):
        self.tool = None

    def register_tool(self, name, toolset, schema, handler, **kwargs):
        self.tool = {
            "name": name,
            "toolset": toolset,
            "schema": schema,
            "handler": handler,
            "options": kwargs,
        }


if __name__ == "__main__":
    unittest.main()
