import json
import re
from pathlib import Path

from .contracts import agent_error
from .privacy import privacy_decision
from .sources import find_source, is_source_eligible, lifecycle_reason


FORBIDDEN_FIELDS = {
    "client",
    "client_name",
    "party",
    "parties",
    "facts",
    "documents",
    "document",
    "case_number",
    "address",
    "names",
    "name",
    "memo",
    "content",
    "text",
}


def contains_forbidden_field(value):
    if isinstance(value, dict):
        return any(
            key.lower() in FORBIDDEN_FIELDS or contains_forbidden_field(child)
            for key, child in value.items()
        )
    if isinstance(value, list):
        return any(contains_forbidden_field(child) for child in value)
    return False


def privacy_error(run_id, message):
    return agent_error(run_id, "intl-legal-researcher", message, code="privacy_blocked")


def research_query(ctx, args):
    run_id = args["run_id"]
    source = args["source"]
    tool = args["tool"]
    arguments = args["arguments"]
    review = args.get("privacy_review")
    if not isinstance(review, dict) or review.get("confirmed_no_client_data") is not True:
        return json.dumps(privacy_error(run_id, "Privacy review must explicitly confirm no client data."))
    if review.get("status") not in {"public", "anonymized"}:
        return json.dumps(privacy_error(run_id, "Privacy review status must be public or anonymized."))
    if review["status"] == "anonymized" and review.get("identifiers_removed") is not True:
        return json.dumps(privacy_error(run_id, "Anonymized research requires identifiers_removed: true."))
    if not isinstance(arguments, dict) or contains_forbidden_field(arguments):
        return json.dumps(privacy_error(run_id, "Client, fact, document, and free-text content fields are not allowed."))
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", tool):
        return json.dumps(privacy_error(run_id, "Invalid MCP tool name."))

    matter_id = args.get("matter_id")
    if matter_id:
        from .matter import MatterError, load_matter, matter_path
        try:
            matter = load_matter(matter_path(matter_id, ctx))
        except MatterError as error:
            return json.dumps(privacy_error(run_id, f"Matter gate failed closed: {error}"))
        if matter["intake"].get("conflict_check") == "confirmed_conflict":
            return json.dumps(agent_error(
                run_id,
                "intl-legal-researcher",
                f"Matter {matter_id} has a confirmed conflict; live retrieval is blocked for this matter.",
                code="conflict_blocked",
                suggested_next_step=(
                    "Resolve the conflict of interest before any research spend; "
                    "do not retry retrieval on this matter."
                ),
            ))

    registry_source = find_source(source)
    if registry_source is None:
        return json.dumps(agent_error(
            run_id,
            "intl-legal-researcher",
            f"Native source '{source}' is not registered.",
            code="source_unavailable",
        ))
    if not is_source_eligible(registry_source):
        return json.dumps(agent_error(
            run_id,
            "intl-legal-researcher",
            f"Native source '{source}' is not eligible for live retrieval: {lifecycle_reason(registry_source)}.",
            code="source_unavailable",
            suggested_next_step=(
                f"Complete technical verification and jurist approval for MCP source '{source}' "
                "before live retrieval; candidates are discovery metadata only."
            ),
        ))
    allowed_tools = registry_source.get("allowed_tools")
    if allowed_tools is not None and tool not in allowed_tools:
        return json.dumps(agent_error(
            run_id,
            "intl-legal-researcher",
            f"MCP tool '{tool}' is not allowed on native source '{source}'.",
            code="source_unavailable",
            suggested_next_step=(
                "Correct the source integration tool allowlist or the request arguments; "
                "do not retry the disallowed tool."
            ),
        ))

    package_root = Path(__file__).resolve().parent.parent
    configured = json.loads((package_root / "mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    if source not in configured or configured[source].get("type") != "http":
        return json.dumps(agent_error(
            run_id,
            "intl-legal-researcher",
            f"Native source '{source}' is not configured.",
            code="source_unavailable",
        ))

    decision = privacy_decision(
        f"mcp__{source}__{tool}",
        arguments,
        ctx.get_config("privacy_mode", "balanced"),
        ctx.get_config("jurisdiction_modes", {}),
    )
    if decision is not None:
        return json.dumps(privacy_error(run_id, decision["message"]))
    plugin_id = getattr(ctx, "plugin_id", "bettercallclaude-international")
    setup_guidance = (
        f"Configure mcp_servers.{source}.url and add '{source}' to "
        f"plugins.entries.{plugin_id}.mcp_allowlist, then retry."
    )
    try:
        result = ctx.call_mcp(source, tool, arguments)
    except Exception as error:
        return json.dumps(agent_error(
            run_id,
            "intl-legal-researcher",
            f"Native source '{source}' is not connected or authorized: {error}",
            code="source_unavailable",
            suggested_next_step=setup_guidance,
        ))
    if not isinstance(result, dict) or result.get("ok") is not True:
        detail = str(result.get("error", "invalid MCP envelope")) if isinstance(result, dict) else "invalid MCP envelope"
        setup_failure = re.search(
            r"permission|not allowed|authoriz|connect|connection|refused|timeout|network|tls|ssl|dns",
            detail,
            re.IGNORECASE,
        )
        authentication_failure = re.search(
            r"oauth|re-?auth|login|sign[ -]?in|approval|denied",
            detail,
            re.IGNORECASE,
        )
        validation_failure = re.search(
            r"required|missing|invalid|argument|parameter|validation|must be|expected",
            detail,
            re.IGNORECASE,
        )
        if authentication_failure:
            next_step = (
                "Follow Hermes authentication or approval guidance; "
                "do not retry until the operator completes the required action."
            )
        elif setup_failure:
            next_step = setup_guidance
        elif validation_failure:
            next_step = (
                "Review the source error and correct the tool arguments or request; "
                "do not change MCP setup unless a permission or connection failure is reported."
            )
        else:
            next_step = (
                "Review the Hermes error and follow its source-specific guidance; "
                "do not retry blindly."
            )
        return json.dumps(agent_error(
            run_id,
            "intl-legal-researcher",
            f"Native source '{source}' failed: {detail}",
            code="source_unavailable",
            suggested_next_step=next_step,
        ))
    return json.dumps({
        "success": True,
        "result": result.get("result"),
        "truncated": result.get("truncated", False),
    }, ensure_ascii=False)


def register_research_tool(ctx):
    ctx.register_tool(
        "bcc_research_query",
        toolset="bettercallclaude-international",
        schema={
            "name": "bcc_research_query",
            "description": "Query a configured native legal source only with privacy-reviewed legal concepts.",
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "source": {"type": "string"},
                    "tool": {"type": "string"},
                    "arguments": {"type": "object"},
                    "privacy_review": {"type": "object"},
                    "run_id": {"type": "string"},
                    "matter_id": {"type": "string"},
                },
                "required": ["source", "tool", "arguments", "privacy_review", "run_id"],
            },
        },
        handler=lambda args: research_query(ctx, args),
        description="Privacy-checked native MCP research without client data.",
    )
