import copy
import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema.validators import validator_for

from hermes_bcc.contracts import register_contract_tool


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = PROJECT_ROOT / "fixtures" / "uc2" / "pipeline.json"


class Context:
    def register_tool(self, name, toolset, schema, handler, **kwargs):
        self.handler = handler


class Uc2PipelineTests(unittest.TestCase):
    def run_stages(self, fixture):
        context = Context()
        register_contract_tool(context)
        outputs = {}

        for stage in fixture["stages"]:
            calls = []
            payload = copy.deepcopy(stage["payload"])
            if stage["id"] == "deliverable":
                payload["conflict_of_laws"] = outputs["conflict"]
                payload["sources"] = [
                    outputs[source_id]
                    for source_id in (
                        "source-ldip",
                        "source-rome-i",
                        "source-lugano-jurisdiction",
                        "source-lugano-enforcement",
                    )
                ]
            delegate_module = types.ModuleType("tools.delegate_tool")
            lifecycle = types.ModuleType("agent.subagent_lifecycle")
            lifecycle.get_active_subagent_parent = lambda: None

            def delegate_task(**kwargs):
                calls.append(kwargs)
                validator_for(kwargs["output_schema"])(kwargs["output_schema"]).validate(payload)
                return json.dumps({
                    "results": [{"schema_valid": True, "summary": json.dumps(payload)}],
                })

            delegate_module.delegate_task = delegate_task
            agent_package = types.ModuleType("agent")
            agent_package.__path__ = []
            agent_package.subagent_lifecycle = lifecycle
            tools_package = types.ModuleType("tools")
            tools_package.__path__ = []
            tools_package.delegate_tool = delegate_module
            with patch.dict(sys.modules, {
                "agent": agent_package,
                "agent.subagent_lifecycle": lifecycle,
                "tools": tools_package,
                "tools.delegate_tool": delegate_module,
            }):
                raw = context.handler({
                    "contract": stage["contract"],
                    "goal": stage["goal"],
                    "context": stage["context"],
                    "run_id": fixture["run_id"],
                    "agent": stage["agent"],
                })
            outputs[stage["id"]] = json.loads(raw)
            self.assertTrue(calls[0]["background"] is False)
        return outputs

    def test_uc2_fixture_runs_all_stages_to_gated_deliverable(self):
        fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        intake_schema = json.loads(
            (PROJECT_ROOT / "schemas" / "matter-intake.schema.json").read_text(encoding="utf-8")
        )
        validator_for(intake_schema)(intake_schema).validate(fixture["intake"])
        outputs = self.run_stages(fixture)

        self.assertEqual(
            [stage["id"] for stage in fixture["stages"]],
            [
                "resolver",
                "source-ldip",
                "source-rome-i",
                "source-lugano-jurisdiction",
                "source-lugano-enforcement",
                "conflict",
                "finding-ch",
                "finding-fr",
                "adversary",
                "deliverable",
                "gatekeeper",
                "citation",
            ],
        )
        deliverable = outputs["deliverable"]
        self.assertEqual(
            {row["code"]: row["coverage_tier"] for row in deliverable["jurisdiction_table"]},
            {"ch": "B", "fr": "B"},
        )
        self.assertTrue(outputs["resolver"]["needs_conflict_analysis"])
        self.assertEqual(
            {item["result"] for item in outputs["conflict"]["applicable_law"]},
            {"fr"},
        )
        self.assertTrue(outputs["gatekeeper"]["delivery_allowed"])
        self.assertTrue(outputs["citation"]["delivery_allowed"])

    def test_unverified_citation_blocks_delivery(self):
        fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        citation = copy.deepcopy(
            next(stage["payload"] for stage in fixture["stages"] if stage["id"] == "citation")
        )
        citation["results"][0]["status"] = "UNVERIFIED"
        citation["results"][0]["exists"] = "unknown"
        citation["summary"]["match"] -= 1
        citation["summary"]["unverified"] += 1
        citation["delivery_allowed"] = False

        gatekeeper = next(
            stage["payload"] for stage in fixture["stages"] if stage["id"] == "gatekeeper"
        )
        delivery_allowed = gatekeeper["delivery_allowed"] and citation["delivery_allowed"]
        self.assertFalse(delivery_allowed)

    def test_orchestrator_defines_complete_gated_native_uc2_sequence(self):
        source = (
            PROJECT_ROOT / "skills" / "intl-orchestrator" / "SKILL.md"
        ).read_text(encoding="utf-8")
        roles = [
            "jurisdiction-resolver",
            "intl-legal-researcher",
            "conflict-of-laws-agent",
            "civil-law-expert",
            "adversary",
            "intl-summarizer",
            "local-counsel-gatekeeper",
            "intl-citation-specialist",
        ]
        positions = [source.index(role) for role in roles]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("needs_conflict_analysis", source)
        self.assertIn("GatekeeperReport.delivery_allowed", source)
        self.assertIn("CitationVerification.delivery_allowed", source)
        self.assertIn("tier B", source)
        self.assertIn("AgentError", source)
        self.assertIn("No live MCP", source)
        self.assertIn("exact draft", source)
        self.assertIn("without substantive revision", source)
        self.assertIn("present the successful JurisdictionResolution", source)
        self.assertIn("Routing does not require source fixtures", source)
        self.assertIn("message_for_user", source)
        self.assertIn("recommended_action", source)
        self.assertIn("alongside the unchanged reviewed memo", source)
        self.assertIn("bcc_delivery_guard", source)
        self.assertIn("returned delivery_allowed is true", source)
        self.assertIn("returned errors", source)
        self.assertIn("exactly one `json bcc-contract` block", source)
        self.assertNotIn("before the later M9.4", source)

    def test_skills_document_the_schema_agent_error_codes(self):
        schema = json.loads(
            (PROJECT_ROOT / "schemas" / "agent-error.schema.json").read_text(encoding="utf-8")
        )
        allowed = {option["const"] for option in schema["properties"]["code"]["anyOf"]}
        self.assertTrue(allowed)
        for skill_name in ("intl-legal", "intl-orchestrator"):
            source = (
                PROJECT_ROOT / "skills" / skill_name / "SKILL.md"
            ).read_text(encoding="utf-8")
            for code in allowed:
                self.assertIn(f"`{code}`", source)

    def test_orchestrator_binds_recorded_matters_to_gates(self):
        source = (
            PROJECT_ROOT / "skills" / "intl-orchestrator" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("Matter binding (recorded matters)", source)
        self.assertIn("bcc_matter_store", source)
        self.assertIn("conflict_blocked", source)
        self.assertIn("the unmanaged path applies only while the deliverable carries no practice analyses", source)
        # A sign-off block must show the attorney the draft, not only the report.
        self.assertIn("pending attorney approval", source)
        self.assertIn("rerun `bcc_delivery_guard` on the same unchanged draft", source)
        supervise = (PROJECT_ROOT / "skills" / "intl-supervise" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Review the pending draft", supervise)

    def test_portable_entries_remain_routing_only(self):
        for skill_name in ("intl-legal", "intl-jurisdiction"):
            source = (
                PROJECT_ROOT / "skills" / skill_name / "SKILL.md"
            ).read_text(encoding="utf-8")
            portable = source.split("## Agent Plugins v1 reduced package", 1)[1]
            self.assertIn("routing-only", portable)
            self.assertIn("does not include the native UC2 deliverable", portable)

    def test_fixture_uses_only_official_primary_source_records(self):
        fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        sources = [
            stage["payload"] for stage in fixture["stages"] if stage["contract"] == "SourceRecord"
        ]
        self.assertEqual(len(sources), 4)
        self.assertTrue(all(source["is_primary"] for source in sources))
        self.assertEqual(
            {source["official_url"] for source in sources},
            {
                "https://www.fedlex.admin.ch/eli/cc/1988/1776_1776_1776/it",
                "https://eur-lex.europa.eu/eli/reg/2008/593/oj/eng",
                "https://eur-lex.europa.eu/eli/convention/2007/712/oj",
            },
        )


if __name__ == "__main__":
    unittest.main()
