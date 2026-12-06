import json

from .contracts import load_contract_schema


def validation_errors(contract_name, payload):
    from jsonschema.validators import validator_for

    schema = load_contract_schema(contract_name)
    validator = validator_for(schema)(schema)
    return [
        f"{contract_name} schema: {error.message}"
        for error in sorted(validator.iter_errors(payload), key=lambda error: list(error.absolute_path))
    ]


def delivery_guard(args):
    deliverable = args["deliverable"]
    findings = args["findings"]
    gatekeeper = args["gatekeeper"]
    citation = args["citation"]
    errors = []
    for contract_name, payload in (
        ("Deliverable", deliverable),
        ("GatekeeperReport", gatekeeper),
        ("CitationVerification", citation),
    ):
        errors.extend(validation_errors(contract_name, payload))
    for finding in findings:
        errors.extend(validation_errors("JurisdictionFinding", finding))
    if errors:
        return json.dumps({"delivery_allowed": False, "errors": errors, "warnings": gatekeeper.get("flags", [])})

    flags = gatekeeper["flags"]
    if any(flag["severity"] == "block" for flag in flags):
        errors.append("Gatekeeper contains a block flag")
    if not gatekeeper["delivery_allowed"]:
        errors.append("Gatekeeper delivery_allowed is false")

    results = citation["results"]
    summary = {
        "match": sum(result["status"] == "MATCH" for result in results),
        "partial": sum(result["status"] == "PARTIAL" for result in results),
        "mismatch": sum(result["status"] == "MISMATCH" for result in results),
        "unverified": sum(result["status"] == "UNVERIFIED" for result in results),
    }
    if summary != citation["summary"]:
        errors.append("Citation summary does not match results")
    if summary["mismatch"] or summary["unverified"]:
        errors.append("Citation MISMATCH or UNVERIFIED blocks delivery")
    if not citation["delivery_allowed"]:
        errors.append("Citation delivery_allowed is false")

    flagged_claims = {
        flag["claim_ref"]
        for flag in flags
        if flag["severity"] in {"warn", "block"}
    }
    for finding in findings:
        for claim in finding["claims"]:
            if claim["basis"] == "legal_family_principle" and finding["coverage_tier"] != "C":
                errors.append(f"Claim {claim['id']} uses legal_family_principle but its finding is not tier C")
            if finding["coverage_tier"] == "C" and claim["id"] not in flagged_claims:
                errors.append(f"Tier C claim {claim['id']} has no gatekeeper warning or block")

    return json.dumps({
        "delivery_allowed": not errors,
        "errors": errors,
        "warnings": flags,
    }, ensure_ascii=False)


def register_delivery_guard(ctx):
    ctx.register_tool(
        "bcc_delivery_guard",
        toolset="bettercallclaude-international",
        schema={
            "name": "bcc_delivery_guard",
            "description": "Validate an exact legal deliverable, findings, and both quality gates before release.",
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "deliverable": {"type": "object"},
                    "findings": {"type": "array", "items": {"type": "object"}},
                    "gatekeeper": {"type": "object"},
                    "citation": {"type": "object"},
                },
                "required": ["deliverable", "findings", "gatekeeper", "citation"],
            },
        },
        handler=delivery_guard,
        description="Validate delivery gates and return warnings without modifying the memo.",
    )
