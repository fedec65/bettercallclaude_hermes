import json
from pathlib import Path


INTENT_CAPABILITIES = {
    "research": {
        "legislation", "case_law", "official_gazette", "treaty",
        "legal_commentary", "citation", "citation_verification",
    },
    "conflict": {
        "legislation", "case_law", "treaty", "legal_commentary",
        "citation", "citation_verification",
    },
    "compare": {
        "legislation", "case_law", "official_gazette", "treaty",
        "legal_commentary", "citation", "citation_verification",
    },
    "adversarial": {
        "legislation", "case_law", "official_gazette", "treaty",
        "citation", "citation_verification",
    },
    "cite": {"citation", "citation_verification"},
    "draft": {
        "legislation", "case_law", "official_gazette", "treaty",
        "citation", "method_search", "method_retrieval", "template_search",
    },
    "horizon": {"official_gazette", "legislation"},
    "coverage": set(),
    "compliance": {"sanctions_screening", "entity_lookup", "method_search"},
    "jurisdiction": set(),
}
METHOD_CAPABILITIES = {"method_search", "method_retrieval", "template_search"}


def package_root():
    return Path(__file__).resolve().parent.parent


def load_source_registry():
    path = package_root() / "mcp" / "sources.json"
    return json.loads(path.read_text(encoding="utf-8"))


def is_source_eligible(source):
    return (
        source.get("bundle_status") == "packaged"
        and source.get("technical_review") == "verified"
        and source.get("legal_review") == "approved"
    )


def lifecycle_reason(source):
    reasons = []
    if source.get("bundle_status") != "packaged":
        reasons.append("endpoint is not packaged")
    if source.get("technical_review") != "verified":
        reasons.append(f"technical review is {source.get('technical_review')}")
    if source.get("legal_review") != "approved":
        reasons.append(f"legal review is {source.get('legal_review')}")
    return "; ".join(reasons) if reasons else "no lifecycle blockers recorded"


def find_source(source_id):
    for source in load_source_registry()["sources"]:
        if source["id"] == source_id:
            return source
    return None


def source_view(source, reason=None):
    view = {
        "id": source["id"],
        "role": source["role"],
        "jurisdictions": source["jurisdictions"],
        "capabilities": source["capabilities"],
        "authentication": source["authentication"],
        "bundle_status": source["bundle_status"],
        "technical_review": source["technical_review"],
        "legal_review": source["legal_review"],
        "evidence_role": source["evidence_role"],
        "provider": source["provider"],
        "coverage": source["coverage"],
    }
    if reason:
        view["reason"] = reason
    return view


def jurisdiction_state(sources, jurisdiction, requested_capabilities):
    exact = [
        source for source in sources
        if source["role"] != "method_library" and jurisdiction in source["jurisdictions"]
    ]
    matching = [
        source for source in exact
        if not requested_capabilities
        or requested_capabilities.intersection(source["capabilities"])
    ]
    eligible = [source for source in matching if is_source_eligible(source)]
    if eligible:
        return {
            "state": "configured",
            "source_ids": sorted(source["id"] for source in eligible),
        }
    candidates = [source for source in matching if not is_source_eligible(source)]
    if candidates:
        return {
            "state": "candidate",
            "candidate_ids": sorted(source["id"] for source in candidates),
        }
    if exact:
        return {
            "state": "limited",
            "reason": "available sources do not cover the requested capability",
        }
    return {
        "state": "unavailable",
        "reason": "no verified national MCP source",
    }


def select_sources(jurisdictions, intent, capabilities=None, include_methods=False, privacy_mode="strict"):
    if not jurisdictions or not all(isinstance(code, str) and code for code in jurisdictions):
        raise ValueError("jurisdictions must be a non-empty string array")
    if intent not in INTENT_CAPABILITIES:
        raise ValueError(f"unsupported intent '{intent}'")
    if privacy_mode not in {"strict", "balanced", "cloud"}:
        raise ValueError("privacy_mode must be strict, balanced, or cloud")

    requested = list(dict.fromkeys(jurisdictions))
    requested_capabilities = set(capabilities or INTENT_CAPABILITIES[intent])
    if include_methods:
        requested_capabilities.update(METHOD_CAPABILITIES)
    sources = load_source_registry()["sources"]
    eligible_sources = []
    candidate_sources = []
    method_sources = []
    method_candidates = []

    for source in sources:
        source_capabilities = set(source["capabilities"])
        if source["role"] == "method_library":
            if not include_methods:
                continue
            view = source_view(source)
            if is_source_eligible(source):
                method_sources.append(view)
            else:
                method_candidates.append(source_view(source, lifecycle_reason(source)))
            continue

        scoped = (
            source["jurisdictions"] == ["*"]
            or bool(set(requested).intersection(source["jurisdictions"]))
        )
        if not scoped:
            continue
        if requested_capabilities and not requested_capabilities.intersection(source_capabilities):
            continue
        if is_source_eligible(source):
            eligible_sources.append(source_view(source))
        else:
            candidate_sources.append(source_view(source, lifecycle_reason(source)))

    status = {
        code: jurisdiction_state(sources, code, requested_capabilities)
        for code in requested
    }
    unavailable = [
        {"jurisdiction": code, "reason": state["reason"]}
        for code, state in status.items()
        if state["state"] == "unavailable"
    ]
    return {
        "eligible_sources": sorted(eligible_sources, key=lambda source: source["id"]),
        "candidate_sources": sorted(candidate_sources, key=lambda source: source["id"]),
        "method_sources": sorted(method_sources, key=lambda source: source["id"]),
        "method_candidates": sorted(method_candidates, key=lambda source: source["id"]),
        "jurisdiction_status": status,
        "unavailable": unavailable,
    }


def source_select(ctx, args):
    try:
        result = select_sources(
            jurisdictions=args["jurisdictions"],
            intent=args["intent"],
            capabilities=args.get("capabilities"),
            include_methods=args.get("include_methods", False),
            privacy_mode=args.get("privacy_mode", "strict"),
        )
        return json.dumps({"success": True, **result}, ensure_ascii=False)
    except (KeyError, TypeError, ValueError) as error:
        return json.dumps({"success": False, "error": str(error)}, ensure_ascii=False)


def register_source_selector(ctx):
    ctx.register_tool(
        "bcc_source_select",
        toolset="bettercallclaude-international",
        schema={
            "name": "bcc_source_select",
            "description": (
                "Select eligible national, auxiliary and method-library MCP sources "
                "without making network calls or activating servers."
            ),
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "jurisdictions": {
                        "type": "array",
                        "minItems": 1,
                        "items": {"type": "string"},
                    },
                    "intent": {"type": "string"},
                    "capabilities": {"type": "array", "items": {"type": "string"}},
                    "include_methods": {"type": "boolean"},
                    "privacy_mode": {"type": "string"},
                },
                "required": ["jurisdictions", "intent"],
            },
        },
        handler=lambda args: source_select(ctx, args),
        description="Read-only MCP source and method selection.",
    )
