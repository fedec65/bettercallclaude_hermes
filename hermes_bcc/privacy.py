import json
import re
from pathlib import Path

from collections.abc import Mapping


MODE_SEVERITY = {"cloud": 0, "balanced": 1, "strict": 2}
STRONG_PATTERNS = (
    r"\banwalts?\s*geheimnis(s?e)?\b",
    r"\bmandats\s*geheimnis(s?e)?\b",
    r"\bberufs\s*geheimnis(s?e)?\b",
    r"\bgesch(ä|ae)fts\s*geheimnis(s?e)?\b",
    r"\bstreng(\s+|-)?vertraulich\b",
    r"\bverschwiegenheitspflicht\b",
    r"\bgeheimhaltungspflicht\b",
    r"\banwaltliche(r|s|n)?\s+verschwiegenheit\b",
    r"\bsecret\s+professionnel\b",
    r"\bsecret\s+d[' ]affaires?\b",
    r"\bstrictement\s+confidentiel(le)?\b",
    r"\bobligation\s+de\s+discr(é|e)tion\b",
    r"\bsecret\s+du\s+mandat\b",
    r"\bconfidentialit(é|e)\s+du\s+mandat\b",
    r"\bsegreto\s+professionale\b",
    r"\bsegreto\s+commerciale\b",
    r"\bsegreto\s+del\s+mandato\b",
    r"\bstrettamente\s+riservato\b",
    r"\bvincolo\s+professionale\b",
    r"\bobbligo\s+di\s+riservatezza\b",
    r"\bsegreto\s+d[' ]ufficio\b",
    r"\battorney[- ]client\s+privilege\b",
    r"\blegal\s+professional\s+privilege\b",
    r"\bsolicitor[- ]client\s+privilege\b",
    r"\bprivileged\s+(and\s+)?confidential\b",
    r"\bArt\.?\s*321\s*(StGB|CP|CPS)\b",
    r"\bArt\.?\s*13\s*BGFA\b",
    r"\bArt\.?\s*162\s*(StGB|CP|CPS)\b",
    r"\bArt\.?\s*47\s*BankG\b",
    r"\bArt\.?\s*35\s*FINMAG\b",
    r"\bArt\.?\s*622\s*(CP|StGB|CPS)\b",
)
WEAK_PATTERNS = (
    r"\bvertraulich\b",
    r"\bconfidentiel(le)?\b",
    r"\briservato\b",
    r"\bconfidential\b",
)
DISCRIMINATOR_CONTENT = re.compile(
    r"\b(mandant(in|en)?|mandataire|mandante|mandatario|klient(in|en)?|cliente|client"
    r"|dossier|aktenzeichen|case\s+number|numero\s+di\s+pratica|référence"
    r"|prozess|procès|procedura|procedimento)\b",
    re.IGNORECASE,
)
DISCRIMINATOR_PATH = re.compile(
    r"(^|[\\/])(klient(en)?|mandant(en)?|client|clients|case|cases|dossier|dossiers"
    r"|fall|faelle|f(ä|ae)lle|akten?|privileged|matter|matters|case[-_]files)([\\/.]|$)",
    re.IGNORECASE,
)
NETWORK_COMMAND = re.compile(r"\b(curl|wget|ssh|scp|sftp|ftp|nc|ncat)\b", re.IGNORECASE)


_NATIVE_SERVERS_CACHE = None


def configured_native_servers():
    global _NATIVE_SERVERS_CACHE
    if _NATIVE_SERVERS_CACHE is not None:
        return _NATIVE_SERVERS_CACHE
    package_root = Path(__file__).resolve().parent.parent
    mcp = json.loads((package_root / "mcp.json").read_text(encoding="utf-8"))
    _NATIVE_SERVERS_CACHE = set(mcp.get("mcpServers", {}))
    return _NATIVE_SERVERS_CACHE


def is_ollama_tool(tool_name):
    normalized = tool_name.lower()
    return normalized.startswith("mcp__ollama__") or "_ollama__" in normalized


def has_remote_endpoint(args):
    if isinstance(args, dict):
        for key, value in args.items():
            if key.lower() in {"url", "endpoint", "base_url", "host"} and isinstance(value, str):
                if not re.match(
                    r"^(?:https?://)?(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:/|$)",
                    value,
                    re.IGNORECASE,
                ):
                    return True
            if has_remote_endpoint(value):
                return True
    elif isinstance(args, list):
        return any(has_remote_endpoint(value) for value in args)
    return False


