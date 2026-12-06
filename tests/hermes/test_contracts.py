import json
import unittest
from pathlib import Path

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


def contract_block(payload):
    return f"Human-readable routing summary.\n\n```json bcc-contract\n{json.dumps(payload)}\n```"


class DelegationContext:
    def __init__(self, response):
        self.response = response
        self.tools = {}
        self.calls = []

    def register_tool(self, name, toolset, schema, handler, **kwargs):
        self.tools[name] = {
            "toolset": toolset,
            "schema": schema,
            "handler": handler,
            "options": kwargs,
        }

    def dispatch_tool(self, tool_name, args, **kwargs):
        self.calls.append({"name": tool_name, "args": args, "kwargs": kwargs})
        return self.response


class ContractSchemaTests(unittest.TestCase):
    def test_all_generated_schemas_are_valid_json_schema_2020_12(self):
        paths = sorted((PROJECT_ROOT / "schemas").glob("*.schema.json"))
        self.assertEqual(len(paths), 10)
        for path in paths:
            with self.subTest(path=path.name):
                schema = json.loads(path.read_text(encoding="utf-8"))
                validator_for(schema).check_schema(schema)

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
        self.assertEqual(
            task["output_schema"]["properties"]["contract"]["const"],
            "JurisdictionResolution",
        )
        self.assertEqual(
            load_contract_schema("JurisdictionResolution"),
            task["output_schema"],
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

    def test_native_tool_dispatches_schema_and_parent_and_returns_contract(self):
        payload = jurisdiction_resolution()
        response = json.dumps({
            "results": [{"schema_valid": True, "summary": json.dumps(payload)}],
        })
        context = DelegationContext(response)
        register_contract_tool(context)
        registration = context.tools["bcc_delegate_contract"]
        parent_agent = object()

        result = registration["handler"]({
            "contract": "JurisdictionResolution",
            "goal": "Resolve jurisdictions",
            "context": "Complete MatterIntake JSON",
            "run_id": payload["run_id"],
            "agent": "jurisdiction-resolver",
        }, parent_agent=parent_agent)

        self.assertEqual(json.loads(result), payload)
        call = context.calls[0]
        self.assertEqual(call["name"], "delegate_task")
        self.assertIs(call["kwargs"]["parent_agent"], parent_agent)
        self.assertIs(call["args"]["background"], False)
        self.assertEqual(
            call["args"]["output_schema"]["properties"]["contract"]["const"],
            "JurisdictionResolution",
        )
        self.assertEqual(
            registration["schema"]["parameters"]["required"],
            ["contract", "goal", "context", "run_id", "agent"],
        )

    def test_role_skill_contract_examples_validate(self):
        examples = {
            "intl-orchestrator": "MatterIntake",
            "jurisdiction-resolver": "JurisdictionResolution",
        }
        for skill_name, contract_name in examples.items():
            with self.subTest(skill=skill_name):
                source = (
                    PROJECT_ROOT / "skills" / skill_name / "SKILL.md"
                ).read_text(encoding="utf-8")
                payload = parse_contract_text(source)
                self.assertEqual(payload["contract"], contract_name)

    def test_native_tool_returns_agent_error_for_invalid_delegate_response(self):
        context = DelegationContext(json.dumps({
            "results": [{"schema_valid": False, "summary": '{"contract":"JurisdictionResolution"}'}],
        }))
        register_contract_tool(context)
        handler = context.tools["bcc_delegate_contract"]["handler"]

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
