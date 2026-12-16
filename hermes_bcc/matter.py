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


def load_matter(path):
    try:
        matter = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise MatterError(f"Matter file {path.name} is missing or corrupt: {error}.")
    if not isinstance(matter, dict) or matter.get("matter_id") is None:
        raise MatterError(f"Matter file {path.name} is not a valid matter record.")
    return matter


def save_matter(path, matter):
    path.write_text(json.dumps(matter, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize_party_name(name):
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
