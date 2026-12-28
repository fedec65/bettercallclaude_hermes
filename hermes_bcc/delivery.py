import json
import re

from .contracts import load_contract_schema

PRACTICE_CONTRACTS = {
    "CorporateAnalysis",
    "LitigationAssessment",
    "DataProtectionAssessment",
    "EmploymentAnalysis",
}

SOURCE_PLACEHOLDER = re.compile(r"\{\{source:([^}]*)\}\}")
FACT_PLACEHOLDER = re.compile(r"\[([A-Z][A-Z0-9_]+)\]")
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\([^)]*\)")


def practice_claim_pairs(payloads):
    """Deterministic (claim_ref, source_ref) pairs for sourced practice entries.

    claim_ref scheme: P:<Contract>:<section>:<ordinal> (1-based). The
    citation specialist uses the same scheme, so the guard can require a
    citation result for every practice statement that reaches the memo.
    """
    pairs = set()
    for payload in payloads:
        contract = payload.get("contract", "Practice")
        for section, entries in payload.items():
            if not isinstance(entries, list):
                continue
            for index, entry in enumerate(entries, start=1):
                if isinstance(entry, dict) and isinstance(entry.get("source"), str):
                    pairs.add((f"P:{contract}:{section}:{index}", entry["source"]))
    return pairs


def document_gate_errors(deliverable):
    """Deterministic drafting-placeholder lint over every document section.

    {{source:X}} must match the id of a delivered SourceRecord; every
    [UPPER_SNAKE] token must be declared in open_placeholders. Dashed tokens
    like [S-ROM-I-4] are citation asides, not placeholders, and are ignored.
    """
    errors = []
    source_ids = {source.get("id") for source in deliverable.get("sources", [])}
    declared = set(deliverable.get("open_placeholders") or [])
    for section in deliverable.get("sections", []):
        heading = section.get("heading", "<unknown>")
        body = MARKDOWN_LINK.sub("", section.get("body_markdown", ""))
        for reference in dict.fromkeys(SOURCE_PLACEHOLDER.findall(body)):
            if reference not in source_ids:
                errors.append(
                    f'Section "{heading}": source placeholder {{{{source:{reference}}}}} '
                    "does not match any delivered source id."
                )
        for token in dict.fromkeys(FACT_PLACEHOLDER.findall(body)):
            if token not in declared:
                errors.append(
                    f'Section "{heading}": placeholder [{token}] is not declared '
                    "in open_placeholders."
                )
    return errors


def section_citation_errors(deliverable, citation):
    """Per-section citation coverage for {{source:...}} assertions.

    Every source placeholder in a section body requires a citation result with
    the same source_ref AND section equal to the section heading. A MISMATCH or
    UNVERIFIED section result blocks delivery with a section-granular error.
    Envelope-level results (no section) never satisfy a section requirement.
    """
    errors = []
    results = citation.get("results", [])
    headings = [section.get("heading") for section in deliverable.get("sections", [])]
    for heading in sorted({h for h in headings if h is not None and headings.count(h) > 1}):
        errors.append(
            f'Duplicate section heading "{heading}"; '
            "section-scoped citation results would be ambiguous."
        )
    headings = set(headings)
    for result in results:
        section = result.get("section")
        if section is not None and section not in headings:
            errors.append(
                f'Citation result for claim {result.get("claim_ref")} references '
                f'unknown section "{section}".'
            )
    for section in deliverable.get("sections", []):
        heading = section.get("heading", "<unknown>")
        body = section.get("body_markdown", "")
        for reference in dict.fromkeys(SOURCE_PLACEHOLDER.findall(body)):
            matches = [
                result for result in results
                if result.get("source_ref") == reference and result.get("section") == heading
            ]
            if not matches:
                errors.append(
                    f'Section "{heading}": missing citation result for source {reference}.'
                )
            elif any(match["status"] in {"MISMATCH", "UNVERIFIED"} for match in matches):
                errors.append(
                    f'Section "{heading}": citation verification for source {reference} '
                    "is MISMATCH or UNVERIFIED; delivery is blocked."
                )
    return errors


def validation_errors(contract_name, payload):
    from jsonschema.validators import validator_for

    schema = load_contract_schema(contract_name)
    validator = validator_for(schema)(schema)
    return [
        f"{contract_name} schema: {error.message}"
        for error in sorted(validator.iter_errors(payload), key=lambda error: list(error.absolute_path))
    ]


