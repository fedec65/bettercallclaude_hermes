import json
import os
import re
import tempfile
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


def _profile_data_dir(ctx):
    if ctx is not None:
        try:
            data_dir = ctx.state.data_dir
        except Exception:
            data_dir = None
        if data_dir is not None:
            return Path(data_dir)
    home = os.environ.get("HERMES_HOME") or str(Path.home() / ".hermes")
    return Path(home).expanduser() / "plugin-data" / "bettercallclaude-international"


def matter_dir(ctx=None):
    configured = os.environ.get("BCC_MATTER_DIR")
    if configured and configured.strip():
        path = Path(configured).expanduser()
        if not path.is_dir():
            raise MatterError(f"Matter directory {path} does not exist or is not a directory.")
        return path
    path = _profile_data_dir(ctx) / "matters"
    try:
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
    except OSError as error:
        raise MatterError(f"Profile matter directory {path} is unavailable: {error}.") from error
    return path


def matter_path(matter_id, ctx=None):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", matter_id or ""):
        raise MatterError(f"Invalid matter_id {matter_id!r}.")
    return matter_dir(ctx) / f"{matter_id}.matter.json"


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
    # Unique staging file per save: a fixed name would let two sessions
    # overwrite each other's staged data. Last writer still wins on the live
    # file; serialize matter edits per matter across sessions.
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f"{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(matter, ensure_ascii=False, indent=2) + "\n")
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise


def _fold_name(name):
    # NFC unites canonically equivalent inputs; NFKD then separates accents
    # from their base letters. Combining marks attached to a Latin base letter
    # are folded away (covers every precomposed accented letter, e.g.
    # Vietnamese "ễ"), while marks on non-Latin bases (Indic vowel signs,
    # Arabic harakat) stay attached to their letters. "đ" has no decomposition
    # and is folded explicitly.
    decomposed = unicodedata.normalize("NFKD", unicodedata.normalize("NFC", name or "").casefold())
    kept = []
    for char in decomposed:
        if (
            unicodedata.combining(char)
            and kept
            and unicodedata.category(kept[-1])[0] == "L"
            and ord(kept[-1]) < 0x0250
        ):
            continue
        kept.append(char)
    return unicodedata.normalize("NFC", "".join(kept)).translate({"đ": "d"})


def _name_tokens(text):
    # Split on punctuation and whitespace, keeping letters, marks (Indic vowel
    # signs, virama) and digits attached to their base characters.
    tokens = []
    current = []
    for char in text:
        if unicodedata.category(char)[0] in {"L", "M", "N"}:
            current.append(char)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tokens


def normalize_party_name(name):
    # Known limitation: single-letter tokens (initials like "A. Smith", "I.B.M.")
    # are dropped, so such names match on their remaining tokens only.
    tokens = _name_tokens(_fold_name(name))
    significant = [
        token for token in tokens
        if token not in FORM_TOKENS and (len(token) > 1 or any(char.isdigit() for char in token))
    ]
    return " ".join(significant)


