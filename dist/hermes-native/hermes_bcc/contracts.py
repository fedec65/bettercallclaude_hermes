import copy
import json
import re
from datetime import datetime, timezone
from pathlib import Path


CONTRACT_BLOCK = re.compile(
    r"^```json bcc-contract[ \t]*\r?\n(.*?)^```[ \t]*$",
    re.MULTILINE | re.DOTALL,
)


def schema_path(contract_name):
    filename = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", contract_name).lower()
    return Path(__file__).resolve().parent.parent / "schemas" / f"{filename}.schema.json"


def load_contract_schema(contract_name):
    return json.loads(schema_path(contract_name).read_text(encoding="utf-8"))


def build_delegation_task(contract_name, goal, context):
    success_schema = load_contract_schema(contract_name)
    if contract_name == "AgentError":
        output_schema = success_schema
    else:
        error_schema = load_contract_schema("AgentError")
        definitions = copy.deepcopy(success_schema["$defs"])
        for schema, name in ((success_schema, contract_name), (error_schema, "AgentError")):
            definition = copy.deepcopy(schema)
            for key in ("$schema", "$defs", "title"):
                definition.pop(key, None)
            definitions[name] = definition
        output_schema = {
            "$schema": success_schema["$schema"],
            "anyOf": [
                {"$ref": f"#/$defs/{contract_name}"},
                {"$ref": "#/$defs/AgentError"},
            ],
            "$defs": definitions,
        }
    return {
        "goal": goal,
        "context": context,
        "background": False,
        "output_schema": output_schema,
    }


def agent_error(run_id, agent, message, code="contract_unfulfillable", suggested_next_step=None):
    return {
        "contract": "AgentError",
        "version": "0.1",
        "run_id": run_id,
        "agent": agent,
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "code": code,
        "message": message,
        "recoverable": True,
        "suggested_next_step": suggested_next_step or (
            "Correct the delegated output or return an explicit AgentError; "
            "do not infer a contract from prose."
        ),
    }


def validate_contract_payload(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get("contract"), str):
        raise ValueError("Contract payload must be a JSON object with a contract name")
    from jsonschema.validators import validator_for

    schema = load_contract_schema(payload["contract"])
    errors = sorted(
        validator_for(schema)(schema).iter_errors(payload),
        key=lambda error: list(error.absolute_path),
    )
    if errors:
        raise ValueError("Contract validation failed: " + "; ".join(error.message for error in errors))
    return payload


def parse_contract_text(text):
    matches = list(CONTRACT_BLOCK.finditer(text or ""))
    if len(matches) != 1:
        raise ValueError("Expected exactly one json bcc-contract block")
    try:
        payload = json.loads(matches[0].group(1))
    except json.JSONDecodeError as error:
        raise ValueError("Contract block is not valid JSON") from error
    return validate_contract_payload(payload)


def parse_delegated_result(result, contract_name, run_id, agent):
    if result.get("schema_valid") is not True:
        details = result.get("schema_errors") or result.get("error") or "missing schema validation"
        return agent_error(
            run_id,
            agent,
            f"Delegated {contract_name} output was not schema-valid: {details}",
        )
    try:
        payload = json.loads(result.get("summary", ""))
    except (TypeError, json.JSONDecodeError):
        return agent_error(run_id, agent, "Delegated output was not raw JSON")
    if not isinstance(payload, dict):
        return agent_error(run_id, agent, "Delegated output was not a JSON object")
    if payload.get("contract") == "AgentError":
        return payload
    if contract_name == "SourceRecord" and "contract" not in payload:
        return payload
    if payload.get("contract") != contract_name:
        return agent_error(run_id, agent, f"Delegated output was not a {contract_name} contract")
    return payload


def register_contract_tool(ctx):
    def handler(args, parent_agent=None):
        contract_name = args["contract"]
        run_id = args["run_id"]
        agent = args["agent"]
        task = build_delegation_task(contract_name, args["goal"], args["context"])
        try:
            from agent.subagent_lifecycle import get_active_subagent_parent
            from tools.delegate_tool import delegate_task

            raw = delegate_task(
                **task,
                parent_agent=parent_agent or get_active_subagent_parent(),
            )
            decoded = json.loads(raw) if isinstance(raw, str) else raw
            results = decoded.get("results", [])
            if len(results) != 1:
                raise ValueError("Expected exactly one synchronous delegation result")
            result = parse_delegated_result(results[0], contract_name, run_id, agent)
        except Exception as error:
            result = agent_error(run_id, agent, f"Delegation failed: {error}")
        return json.dumps(result, ensure_ascii=False)

    ctx.register_tool(
        "bcc_delegate_contract",
        toolset="bettercallclaude-international",
        schema={
            "name": "bcc_delegate_contract",
            "description": (
                "Run one synchronous Hermes subagent with a BetterCallClaude JSON contract. "
                "Returns the validated contract or AgentError."
            ),
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "contract": {"type": "string"},
                    "goal": {"type": "string"},
                    "context": {"type": "string"},
                    "run_id": {"type": "string"},
                    "agent": {"type": "string"},
                },
                "required": ["contract", "goal", "context", "run_id", "agent"],
            },
        },
        handler=handler,
        description="Delegate one schema-validated BetterCallClaude contract.",
    )
