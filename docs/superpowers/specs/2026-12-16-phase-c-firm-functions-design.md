# Design — Phase C: firm functions (conflict check, matter management, supervision)

Data: 2026-12-16. Stato: APPROVED dal maintainer (decisioni A su C1–C3, formato matter file, simulazione approvazione via entry pre-esistente, no UNREVIEWED perché contenuto non legale).

Fonte: roadmap `docs/superpowers/plans/2026-12-15-fase-3-law-firm-roadmap.md` §Phase C (righe 81–100). Predecessori: Phase A (v0.1.7), Phase B (v0.1.8).

## Obiettivo

Le tre funzioni che ogni studio reale ha e il plugin non ha:

- **C1 — Conflict check a intake**: il contratto `MatterIntake` (`docs/agent-contracts.md` §1) porta `parties[]` e `adverse_parties[]`; risultato `clear|potential_conflict|confirmed_conflict`; `confirmed_conflict` blocca research e delivery.
- **C2 — Matter management**: matter file locali (solo FS, mai rete), tool nativo + slash command.
- **C3 — Supervisione del responsabile**: gate tra gatekeeper e delivery per i deliverable practice; fail-closed headless.
- **C4 — Golden e docs**: golden blocked-conflict e supervised-delivery; spec §4/§11, README, CHANGELOG.

## 1. Componenti

```text
MatterIntake (contratto §1 esteso)
    └─ parties[], adverse_parties[] → conflict_check: clear|potential_conflict|confirmed_conflict

bcc_matter_store (NUOVO tool nativo, 4° tool del plugin)
    └─ open | record | continue | close | read — solo FS locale, zero rete, zero MCP interni

bcc_research_query (ESISTENTE, + gate)
    └─ rifiuta se il matter ha confirmed_conflict (fail-closed)

bcc_delivery_guard (ESISTENTE, + 2 gate)
    ├─ bloccato se confirmed_conflict
    └─ pratica: richiede supervision_approval per quel deliverable

/bcc:matter + /bcc:supervise (NUOVI slash command, solo TUI interattiva)
```

File toccati: `docs/agent-contracts.md` §1 (regenerate `schemas/`), `hermes_bcc/matter.py` (nuovo: tool + matching), `hermes_bcc/research.py` (gate), `hermes_bcc/delivery.py` (2 gate), `hermes_bcc/commands.py` (slash), `hermes_bcc/registration.py` (se il routing d'intake vive qui). `hermes_bcc/privacy.py` **non si tocca**: il test dimostra che il matter content non gli arriva mai.

## 2. Matter file (formato)

Un file JSON per pratica in `<operator-dir>/<matter-id>.matter.json`. La directory arriva da env `BCC_MATTER_DIR` o config operatore; **mai** default dentro il repo, mai sincronizzata.

```json
{
  "matter_id": "…",
  "opened_at": "…",
  "status": "open | closed",
  "intake": {
    "parties": ["…"],
    "adverse_parties": ["…"],
    "conflict_check": "clear | potential_conflict | confirmed_conflict",
    "conflict_detail": [{ "name": "…", "matched_matter": "…", "kind": "exact | fuzzy" }]
  },
  "research_log": [{ "tool": "…", "at": "…", "query_ref": "…" }],
  "drafts": ["…"],
  "decisions": ["…"],
  "supervision": [{ "deliverable_ref": "…", "approved_by": "…", "approved_at": "…", "decision": "approved | rejected" }]
}
```

Niente contenuto testuale lungo: solo riferimenti strutturati, così nulla di sensibile può transitare verso tool esterni.

Retention (decisione A): nessuna cancellazione automatica. `close` = archiviazione (`status: closed`); cancellazione solo manuale esplicita.

## 3. C1 — Conflict check

1. Intake registra `parties[]` / `adverse_parties[]` (required per convenzione generate:contracts).
2. `bcc_matter_store record` normalizza i nomi (case, punteggiatura, suffix di forma societaria Ltd/GmbH/S.r.l./Inc, acronimi) e confronta con **tutte** le pratiche del store (aperte + chiuse, no scadenza).
3. Match esatto normalizzato di una parte del nuovo intake contro una `adverse_parties` di una pratica esistente (o viceversa) → `confirmed_conflict`, persistito con `conflict_detail`.
4. Match fuzzy/parziale (similarità nome, gruppo dichiarato, ambiguità) → `potential_conflict`.
5. Nessun match → `clear`.
6. Zero LLM nel matching: regole deterministiche, testabili in golden.
7. Enforcement doppia: `bcc_research_query` rifiuta su `confirmed_conflict` (fail-closed, prima della spesa di research); delivery guard blocca a valle con messaggio chiaro.

## 4. C2 — Matter management

- `/bcc:matter open|record|continue|close <id>` (umano, TUI) → wrapper sullo stesso codice del tool.
- `bcc_matter_store` (agente): operazioni identiche, esercitabili nei goldens via pipeline fixture.
- Privacy proof: test/golden che chiama `bcc_matter_store.record` con contenuto sensibile e verifica che `privacy.pre_tool_call` non venga mai invocato con quel contenuto e che nessun altro tool lo riceva in input. Il tool ha zero capacità di rete per costruzione.

## 5. C3 — Supervisione del responsabile

Perimetro: solo deliverable practice (CorporateAnalysis, LitigationAssessment, DataProtectionAssessment, EmploymentAnalysis). Lookup/routing restano fuori.

1. Delivery guard, su deliverable practice, controlla il matter: esiste entry `supervision` con `deliverable_ref` corrispondente e `decision: approved`?
2. Sì → passa. No → fail closed: "richiede approvazione del responsabile via /bcc:supervise". `rejected` → bloccato.
3. Headless: `/bcc:supervise` esiste solo in TUI → nessuna approvazione possibile → consegna bloccata per costruzione (coerente con escalation privacy).
4. Golden: l'approvazione è simulata come entry **pre-esistente** nel matter file del fixture (l'umano ha già approvato prima del run); il comando slash non è esercitabile headless.

## 6. C4 — Golden e docs

- **Golden 1** (`tests/golden/phase-c-conflict.yaml`): pipeline su matter con `confirmed_conflict` — research rifiutata, delivery bloccato; il report evaluator mostra il blocco.
- **Golden 2** (`tests/golden/phase-c-supervision.yaml`): pipeline pratica — senza entry di approvazione bloccato; con entry `approved` pre-esistente passa.
- Entrambi validano contro gli schemi (evaluator Phase B valida ogni stage); eventuali MATCH di citazione sostanziati da estratti nel fixture.
- Docs: spec §4 (architettura) e §11 (guardrail), README, CHANGELOG. Contenuto meccanico non legale → nessuna marcatura UNREVIEWED.

## 7. Error handling

- `BCC_MATTER_DIR` non configurata/non raggiungibile → `bcc_matter_store` fallisce chiuso con errore operativo esplicito (mai silenzioso).
- Matter file corrotto/malformato → refuse, mai best-effort parse.
- Conteggi nei test che codificano fatti di registry/catalogo (tools 3→4, skill/command counts) aggiornati ai nuovi fatti — mai indeboliti.

## 8. Non-goal (YAGNI)

- Nessun billing, nessuna retention automatica, nessun sync, nessun database (file JSON bastano), nessuna UI web, nessun matching giuridico o LLM-based, nessun gate di supervisione sui non-practice.