def conservative_party_key(name):
    # Key for exact confirmed-conflict matching: legal forms are stripped only
    # at the end of the name, so a leading token that merely looks like a form
    # (e.g. the initials "SA" in "SA Finance") still blocks an exact match from
    # being promoted to confirmed without review.
    tokens = _name_tokens(_fold_name(name))
    while tokens and tokens[-1] in FORM_TOKENS:
        tokens.pop()
    significant = [
        token for token in tokens
        if len(token) > 1 or any(char.isdigit() for char in token)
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

    confirmed_conflict: an exact match of conservative keys (legal forms
    stripped only in suffix position) where the same name appears on opposing
    sides (new intake vs an existing matter, or both sides of the new intake).
    potential_conflict: fuzzy token overlap, or names whose aggressive
    normalization (forms stripped anywhere) matches while their conservative
    keys differ, e.g. leading form-like initials. No LLM involved.
    """
    detail = []
    confirmed = False
    potential = False
    new_parties = [
        (name, conservative_party_key(name), normalize_party_name(name))
        for name in parties
    ]
    new_adverse = [
        (name, conservative_party_key(name), normalize_party_name(name))
        for name in adverse_parties
    ]
    party_keys = {key for _, key, _ in new_parties if key}
    adverse_keys = {key for _, key, _ in new_adverse if key}

    def flag_loose_matches(left, right, matched_matter):
        # Equal aggressive normalization with different conservative keys is
        # the ambiguous case (e.g. "SA Finance" vs "Finance Ltd") that must go
        # to attorney review instead of passing as clear. Right-side entries
        # are (key, norm) pairs; left-side entries are (name, key, norm).
        nonlocal potential
        for name, key, norm in left:
            if not norm:
                continue
            for other in right:
                other_key, other_norm = other[-2], other[-1]
                if other_norm and norm == other_norm and key != other_key:
                    potential = True
                    detail.append({"name": name, "matched_matter": matched_matter, "kind": "fuzzy"})

    if party_keys & adverse_keys:
        confirmed = True
        for name, key, _ in new_parties:
            if key and key in party_keys & adverse_keys:
                detail.append({"name": name, "matched_matter": None, "kind": "exact"})
    flag_loose_matches(new_parties, new_adverse, None)

    for other_id, other in sorted(other_matters.items()):
        intake = other.get("intake", {})
        other_parties = [
            (conservative_party_key(name), normalize_party_name(name))
            for name in intake.get("parties", [])
        ]
        other_adverse = [
            (conservative_party_key(name), normalize_party_name(name))
            for name in intake.get("adverse_parties", [])
        ]
        other_party_keys = {key for key, _ in other_parties if key}
        other_adverse_keys = {key for key, _ in other_adverse if key}
        shared = (party_keys & other_adverse_keys) | (adverse_keys & other_party_keys)
        if shared:
            confirmed = True
            for name, key, _ in new_parties + new_adverse:
                if key and key in shared:
                    detail.append({"name": name, "matched_matter": other_id, "kind": "exact"})
        for name, key, norm in new_parties:
            flag_loose_matches([(name, key, norm)], other_adverse, other_id)
        for name, key, norm in new_adverse:
            flag_loose_matches([(name, key, norm)], other_parties, other_id)
        others_all = {norm for _, norm in other_parties + other_adverse if norm}
        for name, _, norm in new_parties + new_adverse:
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


def matter_summary(matter):
    # Returned to the agent (and so to the model provider) like any tool
    # output: no party names, no entry contents. Conflicts name the matched
    # matter and kind only; the party names stay in the local file.
    conflicts = list(dict.fromkeys(
        (item.get("matched_matter"), item.get("kind"))
        for item in matter["intake"]["conflict_detail"]
    ))
    return {
        "matter_id": matter["matter_id"],
        "status": matter["status"],
        "conflict_check": matter["intake"]["conflict_check"],
        "conflicts": [
            {"matched_matter": matched_matter, "kind": kind}
            for matched_matter, kind in conflicts
        ],
        "entries": {
            section: len(matter[section])
            for section in ("research_log", "drafts", "decisions", "supervision")
        },
    }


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
            "Correct the matter operation or check the profile matter directory "
            "or BCC_MATTER_DIR override; do not retry against a corrupt matter file."
        ),
    }


def _other_matters(current_id, ctx=None):
    others = {}
    for path in sorted(matter_dir(ctx).glob("*.matter.json")):
        if path.stem.removesuffix(".matter") == current_id:
            continue
        other = load_matter(path)
        others[other["matter_id"]] = other
    return others


def attorney_allowlist(ctx=None):
    shared = os.environ.get("BCC_ATTORNEYS", "")
    if shared.strip():
        items = shared.split(",")
    else:
        raw = []
        if ctx is not None and hasattr(ctx, "get_config"):
            try:
                raw = ctx.get_config("reviewers", [])
            except Exception as error:
                raise MatterError(f"Cannot read profile reviewers configuration: {error}.") from error
        if isinstance(raw, str):
            items = raw.split(",")
        elif isinstance(raw, (list, tuple)):
            items = raw
        else:
            raise MatterError("The profile reviewers setting must be a list of attorney ids.")
    attorneys = set()
    for item in items:
        if not isinstance(item, str):
            raise MatterError("Reviewer allowlist entries must be strings.")
        if item.strip():
            attorneys.add(item.strip())
    return attorneys


def _record(matter, section, entry, ctx=None):
    if section is None:
        raise MatterError("record requires a section (intake, research_log, drafts, decisions, supervision).")
    if section == "intake":
        if not isinstance(entry, dict):
            raise MatterError("intake entry must be an object with parties/adverse_parties.")
        for side in ("parties", "adverse_parties"):
            if side not in entry:
                continue
            if not isinstance(entry[side], list):
                raise MatterError(f"intake {side} must be a list of names.")
            existing = matter["intake"][side]
            known = {name.casefold() for name in existing}
            for name in entry[side]:
                if not isinstance(name, str) or not name.strip():
                    raise MatterError(f"intake {side} entries must be non-empty strings.")
                if name.casefold() not in known:
                    existing.append(name)
                    known.add(name.casefold())
        result, detail = conflict_check(
            matter["intake"]["parties"],
            matter["intake"]["adverse_parties"],
            _other_matters(matter["matter_id"], ctx),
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
        attorneys = attorney_allowlist(ctx)
        if not attorneys:
            raise MatterError(
                "Supervision recording is disabled: configure reviewers in the profile-local "
                "plugin setting settings.reviewers, or set BCC_ATTORNEYS for an explicitly "
                "shared allowlist."
            )
        if entry["approved_by"] not in attorneys:
            raise MatterError(
                f"Attorney {entry['approved_by']!r} is not in the configured reviewer allowlist."
            )
        matter["supervision"].append(entry)
        return
    raise MatterError(f"Unknown record section {section!r}.")


def matter_store(args, ctx=None):
    run_id = args.get("run_id")
    operation = args.get("operation")
    matter_id = args.get("matter_id")
    try:
        if operation == "open":
            path = matter_path(matter_id, ctx)
            if path.exists():
                raise MatterError(f"Matter {matter_id} already exists.")
            matter = new_matter(matter_id)
            save_matter(path, matter)
        elif operation in {"record", "continue", "close", "read"}:
            path = matter_path(matter_id, ctx)
            matter = load_matter(path)
            if operation == "record":
                _record(matter, args.get("section"), args.get("entry"), ctx)
                save_matter(path, matter)
            elif operation == "close":
                matter["status"] = "closed"
                save_matter(path, matter)
        else:
            raise MatterError(f"Unknown operation {operation!r}.")
    except (MatterError, OSError) as error:
        return json.dumps(_matter_error(run_id, error), ensure_ascii=False)
    return json.dumps({"success": True, "matter": matter_summary(matter)}, ensure_ascii=False)


def register_matter_store(ctx):
    ctx.register_tool(
        "bcc_matter_store",
        toolset="bettercallclaude-international",
        schema={
            "name": "bcc_matter_store",
            "description": (
                "Open, record, continue, close, or read a local matter file. "
                "Makes no network calls; returns only a state summary (id, status, "
                "conflict result, entry counts), which reaches the model like any tool output."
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
        handler=lambda args: matter_store(args, ctx=ctx),
        description="Local matter file management; returns a state summary without party names or entry contents.",
    )
