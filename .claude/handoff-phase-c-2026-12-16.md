# Handoff — BetterCallClaude International (Hermes): nuova sessione focalizzata su Phase C

Data: 2026-12-16. Repo: `/Users/federicocesconi/Dev/bettercallclaude_hermes_agents`. `main` e `dev` allineati (`f0c7113`), tutto pushato.

## Contesto in 30 secondi

Plugin legale open-source per agenti Hermes, 15 country pack, 21 endpoint MCP packaged. Fase 3 (roadmap approvata `docs/superpowers/plans/2026-12-15-fase-3-law-firm-roadmap.md`): **Phase A (copertura) e Phase B (practice group) completate, mergiate e rilasciate** (v0.1.7 `c63de84`, v0.1.8 `9bb0f10`, checksum verificati). La nuova sessione lavora alla **Phase C — funzioni di studio** (roadmap §"Phase C", righe ~81-100).

## Phase C: cosa fare (dal piano a grandi linee, da raffinare in un piano bite-sized)

1. **C1 — Conflict check all'intake**: estendere il contratto `MatterIntake` (`docs/agent-contracts.md` §1 → `npm run generate:contracts`) con parties/adverse parties e risultato `clear|potential_conflict|confirmed_conflict`; `confirmed_conflict` blocca il deliverable nel delivery guard.
2. **C2 — Matter management**: formato file di pratica (facts, parties, sources, drafts, decisions) **solo locale** — il privacy hook non deve mai vederne il contenuto in uscita; skill/comando per aprire/continuare/chiudere una pratica.
3. **C3 — Supervisione del responsabile**: step tra gatekeeper e delivery: il deliverable richiede approvazione umana esplicita; sessioni headless fail-closed (come l'escalation privacy esistente).
4. **C4 — Golden e docs**: golden per conflitto confermato (bloccato) e per consegna supervisionata; spec §4/§11, README, CHANGELOG.

**Decisione aperta del maintainer (da chiedere all'avvio)**: dove vivono i matter file (default proposto: directory scelta dall'operatore, mai sincronizzata) e la retention.

## Come si lavora qui (regole non negoziabili)

- Flusso: lavoro su `dev` → PR `dev`→`main` → Devin → fix dei finding verificati → merge → release solo su autorizzazione esplicita, ogni volta.
- Contenuto legale nuovo: `UNREVIEWED`/`pending_jurist` finché l'utente (giurista) non approva; `BCC_RELEASE=1 npm run validate` fallisce chiuso per disegno fino alle approvazioni.
- Mai inventare endpoint/fatti/citazioni; tier solo su evidenza di retrieval. Principio UPL: il plugin è il team di agenti *di* uno studio, mai lo studio.
- Definition of done: `npm run check` verde (+ `release:check` per release), goldens, CHANGELOG. Vedi `docs/AGENTS.md` §7.
- Committare sempre `.claude/session-state.md` (un checkout sporco lo sovrascrive).

## Architettura rilevante per la Phase C

- Contratti: sezioni numerate in `docs/agent-contracts.md`; `npm run generate:contracts` rigenera `schemas/` (tutte le proprietà diventano required; enum dallo stile `"a | b | c"` senza commenti dopo il trattino, altrimenti il commento finisce nell'ultimo valore — gotcha già pagata in Phase B).
- Delivery guard: `hermes_bcc/delivery.py` — tool `bcc_delivery_guard`; ora accetta anche `practice` (lista contratti practice) e richiede coppie claim/fonte con `claim_ref` deterministico `P:<Contract>:<section>:<ordinal>`; il conflict check C1 si innesta qui (`confirmed_conflict` → delivery bloccato) e/o nel gatekeeper.
- Privacy hook: `hermes_bcc/` (pre_tool_call, fail-closed). C2 deve restare invisibile a questo hook (test dimostrativo richiesto).
- Supervisione C3: fall-closed headless = coerente con l'escalation privacy già esistente (verificata live 2026-12-13).
- Evaluator pipeline: `scripts/evaluate.mjs` valida ORA OGNI stage del fixture contro lo schema del suo contratto (esteso in Phase B) — i golden C4 devono rispettare gli schemi; i MATCH di citazione devono essere sostanziati dall'estratto nel fixture (finding Devin Phase B).
- Test che codificano fatti del registry/catalogo: quando si toccano contratti/golden, `npm run release:check` becca i conteggi (precedenti: `contracts.test.mjs`, `evaluate.test.mjs`, `test_contracts.py`, `test_mvp_catalog.py`) — aggiornare ai nuovi fatti, mai indebolire.
- Subagent dispatch dei coder fallisce a tratti (errore opaco); funzionano gli `explore` per ricerca e il pattern controller-writes. Reviewer dispatch OK.

## Riferimenti

- Roadmap Fase 3 (fonte dei task C1–C4): `docs/superpowers/plans/2026-12-15-fase-3-law-firm-roadmap.md`.
- Registro vivo del progetto: `.claude/session-state.md` (decisioni, gotcha, release IDs, note VPS/Mac).
- Spec: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md` (§4 architettura, §10 privacy, §11 guardrail); regole: `docs/AGENTS.md`.
- Esempi Phase B da imitare (skill+contratto+routing+golden): `skills/corporate-expert/SKILL.md`, `docs/agent-contracts.md` §13–16, `fixtures/practice-corporate/pipeline.json`, `tests/golden/practice-corporate.yaml`, piano `docs/superpowers/plans/2026-12-15-fase-3-phase-b-practice-groups.md`.
- Ledger SDD: `.superpowers/sdd/progress.md` (appendere la nuova milestone).

## Suggested skills

- `superpowers:using-superpowers` — verifica sempre le skill applicabili prima di agire (regola della casa).
- `claude-code-handoff:load-handoff` — a inizio sessione rileggi `.claude/session-state.md` e riconcilia.
- `superpowers:brainstorming` — prima di scrivere il piano Phase C (in particolare per la decisione matter-file e la semantica del conflict check).
- `superpowers:writing-plans` — piano bite-sized per C1–C4, come le Phase A/B.
- `superpowers:subagent-driven-development` — esecuzione task-per-task con review (pattern consolidato; fallback controller-executed se i dispatch coder falliscono).
- `superpowers:verification-before-completion` — prima di dichiarare completato.
- `superpowers:requesting-code-review` — final review a fine milestone.
- `ponytail:ponytail` — smallest complete change.
