import json
import re
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema.validators import validator_for

from hermes_bcc.contracts import (
    build_delegation_task,
    load_contract_schema,
    parse_contract_text,
    parse_delegated_result,
    register_contract_tool,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def jurisdiction_resolution():
    return {
        "contract": "JurisdictionResolution",
        "version": "0.1",
        "run_id": "2026-12-06-test-run",
        "agent": "jurisdiction-resolver",
        "created_at": "2026-12-06T14:30:00Z",
        "jurisdictions": [],
        "supranational_frameworks": [],
        "cross_border": False,
        "needs_conflict_analysis": False,
        "missing_information": [],
        "confidence": 0.5,
    }


def delegated_agent_error():
    return {
        "contract": "AgentError",
        "version": "0.1",
        "run_id": "2026-12-06-test-run",
        "agent": "jurisdiction-resolver",
        "created_at": "2026-12-06T14:32:00Z",
        "code": "out_of_scope",
        "message": "The supplied request is outside jurisdiction routing.",
        "recoverable": True,
        "suggested_next_step": "Clarify the requested jurisdiction-routing scope.",
    }


def contract_block(payload):
    return f"Human-readable routing summary.\n\n```json bcc-contract\n{json.dumps(payload)}\n```"


class DelegationContext:
    def __init__(self):
        self.tools = {}

    def register_tool(self, name, toolset, schema, handler, **kwargs):
        self.tools[name] = {
            "toolset": toolset,
            "schema": schema,
            "handler": handler,
            "options": kwargs,
        }


def hermes_delegation(response, parent_agent, calls):
    lifecycle = types.ModuleType("agent.subagent_lifecycle")
    lifecycle.get_active_subagent_parent = lambda: parent_agent
    delegate_module = types.ModuleType("tools.delegate_tool")
    def delegate_task(**kwargs):
        calls.append(kwargs)
        return response
    delegate_module.delegate_task = delegate_task
    agent_package = types.ModuleType("agent")
    agent_package.__path__ = []
    agent_package.subagent_lifecycle = lifecycle
    tools_package = types.ModuleType("tools")
    tools_package.__path__ = []
    tools_package.delegate_tool = delegate_module
    return patch.dict(sys.modules, {
        "agent": agent_package,
        "agent.subagent_lifecycle": lifecycle,
        "tools": tools_package,
        "tools.delegate_tool": delegate_module,
    })


class ContractSchemaTests(unittest.TestCase):
    def test_all_generated_schemas_are_valid_json_schema_2020_12(self):
        paths = sorted((PROJECT_ROOT / "schemas").glob("*.schema.json"))
        self.assertEqual(len(paths), 14)
        for path in paths:
            with self.subTest(path=path.name):
                schema = json.loads(path.read_text(encoding="utf-8"))
                validator_for(schema).check_schema(schema)

    def test_generated_schemas_enforce_literal_choices_and_valid_unions(self):
        resolution = jurisdiction_resolution()
        resolution["jurisdictions"] = [{
            "code": "de",
            "legal_family": "civil_law",
            "roles": ["comparison"],
            "connecting_factors": [],
            "coverage_tier_expected": "C",
            "pack": {"id": "de", "level": "none"},
            "mcp_sources": [],
        }]
        schema = load_contract_schema("JurisdictionResolution")
        validator = validator_for(schema)(schema)
        resolution["jurisdictions"][0]["connecting_factors"] = [
            {"factor": "seat", "fact_ref": "F2", "note": "Second supplied fact."},
            {
                "factor": "place_of_performance",
                "fact_ref": "D2",
                "note": "Second supplied document.",
            },
        ]
        self.assertTrue(validator.is_valid(resolution))
        resolution["jurisdictions"][0]["mcp_sources"] = ["fedlex-sparql", "openlaw"]
        self.assertTrue(validator.is_valid(resolution))
        for legacy_or_candidate in (["lawstronaut"], ["swiss-caselaw"], ["courtlistener"]):
            resolution["jurisdictions"][0]["mcp_sources"] = legacy_or_candidate
            self.assertFalse(validator.is_valid(resolution), legacy_or_candidate)
        resolution["jurisdictions"][0]["mcp_sources"] = []
        resolution["jurisdictions"][0]["pack"]["level"] = "unknown"
        self.assertFalse(validator.is_valid(resolution))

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
        intake_validator = validator_for(load_contract_schema("MatterIntake"))(
            load_contract_schema("MatterIntake")
        )
        self.assertTrue(intake_validator.is_valid(intake))
        intake["user_jurisdiction"] = "de"
        self.assertTrue(intake_validator.is_valid(intake))
        intake["privacy_mode"] = "unknown"
        self.assertFalse(intake_validator.is_valid(intake))

    def test_build_delegation_task_loads_schema_and_forces_sync_result(self):
        intake = json.dumps({"contract": "MatterIntake"})
        task = build_delegation_task(
            "JurisdictionResolution",
            "Resolve jurisdictions",
            intake,
        )

        self.assertEqual(task["goal"], "Resolve jurisdictions")
        self.assertEqual(task["context"], intake)
        self.assertIs(task["background"], False)
        self.assertEqual(task["output_schema"]["anyOf"], [
            {"$ref": "#/$defs/JurisdictionResolution"},
            {"$ref": "#/$defs/AgentError"},
        ])
        self.assertEqual(
            task["output_schema"]["$defs"]["JurisdictionResolution"]["properties"]["contract"]["const"],
            "JurisdictionResolution",
        )
        self.assertEqual(
            load_contract_schema("JurisdictionResolution")["properties"],
            task["output_schema"]["$defs"]["JurisdictionResolution"]["properties"],
        )

    def test_parse_contract_text_reads_only_one_bcc_contract_block(self):
        payload = jurisdiction_resolution()
        self.assertEqual(parse_contract_text(contract_block(payload)), payload)

        with self.assertRaises(ValueError):
            parse_contract_text(json.dumps(payload))
        with self.assertRaises(ValueError):
            parse_contract_text(contract_block(payload) + "\n" + contract_block(payload))
        with self.assertRaises(ValueError):
            parse_contract_text(contract_block(payload).replace("json bcc-contract", "json"))

    def test_delegated_result_accepts_only_schema_validated_raw_json(self):
        payload = jurisdiction_resolution()
        result = {"schema_valid": True, "summary": json.dumps(payload)}
        self.assertEqual(
            parse_delegated_result(
                result,
                "JurisdictionResolution",
                "2026-12-06-test-run",
                "jurisdiction-resolver",
            ),
            payload,
        )

    def test_schema_valid_agent_error_preserves_recovery_details(self):
        payload = delegated_agent_error()
        result = {"schema_valid": True, "summary": json.dumps(payload)}

        self.assertEqual(
            parse_delegated_result(
                result,
                "JurisdictionResolution",
                "2026-12-06-test-run",
                "jurisdiction-resolver",
            ),
            payload,
        )

    def test_invalid_delegated_result_becomes_agent_error_without_parsing_summary(self):
        payload = jurisdiction_resolution()
        result = {"schema_valid": False, "summary": contract_block(payload)}
        error = parse_delegated_result(
            result,
            "JurisdictionResolution",
            "2026-12-06-test-run",
            "jurisdiction-resolver",
        )

        self.assertEqual(error["contract"], "AgentError")
        self.assertEqual(error["code"], "contract_unfulfillable")
        self.assertEqual(error["run_id"], payload["run_id"])
        self.assertEqual(error["agent"], "jurisdiction-resolver")
        self.assertTrue(error["recoverable"])
        self.assertNotIn("Human-readable", error["message"])

    def test_native_tool_uses_active_parent_and_synchronous_public_delegation(self):
        payload = jurisdiction_resolution()
        response = json.dumps({
            "results": [{"schema_valid": True, "summary": json.dumps(payload)}],
        })
        context = DelegationContext()
        register_contract_tool(context)
        registration = context.tools["bcc_delegate_contract"]
        parent_agent = object()
        calls = []

        with hermes_delegation(response, parent_agent, calls):
            result = registration["handler"]({
                "contract": "JurisdictionResolution",
                "goal": "Resolve jurisdictions",
                "context": "Complete MatterIntake JSON",
                "run_id": payload["run_id"],
                "agent": "jurisdiction-resolver",
            })

        self.assertEqual(json.loads(result), payload)
        call = calls[0]
        self.assertIs(call["parent_agent"], parent_agent)
        self.assertIs(call["background"], False)
        self.assertEqual(
            call["output_schema"]["$defs"]["JurisdictionResolution"]["properties"]["contract"]["const"],
            "JurisdictionResolution",
        )
        self.assertIn("AgentError", call["output_schema"]["$defs"])
        self.assertEqual(
            registration["schema"]["parameters"]["required"],
            ["contract", "goal", "context", "run_id", "agent"],
        )

    def test_role_skill_contract_examples_validate(self):
        examples = {
            "intl-orchestrator": "MatterIntake",
            "jurisdiction-resolver": "JurisdictionResolution",
            "conflict-of-laws-agent": "ConflictOfLawsAnalysis",
            "civil-law-expert": "JurisdictionFinding",
            "adversary": "AdversarialAssessment",
            "local-counsel-gatekeeper": "GatekeeperReport",
            "intl-citation-specialist": "CitationVerification",
            "intl-summarizer": "Deliverable",
        }
        for skill_name, contract_name in examples.items():
            with self.subTest(skill=skill_name):
                source = (
                    PROJECT_ROOT / "skills" / skill_name / "SKILL.md"
                ).read_text(encoding="utf-8")
                payload = parse_contract_text(source)
                self.assertEqual(payload["contract"], contract_name)

    def test_researcher_source_record_example_validates(self):
        source = (
            PROJECT_ROOT / "skills" / "intl-legal-researcher" / "SKILL.md"
        ).read_text(encoding="utf-8")
        match = re.search(r"```json\r?\n([\s\S]*?)```", source)
        self.assertIsNotNone(match)
        payload = json.loads(match.group(1))
        schema = load_contract_schema("SourceRecord")
        validator_for(schema)(schema).validate(payload)
        self.assertNotIn("contract", payload)

    def test_multi_producer_contracts_do_not_pin_example_agent(self):
        for contract_name in (
            "JurisdictionFinding",
            "AdversarialAssessment",
            "Deliverable",
        ):
            schema = load_contract_schema(contract_name)
            self.assertNotIn("const", schema["properties"]["agent"])

    def test_translation_is_reviewed_as_a_new_draft(self):
        source = (
            PROJECT_ROOT / "skills" / "legal-translator" / "SKILL.md"
        ).read_text(encoding="utf-8").lower()
        self.assertIn("translated draft", source)
        self.assertIn("both gates", source)
        self.assertIn("bcc_delivery_guard", source)
        self.assertIn("unpublished draft", source)

    def test_citation_handoff_preserves_existing_claim_ids(self):
        orchestrator = (
            PROJECT_ROOT / "skills" / "intl-orchestrator" / "SKILL.md"
        ).read_text(encoding="utf-8")
        citation = (
            PROJECT_ROOT / "skills" / "intl-citation-specialist" / "SKILL.md"
        ).read_text(encoding="utf-8")

        self.assertIn("actual JurisdictionFinding objects", orchestrator)
        self.assertIn("existing claim.id", citation)
        self.assertIn("Do not renumber", citation)
        self.assertIn("memo order", citation)

    def test_summarizer_releases_only_the_reviewed_draft(self):
        source = (
            PROJECT_ROOT / "skills" / "intl-summarizer" / "SKILL.md"
        ).read_text(encoding="utf-8")
        source = source.lower()
        self.assertIn("draft", source)
        self.assertIn("exact draft", source)
        self.assertIn("before delivery", source)
        self.assertIn("without substantive revision", source)

    def test_entry_skills_define_distinct_native_and_portable_paths(self):
        for skill_name in ("intl-legal", "intl-jurisdiction"):
            source = (
                PROJECT_ROOT / "skills" / skill_name / "SKILL.md"
            ).read_text(encoding="utf-8")
            self.assertIn("Native Hermes", source)
            self.assertIn("bcc_delegate_contract", source)
            self.assertIn("Agent Plugins v1", source)
            self.assertIn("jurisdiction-resolver", source)
            self.assertIn("json bcc-contract", source)
            self.assertIn("Do not switch paths", source)

    def test_portable_paths_use_catalog_namespace_and_blocking_questions(self):
        for skill_name in ("intl-legal", "intl-jurisdiction"):
            source = (
                PROJECT_ROOT / "skills" / skill_name / "SKILL.md"
            ).read_text(encoding="utf-8")
            portable = source.split("## Agent Plugins v1 reduced package", 1)[1]
            self.assertNotIn(
                "bettercallclaude-international:jurisdiction-resolver",
                portable,
            )
            self.assertIn("skills_list()", portable)
            self.assertIn("same package", portable)
            self.assertIn("blocking", portable)
            self.assertIn("wait", portable)
            self.assertIn("only when no blocking questions remain", portable)

    def test_native_tool_returns_agent_error_for_invalid_delegate_response(self):
        response = json.dumps({
            "results": [{"schema_valid": False, "summary": '{"contract":"JurisdictionResolution"}'}],
        })
        context = DelegationContext()
        register_contract_tool(context)
        handler = context.tools["bcc_delegate_contract"]["handler"]

        with hermes_delegation(response, object(), []):
            result = json.loads(handler({
                "contract": "JurisdictionResolution",
                "goal": "Resolve jurisdictions",
                "context": "Complete MatterIntake JSON",
                "run_id": "2026-12-06-test-run",
                "agent": "jurisdiction-resolver",
            }))

        self.assertEqual(result["contract"], "AgentError")
        self.assertEqual(result["code"], "contract_unfulfillable")


if __name__ == "__main__":
    unittest.main()
