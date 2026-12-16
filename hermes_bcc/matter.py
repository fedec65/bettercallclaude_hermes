import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path


FORM_TOKENS = {
    "ab", "ad", "ag", "aps", "as", "bv", "cia", "corp", "corporation", "doo",
    "gmbh", "inc", "incorporated", "kgaa", "lda", "llc", "ltd", "ltda", "nv",
    "ood", "oy", "plc", "pty", "sa", "sarl", "sl", "spa", "srl", "sro", "zrt",
}

FUZZY_THRESHOLD = 0.5


class MatterError(Exception):
    pass


def matter_dir():
    configured = os.environ.get("BCC_MATTER_DIR")
    if not configured:
        raise MatterError(
            "BCC_MATTER_DIR is not configured; set it to the operator's local matter directory."
        )
    path = Path(configured).expanduser()
    if not path.is_dir():
        raise MatterError(f"Matter directory {path} does not exist or is not a directory.")
    return path


def matter_path(matter_id):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", matter_id or ""):
        raise MatterError(f"Invalid matter_id {matter_id!r}.")
    return matter_dir() / f"{matter_id}.matter.json"


def new_matter(matter_id):
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "matter_id": matter_id,
        "opened_at": now,
        "status": "open",
        "intake": {
            "parties": [],
            "adverse_parties": [],
            "conflict_check": None,
            "conflict_detail": [],
        },
        "research_log": [],
        "drafts": [],
        "decisions": [],
        "supervision": [],
    }


MATTER_SECTIONS = ("matter_id", "opened_at", "status", "intake", "research_log", "drafts", "decisions", "supervision")
INTAKE_SECTIONS = ("parties", "adverse_parties", "conflict_check", "conflict_detail")


def load_matter(path):
    try:
        matter = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise MatterError(f"Matter file {path.name} is missing or corrupt: {error}.")
    if not isinstance(matter, dict) or any(section not in matter for section in MATTER_SECTIONS):
        raise MatterError(f"Matter file {path.name} is not a valid matter record.")
    if (
        not isinstance(matter["intake"], dict)
        or any(section not in matter["intake"] for section in INTAKE_SECTIONS)
        or any(not isinstance(matter[section], list) for section in ("research_log", "drafts", "decisions", "supervision"))
    ):
        raise MatterError(f"Matter file {path.name} has an invalid intake or log section.")
    return matter