def matter_gate_errors(args, ctx=None):
    matter_id = args.get("matter_id")
    if args.get("practice") and not matter_id:
        return ["A deliverable carrying practice analyses requires a recorded matter: "
                "pass matter_id (open one with /intl-matter)."]
    if not matter_id:
        return []
    from .matter import MatterError, load_matter, matter_path, supervision_decision
    try:
        matter = load_matter(matter_path(matter_id, ctx))
    except MatterError as error:
        return [f"Matter gate failed closed: {error}"]
    errors = []
    conflict = matter["intake"].get("conflict_check")
    if conflict == "confirmed_conflict":
        errors.append(
            f"Matter {matter_id} has a confirmed conflict; delivery is blocked until the conflict is cleared."
        )
    sign_off_reasons = []
    if conflict == "potential_conflict":
        sign_off_reasons.append(f"matter {matter_id} has a potential conflict")
    if args.get("practice"):
        sign_off_reasons.append("practice deliverable")
    if sign_off_reasons:
        run_id = args["deliverable"].get("run_id")
        deliverable_ref = args.get("deliverable_ref")
        if deliverable_ref and run_id and deliverable_ref != run_id:
            errors.append(
                f"deliverable_ref {deliverable_ref} does not match the deliverable run_id "
                f"{run_id}; refusing to bind approval to a different deliverable."
            )
        else:
            ref = run_id or deliverable_ref
            state = supervision_decision(matter, ref)
            if state != "approved":
                errors.append(
                    f"Deliverable {ref} requires responsible-attorney approval "
                    f"({'; '.join(sign_off_reasons)}; current state: {state or 'pending'}); "
                    "approve or reject with /intl-supervise."
                )
    return errors


def delivery_guard(args, ctx=None):
    # The matter gate never short-circuits the draft checks: the attorney is
    # asked to sign off only when the response shows sign-off as the sole
    # blocker, so every other reason the draft cannot be released must be
    # reported alongside it.
    gate_errors = matter_gate_errors(args, ctx)
    deliverable = args["deliverable"]
    findings = args["findings"]
    gatekeeper = args["gatekeeper"]
    citation = args["citation"]
    practice = args.get("practice") or []
    errors = []
    for contract_name, payload in (
        ("Deliverable", deliverable),
        ("GatekeeperReport", gatekeeper),
        ("CitationVerification", citation),
    ):
        errors.extend(validation_errors(contract_name, payload))
    for finding in findings:
        errors.extend(validation_errors("JurisdictionFinding", finding))
    for payload in practice:
        contract_name = payload.get("contract")
        if contract_name in PRACTICE_CONTRACTS:
            errors.extend(validation_errors(contract_name, payload))
        else:
            errors.append(f"Unknown practice contract {contract_name}")
    if errors:
        return json.dumps({"delivery_allowed": False, "errors": gate_errors + errors, "warnings": gatekeeper.get("flags", [])})

    errors.extend(gate_errors)
    errors.extend(document_gate_errors(deliverable))
    errors.extend(section_citation_errors(deliverable, citation))

    rows_by_jurisdiction = {}
    for row in deliverable["jurisdiction_table"]:
        code = row["code"]
        if code in rows_by_jurisdiction:
            errors.append(f"Duplicate deliverable coverage row for {code}")
        rows_by_jurisdiction[code] = row
    for finding in findings:
        code = finding["jurisdiction"]
        row = rows_by_jurisdiction.get(code)
        if row is None:
            errors.append(f"Deliverable coverage row is missing for {code}")
        elif row["coverage_tier"] != finding["coverage_tier"]:
            errors.append(
                f"Deliverable tier {row['coverage_tier']} for {code} "
                f"does not match finding tier {finding['coverage_tier']}"
            )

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
    expected_pairs = {
        (claim["id"], source_ref)
        for finding in findings
        for claim in finding["claims"]
        for source_ref in claim["sources"]
    }
    expected_pairs |= practice_claim_pairs(practice)
    actual_pairs = {
        (result["claim_ref"], result["source_ref"])
        for result in results
    }
    for claim_ref, source_ref in sorted(expected_pairs - actual_pairs):
        errors.append(f"Missing citation result for claim {claim_ref} and source {source_ref}")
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
            "description": "Validate an exact legal deliverable, findings, practice analyses, and both quality gates before release.",
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "deliverable": {"type": "object"},
                    "findings": {"type": "array", "items": {"type": "object"}},
                    "gatekeeper": {"type": "object"},
                    "citation": {"type": "object"},
                    "practice": {"type": "array", "items": {"type": "object"}},
                    "matter_id": {"type": "string"},
                    "deliverable_ref": {"type": "string"},
                },
                "required": ["deliverable", "findings", "gatekeeper", "citation"],
            },
        },
        handler=lambda args: delivery_guard(args, ctx=ctx),
        description="Validate delivery gates and return warnings without modifying the memo.",
    )