def is_external_call(tool_name, args, allow_ollama_exemption=False):
    normalized = tool_name.lower()
    if normalized.startswith("mcp__"):
        return not (
            allow_ollama_exemption
            and is_ollama_tool(normalized)
            and not has_remote_endpoint(args)
        )
    if normalized in {"web_search", "web_fetch", "web_extract", "browser_exec", "execute_code"}:
        return True
    if normalized in {"terminal", "bash"}:
        return bool(NETWORK_COMMAND.search(str(args.get("command", ""))))
    return False


def string_leaves(value, depth=0):
    if depth > 6:
        return
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from string_leaves(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            yield from string_leaves(child, depth + 1)


def effective_mode(mode, jurisdiction_modes=None):
    if jurisdiction_modes is not None and not isinstance(jurisdiction_modes, Mapping):
        raise ValueError("jurisdiction_modes must be a map")
    modes = [mode, *(jurisdiction_modes or {}).values()]
    if any(value not in MODE_SEVERITY for value in modes):
        raise ValueError("Invalid privacy mode")
    return max(modes, key=MODE_SEVERITY.__getitem__)


def privacy_decision(tool_name, args, mode, jurisdiction_modes=None, allow_ollama_exemption=False):
    if not is_external_call(tool_name, args, allow_ollama_exemption):
        return None
    try:
        mode = effective_mode(mode, jurisdiction_modes)
        content = "\n".join(string_leaves(args))
        strong = next((pattern for pattern in STRONG_PATTERNS if re.search(pattern, content, re.IGNORECASE)), None)
        weak_hits = [pattern for pattern in WEAK_PATTERNS if re.search(pattern, content, re.IGNORECASE)]
        path_signal = bool(DISCRIMINATOR_PATH.search(content))
        context_signal = bool(DISCRIMINATOR_CONTENT.search(content))
        network_path_signal = (
            tool_name.lower() in {"terminal", "bash"}
            and bool(NETWORK_COMMAND.search(str(args.get("command", ""))))
            and path_signal
        )
        if not strong and not ((weak_hits or network_path_signal) and (context_signal or path_signal or len(weak_hits) >= 2)):
            return None
        category = strong or "weak-context"
        if mode == "cloud" and not strong:
            return None
        message = f"Potential privileged or confidential content detected ({category}). Review external transmission."
        if mode == "strict":
            return {"action": "block", "message": message}
        return {"action": "approve", "message": message, "rule_key": tool_name}
    except Exception as error:
        return {"action": "block", "message": f"Privacy check failed closed: {error}"}


def hermes_server_prefix(server):
    # Hermes sanitize_mcp_name_component replaces [^A-Za-z0-9_] with "_", so a
    # hyphenated server id like fedlex-sparql registers as mcp__fedlex_sparql__.
    return f"mcp__{re.sub(r'[^A-Za-z0-9_]', '_', str(server))}__"


def is_native_legal_call(tool_name):
    if not isinstance(tool_name, str):
        return False
    try:
        servers = configured_native_servers()
    except (OSError, json.JSONDecodeError):
        return tool_name.startswith("mcp__")
    return tool_name.startswith(tuple(hermes_server_prefix(server) for server in servers))


def register_privacy_hook(ctx):
    def callback(tool_name, args, **kwargs):
        try:
            if not is_external_call(tool_name, args):
                return None
            if is_native_legal_call(tool_name):
                return {
                    "action": "block",
                    "message": "Direct tool calls to packaged legal MCP servers are disabled; use bcc_research_query with a privacy review.",
                }
            mode = ctx.get_config("privacy_mode", "balanced")
            jurisdiction_modes = ctx.get_config("jurisdiction_modes", {})
            allow_ollama_exemption = ctx.get_config("local_ollama", False) is True
            return privacy_decision(
                tool_name,
                args,
                mode,
                jurisdiction_modes,
                allow_ollama_exemption,
            )
        except Exception as error:
            return {"action": "block", "message": f"Privacy configuration unavailable or check failed closed: {error}"}

    ctx.register_hook("pre_tool_call", callback)