def save_matter(path, matter):
    path.write_text(json.dumps(matter, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize_party_name(name):
    # Known limitation: single-letter tokens (initials like "A. Smith", "I.B.M.")
    # are dropped, so such names match on their remaining tokens only.
    decomposed = unicodedata.normalize("NFKD", name or "")
    ascii_only = "".join(char for char in decomposed if not unicodedata.combining(char))
    tokens = re.findall(r"[a-z0-9]+", ascii_only.lower())
    significant = [
        token for token in tokens
        if token not in FORM_TOKENS and (len(token) > 1 or any(char.isdigit() for char in token))
    ]
    return " ".join(significant)


def _tokens(normalized):
    return set(normalized.split())


def _similarity(left, right):
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def conflict_check(parties, adverse_parties, other_matters):
    """Deterministic cross-matter conflict check.

    confirmed_conflict: an exact normalized match where the same name appears
    on opposing sides (new intake vs an existing matter, or both sides of the
    new intake). potential_conflict: fuzzy token overlap only. No LLM involved.
    """
    detail = []
    confirmed = False
    potential = False
    new_party_norms = [(name, normalize_party_name(name)) for name in parties]
    new_adverse_norms = [(name, normalize_party_name(name)) for name in adverse_parties]

    party_set = {norm for _, norm in new_party_norms if norm}
    for name, norm in new_adverse_norms:
        if norm and norm in party_set:
            confirmed = True
            detail.append({"name": name, "matched_matter": None, "kind": "exact"})

    for other_id, other in sorted(other_matters.items()):
        intake = other.get("intake", {})
        other_parties = {normalize_party_name(name) for name in intake.get("parties", [])}
        other_adverse = {normalize_party_name(name) for name in intake.get("adverse_parties", [])}
        for name, norm in new_party_norms:
            if norm and norm in other_adverse:
                confirmed = True
                detail.append({"name": name, "matched_matter": other_id, "kind": "exact"})
        for name, norm in new_adverse_norms:
            if norm and norm in other_parties:
                confirmed = True
                detail.append({"name": name, "matched_matter": other_id, "kind": "exact"})
        others_all = {norm for norm in other_parties | other_adverse if norm}
        for name, norm in new_party_norms + new_adverse_norms:
            if not norm:
                continue
            tokens = _tokens(norm)
            for other_norm in others_all:
                if norm != other_norm and _similarity(tokens, _tokens(other_norm)) >= FUZZY_THRESHOLD:
                    potential = True
                    detail.append({"name": name, "matched_matter": other_id, "kind": "fuzzy"})

    if confirmed:
        return "confirmed_conflict", detail
    if potential:
        return "potential_conflict", detail
    return "clear", detail


def supervision_decision(matter, deliverable_ref):
    for entry in reversed(matter.get("supervision", [])):
        if entry.get("deliverable_ref") == deliverable_ref:
            return entry.get("decision")
    return None


def _matter_error(run_id, error):
    return {
        "contract": "AgentError",
        "version": "0.1",
        "run_id": run_id or "matter-store",
        "agent": "matter-manager",
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "code": "matter_unavailable",
        "message": str(error),
        "recoverable": True,
        "suggested_next_step": (
            "Correct the matter operation or configure BCC_MATTER_DIR; "
            "do not retry against a corrupt matter file."
        ),
    }


def _other_matters(current_id):
    others = {}
    for path in sorted(matter_dir().glob("*.matter.json")):
        if path.stem.removesuffix(".matter") == current_id:
            continue
        other = load_matter(path)
        others[other["matter_id"]] = other
    return others


def _record(matter, section, entry):
    if section is None:
        raise MatterError("record requires a section (intake, research_log, drafts, decisions, supervision).")
    if section == "intake":
        if not isinstance(entry, dict):
            raise MatterError("intake entry must be an object with parties/adverse_parties.")
        if "parties" in entry:
            matter["intake"]["parties"] = entry["parties"]
        if "adverse_parties" in entry:
            matter["intake"]["adverse_parties"] = entry["adverse_parties"]
        result, detail = conflict_check(
            matter["intake"]["parties"],
            matter["intake"]["adverse_parties"],
            _other_matters(matter["matter_id"]),
        )
        matter["intake"]["conflict_check"] = result
        matter["intake"]["conflict_detail"] = detail
        return
    if section in {"research_log", "drafts", "decisions"}:
        matter[section].append(entry)
        return
    if section == "supervision":
        required = {"deliverable_ref", "decision", "approved_by", "approved_at"}
        if not isinstance(entry, dict) or not required.issubset(entry):
            raise MatterError(f"supervision entry requires {sorted(required)}.")
        if entry["decision"] not in {"approved", "rejected"}:
            raise MatterError("supervision decision must be approved or rejected.")
        matter["supervision"].append(entry)
        return
    raise MatterError(f"Unknown record section {section!r}.")


def matter_store(args):
    run_id = args.get("run_id")
    operation = args.get("operation")
    matter_id = args.get("matter_id")
    try:
        if operation == "open":
            path = matter_path(matter_id)
            if path.exists():
                raise MatterError(f"Matter {matter_id} already exists.")
            matter = new_matter(matter_id)
            save_matter(path, matter)
        elif operation in {"record", "continue", "close", "read"}:
            path = matter_path(matter_id)
            matter = load_matter(path)
            if operation == "record":
                _record(matter, args.get("section"), args.get("entry"))
                save_matter(path, matter)
            elif operation == "close":
                matter["status"] = "closed"
                save_matter(path, matter)
        else:
            raise MatterError(f"Unknown operation {operation!r}.")
    except (MatterError, OSError) as error:
        return json.dumps(_matter_error(run_id, error), ensure_ascii=False)
    return json.dumps({"success": True, "matter": matter}, ensure_ascii=False)


def register_matter_store(ctx):
    ctx.register_tool(
        "bcc_matter_store",
        toolset="bettercallclaude-international",
        schema={
            "name": "bcc_matter_store",
            "description": (
                "Open, record, continue, close, or read a local matter file. "
                "Local filesystem only: this tool never makes network calls."
            ),
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "operation": {"type": "string", "enum": ["open", "record", "continue", "close", "read"]},
                    "matter_id": {"type": "string"},
                    "section": {"type": "string", "enum": ["intake", "research_log", "drafts", "decisions", "supervision"]},
                    "entry": {"type": "object"},
                    "run_id": {"type": "string"},
                },
                "required": ["operation", "matter_id"],
            },
        },
        handler=matter_store,
        description="Local-only matter management; never touches the network.",
    )
