# BCC-SPEC-INTL-001 — BetterCallClaude International

| Campo | Valore |
|---|---|
| Documento | Specifiche di prodotto |
| Prodotto | BetterCallClaude International (`bettercallclaude-international`) |
| Versione documento | 0.1 — bozza |
| Data | 2026-12-06 |
| Autore | Federico Cesconi — BetterCallClaude Associazione |
| Stato | Draft per revisione |
| Riferimenti | Whiteboard "BetterCallClaude International — architecture"; edizioni Svizzera (v4.7.0), Italia (v1.0.8), España |

---

## 1. Visione

Un plugin che mette a disposizione di avvocati, giuristi d'impresa e compliance officer un **team internazionale di agenti legali**, capace di lavorare su qualunque giurisdizione: **una sola squadra di agenti, ogni giurisdizione, con dichiarazione onesta di quanto sono coperte le fonti**.

**Principio di posizionamento (UPL):** il plugin è il team di agenti *di* uno studio legale, non lo studio. Non esercita la professione forense: ogni deliverable è supervisionato e sottoscritto da un avvocato abilitato nella giurisdizione pertinente. Tutti i prompt, i guardrail e le risposte devono riflettere questo principio.

A differenza delle edizioni nazionali, l'edizione International non replica un set di agenti per ogni Paese. Combina:

1. un livello di **routing** che individua i sistemi giuridici coinvolti;
2. esperti per **famiglia giuridica**;
3. **specialisti funzionali** riusati dalle edizioni esistenti;
4. **country pack** caricati on demand;
5. **fonti primarie via MCP**, con Lawstronaut come fonte principale multi-giurisdizione.

## 2. Obiettivi e non-obiettivi

### 2.1 Obiettivi

- O1 — Rispondere a questioni giuridiche che coinvolgono una o più giurisdizioni, indicando sempre il livello di copertura delle fonti.
- O2 — Gestire nativamente le questioni **transfrontaliere**: legge applicabile, foro competente, riconoscimento ed esecuzione.
- O3 — Fondare ogni affermazione su fonti primarie recuperate e verificate (nessuna citazione non verificata nel deliverable).
- O4 — Riutilizzare al massimo le edizioni CH / IT / ES come country pack "deep".
- O5 — Essere portabile: Claude (plugin marketplace) come target primario; plugin Hermes nativo, formato Agent Plugins v1 e versione web BCC come target secondari.

### 2.2 Non-obiettivi

- Sostituire il parere di un avvocato abilitato nella giurisdizione interessata.
- Copertura "deep" di tutte le 130+ giurisdizioni nella prima release.
- Deposito atti, gestione pratiche, fatturazione.
- Ricerca semantica full-text proprietaria (si usano le capacità delle fonti MCP).

## 3. Utenti e casi d'uso

### 3.1 Utenti target

| Persona | Bisogno principale |
|---|---|
| Avvocato d'affari in studio medio (CH/IT/ES) | Questioni con controparti o asset esteri |
| Giurista d'impresa di gruppo multinazionale | Contratti e compliance in più Paesi |
| Compliance officer | Monitoraggio normativo multi-giurisdizione, sanzioni |
| Studente / docente (learn.bettercallclaude.ch) | Diritto comparato e formazione |

### 3.2 Casi d'uso principali

| ID | Caso d'uso | Esempio |
|---|---|---|
| UC1 | Ricerca su giurisdizione singola estera | "Termini di prescrizione per vizi della cosa venduta in Germania" |
| UC2 | Questione transfrontaliera | "Contratto di distribuzione tra società svizzera e distributore francese, nessuna scelta di legge: quale legge si applica e dove si fa causa?" |
| UC3 | Diritto comparato | "Confronta la responsabilità degli amministratori in UK, DE, US-Delaware" |
| UC4 | Redazione contratto internazionale | Contratto con clausola di legge applicabile e arbitrato |
| UC5 | Stress-test avversariale | Advocate / adversary / judicial analyst su posizione multi-giurisdizione |
| UC6 | Regulatory watch | Horizon scan settimanale su AI Act e normative nazionali di attuazione |
| UC7 | Verifica citazioni | Validazione di un memo con fonti di più Paesi |
| UC8 | Enforcement | "Posso eseguire in Svizzera una sentenza inglese / un lodo ICC?" |

## 4. Architettura

### 4.1 Vista d'insieme

```mermaid
flowchart TD
    U[Utente] --> O[International orchestrator]
    O --> R[Jurisdiction resolver]
    R -->|sistemi coinvolti + tier| F[Esperti per famiglia giuridica]
    R --> C[Conflict-of-laws / PIL]
    F --> S[Specialisti funzionali]
    C --> S
    S --> G[Local-counsel gatekeeper]
    G --> V[citation-content-verify]
    V --> OUT[Deliverable con coverage tier]
    R -.carica.-> P[(Country pack)]
    S -.interroga.-> M[(MCP: Lawstronaut, CourtListener, openlaw, server BCC...)]
```

### 4.2 Livelli

| Livello | Componenti | Responsabilità |
|---|---|---|
| Routing | Orchestrator, Jurisdiction resolver | Classificazione intento, individuazione giurisdizioni, assegnazione tier, piano di esecuzione |
| Famiglie giuridiche | Common law, Civil law, Sistemi misti, Sistemi di influenza islamica, UE / sovranazionale, Diritto internazionale pubblico e arbitrato | Metodo di ragionamento, gerarchia delle fonti, interpretazione tipica della famiglia |
| Specialisti (riusati) | Researcher, Citation verifier, Drafter, Translator, Compliance, Advocate · Adversary · Judicial analyst | Esecuzione funzionale |
| Nuovi agenti | Conflict-of-laws / PIL, Local-counsel gatekeeper | Questioni transfrontaliere; limite di competenza |
| Conoscenza | Country pack (skill) | Dati specifici per Paese caricati on demand |
| Fonti | Server MCP | Recupero fonti primarie |

### 4.3 Bridge dei contratti Hermes

In M9.3 il tool nativo `bcc_delegate_contract` carica gli schemi generati in `schemas/`, risolve il parent attivo e invoca l'API Python pubblica `delegate_task` in modo sincrono con `output_schema`. Lo schema ammette il risultato richiesto oppure `AgentError`, preservando codice e recupero originali. La risposta delegata contiene solo JSON grezzo; gli output diretti non delegati mantengono il blocco `bcc-contract`. Le skill `intl-orchestrator` e `jurisdiction-resolver` coprono intake e routing, con tier atteso C quando non esistono pack o fonti. Il pacchetto Agent Plugins v1 omette l'orchestratore nativo e usa un percorso diretto ridotto, senza delega o enforcement schema. Il resolver viene selezionato tramite il qualified name pubblicato da `skills_list()` per lo stesso pacchetto; le domande bloccanti vengono poste nella sessione corrente prima di emettere il contratto. Ricerca legale, verifica delle citazioni e deliverable finale restano fuori da M9.3.

### 4.4 Vertical slice UC2 su fixture

M9.4 esegue il flusso UC2 nativo da intake a Deliverable usando esclusivamente fixture registrate da [Fedlex LDIP](https://www.fedlex.admin.ch/eli/cc/1988/1776_1776_1776/it), [Roma I su EUR-Lex](https://eur-lex.europa.eu/eli/reg/2008/593/oj/eng) e [Lugano su EUR-Lex](https://eur-lex.europa.eu/eli/convention/2007/712/oj). Il fixture si trova in `fixtures/uc2/pipeline.json`; `npm run eval -- --case uc2` verifica contratti, tier e gate. La copertura è B perché mancano giurisprudenza e pack procedurali completi. Il golden `tests/golden/uc2.yaml` è `approved`: l'approvazione giuridica è stata riportata dall'utente il 2026-12-06 senza registrare l'identità del revisore. Il pacchetto portatile resta routing-only.

### 4.5 Funzioni di studio (Phase C)

Le funzioni di studio vivono solo nell'adapter nativo. Il tool `bcc_matter_store` opera su file di pratica locali nella cartella `matters` della plugin-data directory del profilo attivo (mai sincronizzata, zero chiamate di rete), oppure in `BCC_MATTER_DIR` come override condiviso esplicito scelto dall'operatore. Il conflict check a intake è deterministico (`clear | potential_conflict | confirmed_conflict`, matching locale dei nomi, nessun LLM) e il risultato persiste nel file di pratica. Un gate di supervisione del responsabile si colloca tra gatekeeper e delivery per i deliverable practice: l'approvazione viene registrata nel file di pratica tramite il comando `/intl-supervise`; l'allowlist dei revisori è la setting di profilo `settings.reviewers` (oppure `BCC_ATTORNEYS` come override condiviso esplicito) e senza allowlist non vuota la registrazione fallisce chiuso — il gate verifica l'id registrato, non chi lo ha fornito, quindi la supervisione resta una procedura da operatore presente. Il pacchetto Agent Plugins v1 non fornisce nessuna di queste funzioni.

## 5. Agenti

| Agente | Tipo | Input | Output | Note |
|---|---|---|---|---|
| `intl-orchestrator` | Nuovo | Richiesta utente | Piano di esecuzione, dispatch | Unico punto di ingresso; esegue i passaggi multi-agente a livello di sessione principale |
| `jurisdiction-resolver` | Nuovo | Fatti, parti, luoghi, contratti | Elenco giurisdizioni + ruolo (legge applicabile / foro / esecuzione) + coverage tier | Chiede chiarimenti se mancano elementi di collegamento |
| `common-law-expert` | Nuovo | Questione + pack | Analisi per precedenti, stare decisis | UK, US, CA, AU, IN, SG, HK… |
| `civil-law-expert` | Nuovo | Questione + pack | Analisi per codice, dottrina, giurisprudenza | DE, FR, IT, ES, CH, AT, BR, JP… |
| `mixed-systems-expert` | Nuovo | Questione + pack | Analisi sistemi misti | Scozia, Québec, Sudafrica, Louisiana, Israele |
| `islamic-law-influenced-expert` | Nuovo | Questione + pack | Analisi con fonti statali e sharia ove rilevante | Paesi del Golfo, Egitto, Malesia; distinzione netta tra diritto statale e principi religiosi |
| `eu-supranational-expert` | Nuovo | Questione | Diritto UE primario/derivato, CGUE, CEDU | Generalizza `eur-lex-ita` / `eu-law-esp` |
| `public-intl-arbitration-expert` | Nuovo | Questione | Trattati, ICJ, arbitrato commerciale e di investimento | ICSID, UNCITRAL, CAS |
| `conflict-of-laws-agent` | **Nuovo — chiave** | Fatti transfrontalieri | Legge applicabile, foro, riconoscimento/esecuzione | Roma I/II, Bruxelles I bis, Lugano, Convenzioni dell'Aja, Convenzione di New York, LDIP |
| `corporate-expert` | Nuovo (Phase B) | Questione societaria + output pipeline | `CorporateAnalysis` | Forme, governance, transazioni da fonti recuperate; Do NOT use per: fiscalità, circolazione di titoli, consulenza d'investimento |
| `litigation-expert` | Nuovo (Phase B) | Questione contenziosa + output pipeline | `LitigationAssessment` | Claims, difese, procedura, prove; Do NOT use per: previsioni di esito, decisioni di deposito atto, sostituzione del counsel locale |
| `data-protection-expert` | Nuovo (Phase B) | Questione privacy/dati + output pipeline | `DataProtectionAssessment` | Regole UE e nazionali tenute separate; Do NOT use per: misure tecniche non giuridiche, valutazioni di sicurezza IT |
| `employment-expert` | Nuovo (Phase B) | Questione lavoro + output pipeline | `EmploymentAnalysis` | Oltre i principi generali il flag "consultare avvocato locale" è obbligatorio; Do NOT use per: contenzioso individuale strategico, sostituzione del counsel locale |
| `local-counsel-gatekeeper` | **Nuovo — chiave** | Bozza di risposta + tier | Segnalazioni "consultare avvocato locale" | Blocca affermazioni non supportate da fonti nel tier C |
| `intl-legal-researcher` | Riusato | Query | Memo di ricerca con fonti | Usa Lawstronaut + fonti per Paese |
| `intl-citation-specialist` | Riusato | Citazioni | Citazioni formattate per Paese | Formati dal country pack |
| `intl-legal-drafter` | Riusato | Piano + ricerca | Contratti, pareri, memo | Libreria di quattro template (memo, parere, scheletro NDA, clausola legge applicabile), solo struttura: i documenti citano le fonti inline come `{{source:<id>}}` e dichiarano i placeholder rimanenti in `Deliverable.open_placeholders` |
| `legal-translator` | Riusato | Testo | Traduzione giuridica | Termdat / IATE ove disponibili |
| `compliance-officer` | Riusato | Questione regolamentare | Gap analysis | Sanzioni via OpenSanctions |
| `advocate` / `adversary` / `judicial-analyst` | Riusati | Posizione | Analisi avversariale con probabilità | Struttura del ragionamento adattata alla famiglia giuridica |
| `intl-summarizer` | Riusato | Output pipeline | Sintesi deduplicata | `--short / --medium / --long` |

## 6. Comandi e skill

| Comando | Funzione |
|---|---|
| `/intl:legal` | Ingresso principale: classifica, risolve giurisdizioni, instrada |
| `/intl:jurisdiction` | Solo analisi delle giurisdizioni coinvolte e coverage tier |
| `/intl:conflict` | Legge applicabile, foro, riconoscimento ed esecuzione |
| `/intl:research` | Ricerca su una o più giurisdizioni |
| `/intl:compare` | Analisi di diritto comparato (tabella per Paese) |
| `/intl:draft` | Redazione documenti internazionali |
| `/intl:adversarial` | Analisi avversariale a tre agenti |
| `/intl:cite` / `/intl:validate` | Verifica e formattazione citazioni |
| `/intl:horizon` | Regulatory watch tramite `horizon-scan` di Lawstronaut |
| `/intl:coverage` | Mostra cosa è coperto per un Paese (pack, fonti, tier) |
| `/intl:privacy` | Profilo di segreto professionale e modalità privacy |
| `/intl:doctor` | Diagnostica dei server MCP |
| `/intl:start` | Onboarding e playbook locale (giurisdizioni di interesse, fonti abilitate) |

Nella tabella `/intl:` indica il namespace logico. Il plugin Hermes nativo usa comandi canonici con trattini (`/intl-legal`, `/intl-jurisdiction`, ecc.); i menu Telegram li espongono con underscore (`/intl_legal`, `/intl_jurisdiction`). Le skill restano in kebab-case e ricevono il namespace dal host.

Si riusano inoltre le skill trasversali delle edizioni nazionali: `legal-goal` / `legal-loop`, `legal-chronology`, `legal-wayfinder`, `citation-content-verify`, `output-conventions`.

## 7. Country pack

### 7.1 Struttura

Ogni pack è una skill caricata solo quando il resolver indica quel Paese.

```text
packs/
  de/
    SKILL.md            # metadati, famiglia giuridica, tier di default
    references/
      sources.md        # fonti ufficiali, portali Lawstronaut, API
      courts.md         # gerarchia dei tribunali
      citation.md       # formati di citazione + esempi
      procedure.md      # termini chiave, prescrizione, rimedi
      privilege.md      # segreto professionale locale
      glossary.md       # terminologia (lingua originale ↔ EN)
```

### 7.2 Livelli di pack

| Livello | Paesi (release iniziale) | Contenuto |
|---|---|---|
| Deep | CH, IT, ES | Delega ai plugin nazionali esistenti e ai loro server MCP |
| Light | UK, US (federale + DE-Delaware, NY, CA), DE, FR | Fonti, tribunali, citazioni, termini principali, segreto professionale |
| Base | Tutti gli altri coperti da Lawstronaut | Famiglia giuridica, portali, formato citazioni minimo; ragionamento sui principi + segnalazione |

## 8. Coverage tier e formato della risposta

Ogni risposta indica il tier per **ciascuna** giurisdizione trattata.

| Tier | Definizione | Comportamento |
|---|---|---|
| **A — Fonti primarie complete** | Legislazione e giurisprudenza recuperate e verificate via MCP | Risposta piena con citazioni verificate |
| **B — Fonti parziali** | Solo legislazione, o solo metadati, o fonti secondarie | Risposta con avvertenze esplicite sulle lacune |
| **C — Solo principi generali** | Nessuna fonte primaria recuperata | Analisi a livello di famiglia giuridica + segnalazione obbligatoria del gatekeeper "consultare avvocato locale" |

Formato standard della risposta:

1. Sintesi (3–5 righe)
2. Tabella giurisdizioni: Paese · ruolo (legge applicabile / foro / esecuzione) · tier · fonti principali
3. Analisi per giurisdizione
4. Questioni di conflitto di leggi (se presenti)
5. Rischi e lacune
6. Fonti (con link ufficiali, data di consultazione)
7. Avvertenze (deduplicate dal summarizer)

## 9. Fonti MCP

### 9.1 Server per la release iniziale

| Server | Copertura | Stato | Autenticazione | Note |
|---|---|---|---|---|
| **Lawstronaut** | 132 giurisdizioni (69 Paesi, 63 sub-statali), UE, standard internazionali; legislazione, giurisprudenza, guidance, gazzette | Da integrare | Bearer token dal developer portal (Microsoft SSO); entitlement per abbonamento | Filtri solo su metadati, nessuna ricerca semantica; `horizon_scan` max 100 risultati per giurisdizione; URL firmati validi 1 h; `document_id` a volte intero, a volte stringa; nome portale deve corrispondere esattamente; endpoint da confermare |
| **CourtListener** (Free Law Project) | US: giurisprudenza, PACER, rete di citazioni, giudici | Disponibile | Token API | Fonte US principale |
| **openlaw-mcp** | UK (Find Case Law, legislation.gov.uk), EUR-Lex, HUDOC | In produzione (2026-12-15) | Nessuna / open data | Server community `openlawmcp.legalaispace.com` (repo damankaur-dev/openlaw-mcp), 16 tool read-only nel perimetro UK/UE; i tool US/CA/AU/DE/IE del server non sono rivisti ed esclusi da `allowed_tools`; capability `citation` per i tool OSCOLA; provenienza e licenza nei risultati |
| **swiss-caselaw**, entscheidsuche, bge-search, fedlex-sparql, onlinekommentar | CH + CEDU, CGUE, ICJ, organi ONU | In produzione | — | Pack deep CH |
| normattiva, cassazione, corte-costituzionale, giustizia-amministrativa, eur-lex-ita | IT | In produzione | — | Pack deep IT |
| boe-legislacion, cendoj, tribunal-constitucional, eu-law-esp | ES | In produzione | — | Pack deep ES |
| tas-jurisprudence | Arbitrato sportivo (CAS/TAS) | In produzione | — | Esperto arbitrato |
| legal-citations (generalizzato) | Parsing/validazione citazioni multi-Paese | Da estendere | — | Formati dai pack |
| **Légifrance / Judilibre** (PISTE) | FR: legislazione consolidata, giurisprudenza in open data | In produzione via server community (2026-12-15) | Nessuna sul server community; OAuth2 PISTE per l'API ufficiale | Server community `justicelibre.org` su dati aperti Légifrance/Judilibre (29 tool, 17 read-only anonimi) — non è l'API ufficiale; indici ufficiali già registrati nel pack `fr` (`legifrance.gouv.fr`, `data.gouv.fr`, verificati 2026-12-11) |
| **rechtsinformationen.bund.de** | DE: legislazione federale, atti promulgati | Da integrare | — | Indice federale `gesetze-im-internet.de` già registrato nel pack `de`; `rechtsinformationen.bund.de` non era raggiungibile dalla macchina di build il 2026-12-11, endpoint da confermare |
| **GovInfo** | US: Federal Register, US Code, atti del Congresso | Da integrare | Nessuna / chiave API opzionale | Indice ufficiale `govinfo.gov` già registrato nel pack `us` e verificato 2026-12-11; il server MCP è fornito dall'operatore |
| **OpenSanctions** | Sanzioni e PEP globali | Da integrare | Chiave API | `opensanctions.org` verificato 2026-12-11; non è una fonte di diritto positivo e non può sostenere un tier A |
| **GLEIF** | Identificativi LEI delle entità | In produzione (2026-12-15) | Nessuna | Endpoint ufficiale `mcp.gleif.org/gleif/mcp` (35 tool `gleif_*`); dato identificativo, non una fonte di diritto positivo |

### 9.2 Server da costruire o valutare (fase 2+)

| Fonte | Paese | Note |
|---|---|---|
| Légifrance / Judilibre (API PISTE) | FR | Pack light FR |
| rechtsinformationen.bund.de | DE | Pack light DE |
| GovInfo, Congress.gov, Open States | US | Statuti federali e statali |
| CanLII | CA | API con chiave, condizioni restrittive |
| rechtspraak.nl open data | NL | |
| LexML | BR | |
| Indian Kanoon | IN | |
| e-Gov law API | JP | |
| WIPO Lex, UN Treaty Collection | Internazionale | Trattati e PI |
| italaw / ICSID | Arbitrato investimenti | |
| OpenSanctions, GLEIF | Compliance | Screening sanzioni, dati entità |

Tutti i nuovi server seguono lo standard BCC: TypeScript, deploy su Railway (o hosting svizzero), Streamable HTTP, nessun SSE.

### 9.3 Registry delle fonti M11

Le fonti native sono descritte da `mcp/sources.json` e validate con `mcp/sources.schema.json`. Il modello di lifecycle è uniforme per tutti i pack: `candidate` segnala una fonte scoperta ma non verificata; `packaged` indica un endpoint incluso nel catalogo; `technical_review` distingue endpoint/tool verificati da non verificati; `legal_review` distingue `pending_jurist` da `approved`. Un candidato non è mai interrogabile. Una fonte packaged è eleggibile al retrieval solo quando è `verified`, `approved` e autorizzata dall’operatore. La disponibilità runtime non viene persistita come healthy.

`role` distingue `national_legal`, `auxiliary` e `method_library`. Lawve è `method_library` con endpoint `https://mcp.lawve.ai/mcp`, OAuth e soli strumenti `lawvable_search_skills` / `lawvable_get_skill_manifest`; fornisce workflow e template ma mai evidenza giuridica né miglioramento del tier. È candidato (`candidate`), non packaged: approvato dal maintainer come giurista il 2026-12-13 ma non attivabile finché il provider non corregge un mismatch di issuer RFC 8414 nel protected-resource metadata (slash finale). Gli altri candidati M11 includono Lawstronaut, CourtListener, openlaw, Légifrance/Judilibre, rechtsinformationen.bund.de, GovInfo, OpenSanctions, GLEIF e Dutch Law MCP, approvati come giurista il 2026-12-13 e non attivi finché non completano la verifica tecnica. Il 2026-12-15 si aggiunge **global-law** (Lexifina, endpoint `https://global-law.lexifina.com/mcp`, nessuna autenticazione): aggregatore commerciale multi-giurisdizione con storico temporale delle norme (~200 Paesi); `role: auxiliary`, `evidence_role: supporting` — non è una fonte ufficiale e non sostiene un tier A; verifica tecnica completa il 2026-12-15 (evidenza in `docs/source-verification.md`), `legal_review: pending_jurist`. I pack senza candidato verificato restano senza fonte configurata.

## 10. Privacy e segreto professionale

Il routing Anwaltsgeheimnis delle edizioni nazionali viene generalizzato in **profili di segreto professionale per giurisdizione**, applicati dallo stesso hook `PreToolUse`.

| Profilo | Riferimento |
|---|---|
| CH | Art. 321 CP, art. 13 LLCA |
| IT | Art. 622 CP, L. 247/2012 |
| ES | Art. 542 LOPJ, art. 199 CP |
| US | Attorney-client privilege, work product doctrine |
| UK | Legal advice privilege, litigation privilege |
| UE | Limiti per i giuristi d'impresa (caso Akzo Nobel) |

- Modalità `strict / balanced / cloud` come nelle edizioni nazionali. In Hermes il hook nativo `pre_tool_call` usa `block` oppure richiede approvazione con `approve`; la configurazione `plugins.entries.bettercallclaude-international.settings.privacy_mode` ha default `balanced` e `jurisdiction_modes` può solo innalzare il livello effettivo. Ollama è esente soltanto con `local_ollama: true` e nessun endpoint remoto nel payload; il solo nome del server non basta. `jurisdiction_modes` deve essere una mappa. Errori di configurazione o classificazione bloccano il traffico esterno. I pattern noti sono una mitigazione contro leak accidentali, non una garanzia contro evasione adversariale.
- In `strict`: nessun dato del cliente inviato a MCP esterni; anonimizzazione obbligatoria o modello locale (Ollama).
- Il profilo attivo è quello più restrittivo tra le giurisdizioni coinvolte.
- Nessun dato del cliente nei parametri di ricerca verso Lawstronaut o altre fonti terze; si interrogano solo concetti giuridici.

## 11. Guardrail e qualità

| Guardrail | Requisito |
|---|---|
| Coverage tier | Obbligatorio su ogni risposta e per ogni giurisdizione |
| Verifica citazioni | `citation-content-verify` obbligatorio prima della consegna; MISMATCH o UNVERIFIED bloccano la consegna automatica; il tool nativo `bcc_delivery_guard` ricontrolla report, memo e warning prima del rilascio, richiede ogni coppia claim/fonte, conserva gli ID esistenti dei finding indipendentemente dall'ordine del memo e allinea i tier ai finding |
| Verifica documenti sezione per sezione | Ogni asserzione `{{source:...}}` in una sezione richiede un risultato di verifica citazioni con lo stesso `section`; i placeholder sorgente non risolti e i placeholder fattuali non dichiarati bloccano la consegna; l'intero documento resta fail-closed (una sezione bloccata blocca il documento) |
| Gatekeeper | Ogni affermazione in tier C porta la segnalazione "consultare avvocato locale" |
| Esercizio abusivo della professione (UPL) | Avvertenze adattate alla giurisdizione dell'utente e a quelle trattate; nessuna formulazione da "consulenza legale" |
| Datazione | Ogni fonte con data di consultazione; avviso se la fonte non è consolidata |
| Lingua | Risposta nella lingua dell'utente; citazioni nella lingua originale con traduzione |
| Distinzione religiosa/statale | Nei sistemi di influenza islamica si separa sempre il diritto positivo statale dai principi religiosi |
| Conflitto d'interessi | Una pratica con `confirmed_conflict` blocca ricerca live e consegna prima di qualsiasi spesa di research; il contenuto dei file di pratica non lascia mai la macchina ed è invisibile all'hook privacy perché l'unico tool che lo tocca non effettua chiamate esterne |

## 12. Requisiti non funzionali

| Area | Requisito |
|---|---|
| Portabilità | Plugin Claude come target primario; plugin Hermes nativo per orchestrazione e hook di privacy; pacchetto Agent Plugins v1 (skill + `mcp.json`) come variante portabile ridotta. Gli artefatti Hermes nativo e Agent Plugins v1 sono separati e condividono skill, pack, contratti e configurazione MCP. |
| Modelli | Compatibile con modelli Claude; ammessi modelli svizzeri/locali nella versione web, con valutazione di qualità per modello sulle pipeline multi-agente |
| Lingue | UI e risposte: IT, DE, FR, EN, ES; fonti in lingua originale |
| Prestazioni | Risposta tier A su singola giurisdizione: obiettivo < 3 min; pipeline multi-giurisdizione: < 10 min |
| Robustezza | Un MCP non disponibile degrada il tier, non blocca la risposta; `/intl:doctor` diagnostica |
| Output | Convenzione `bcc-output/YYYY-MM-DD-slug/` come nelle edizioni nazionali |
| Licenza | Open source (licenza come edizioni esistenti); fonti a pagamento opzionali e configurate dall'utente |

## 13. Struttura del repository

```text
bettercallclaude-international/
  .claude-plugin/plugin.json
  plugin.yaml                # manifest Hermes nativo (artefatto separato)
  __init__.py                # registrazione skill, comandi e hook Hermes
  hermes_bcc/                # adapter nativo Hermes
  pyproject.toml             # dipendenze Python dell'adapter
  plugin.json                 # manifest Agent Plugins v1 (artefatto separato)
  mcp.json / .mcp.json
  schemas/                    # JSON Schema generati da docs/agent-contracts.md
  dist/
    hermes-native/            # artefatto nativo generato
    agent-plugins-v1/         # artefatto portabile generato
  agents/                     # sezione 5
  skills/
    intl-legal/ ...           # comandi della sezione 6
    citation-content-verify/
    privacy-routing/
  packs/                      # sezione 7
  hooks/
    privacy-routing.*         # PreToolUse
  docs/
    coverage-matrix.md        # Paese × fonti × tier (generata)
  tests/
    golden/                   # casi di test per giurisdizione
```

## 14. MVP e roadmap

### Fase 1 — MVP

- Orchestrator, resolver, conflict-of-laws agent, local-counsel gatekeeper
- Esperti common law, civil law, UE
- Specialisti riusati: researcher, citation verifier, drafter, adversarial
- MCP: Lawstronaut, CourtListener, openlaw-mcp + server BCC esistenti
- Pack: deep CH/IT/ES (delega), light UK, US, DE, FR
- Coverage tier, citation-content-verify, profili privacy CH/IT/ES/US/UK/UE
- Comandi: `/intl:legal`, `/intl:jurisdiction`, `/intl:conflict`, `/intl:research`, `/intl:cite`, `/intl:coverage`, `/intl:doctor`

### Fase 2

- Esperti sistemi misti, sistemi di influenza islamica, diritto internazionale e arbitrato
- `/intl:compare`, `/intl:horizon`, `/intl:draft` completo
- Nuovi MCP: Légifrance/Judilibre, rechtsinformationen.bund.de, GovInfo, OpenSanctions, GLEIF
- Pack light aggiuntivi (NL, AT, BE, SG, AE)

### Fase 3

- Pacchetto plugin Hermes nativo e pacchetto Agent Plugins v1 separato
- Integrazione nella versione web multi-tenant BCC
- Coverage matrix pubblica su bettercallclaude.ch
- Moduli di formazione su learn.bettercallclaude.ch

### Stato M9.6

Il catalogo Hermes nativo include dieci ruoli esperti/riusati aggiuntivi, sei comandi, dieci country pack e diciotto endpoint HTTP nazionali CH/IT/ES già esistenti. Non vengono usati SSE o server Ollama non packaged. Il portatile resta routing-only e senza MCP. `npm run coverage` genera la matrix; `BCC_RELEASE=1 npm run validate` rifiuta i contenuti `UNREVIEWED`. I nuovi pack e `tests/golden/mvp-catalog.yaml` sono `approved`: l'utente ha confermato di essere un giurista e ha approvato il contenuto il 2026-12-06; l'identità è registrata come `user-maintainer`. La ricerca live nativa usa soltanto `bcc_research_query` con privacy review esplicita; il hook blocca come guardrail le chiamate dirette ai tool il cui nome inizia con il prefisso `mcp__<server>__` normalizzato da Hermes dei 21 server packaged in `mcp.json` (alias diversi configurati dall'operatore e canali non-MCP, coperti solo da wording check, restano fuori da quel blocco per prefisso). Il catalogo packaged non crea connessioni: l'operatore configura `mcp_servers.<name>.url` e concede la fonte in `plugins.entries.bettercallclaude-international.mcp_allowlist`. Per installazioni categorizzate, il grant usa `ctx.plugin_id` effettivo invece della chiave flat. Grant mancanti e connessioni fallite degradano a `source_unavailable`; gli errori di validazione riconoscibili richiedono correzione di richiesta o argomenti; autenticazione e approvazione negata seguono l'azione operatore indicata da Hermes, mentre gli altri envelope ricevono guidance neutrale. Nessun deploy o health call live è incluso.

### Stato M10

La Fase 2 aggiunge i comandi `/intl-compare`, `/intl-horizon` e `/intl-draft` come wrapper nativi sottili su skill esistenti (`intl-compare`, `intl-horizon`, `intl-legal-drafter`): non viene introdotto alcun contratto nuovo, la regola del blocco `json bcc-contract` e i gate restano quelli di `docs/agent-contracts.md`, e il pacchetto portatile resta routing-only. Il confronto produce una tabella per Paese con fonte, tier e segnalazione di consulenza locale; il watch produce voci datate con distinzione tra proposta e testo adottato; la redazione usa solo contenuti validati e placeholder.

Lo stato M11 aggiunge il registry dichiarativo, il selettore read-only `bcc_source_select`, Lawve come method library candidata e candidati nazionali non attivi. Tutti i quindici pack usano lo stesso framework; la copertura effettiva resta per giurisdizione e non viene pareggiata artificialmente. Il maintainer ha approvato come giurista i contenuti M11 il 2026-12-13; Lawve resta non attivato perché il suo protected-resource metadata viola la validazione RFC 8414 dell'issuer (mismatch di slash finale, fix lato provider), e i candidati nazionali restano non attivi finché non completano la verifica tecnica.

## 15. Metriche di successo

| Metrica | Obiettivo MVP |
|---|---|
| Accuratezza citazioni (verificate MATCH) | ≥ 95 % |
| Risposte con coverage tier corretto (valutazione manuale) | ≥ 90 % |
| Casi transfrontalieri con legge applicabile corretta (golden set) | ≥ 85 % |
| Affermazioni tier C senza segnalazione gatekeeper | 0 |
| Avvocati pilota attivi | 10 in 3 giurisdizioni diverse |

Le prime quattro metriche sono misurate offline da `npm run eval` sul golden set approvato e riportate in `dist/evaluation-report.json` con numeratore, denominatore, valore, soglia e stato. Una metrica senza campioni idonei è `not_measured`. L'ultima metrica non ha alcuna fonte nel repository: resta `not_measured` e lo stato di successo MVP resta `not_established` finché il maintainer non riporta dati di pilota. Il golden set corrente è un campione di qualità tecnica, non un campione statisticamente rappresentativo: i conteggi dei denominatori vanno sempre citati insieme al valore.

### Stato M9.7

M9.7 rende misurabile e riproducibile la release tecnica. `npm run eval` valuta tutti i golden approvati e produce `dist/evaluation-report.json` con le quattro metriche tecniche della §15: accuratezza citazioni verificate (4/4), correttezza del coverage tier (2/2), correttezza della legge applicabile transfrontaliera (1/1) e zero affermazioni tier C senza segnalazione del gatekeeper. Il report separa `technical_status` (tecnico) da `mvp_success_status`, che resta `not_established` perché l'adozione dei piloti non è misurabile dal repository. Il campione attuale copre un solo caso transfrontaliero e non è rappresentativo.

`npm run package` ricostruisce gli artefatti, valuta tutti i golden e pubblica in `dist/release/` due archivi `.tar.gz` deterministici (nativo Hermes e Agent Plugins v1), il report di evaluation, il manifest di release e `SHA256SUMS`. I metadati degli archivi sono fissi e non contengono timestamp, quindi input identici producono output identici byte per byte. Il packaging fallisce in modo chiuso: una soglia tecnica non raggiunta, un golden non `approved`, un percorso di archivio non sicuro o un errore di checksum impediscono la creazione della directory di release. Nessuna sorgente live è consultata e nessuna pubblicazione, merge, tag o deploy è autorizzato dal gate.

## 16. Rischi

| Rischio | Impatto | Mitigazione |
|---|---|---|
| Risposte apparentemente competenti ma errate su giurisdizioni poco coperte | Alto | Tier obbligatorio, gatekeeper, verifica citazioni |
| Responsabilità / esercizio abusivo della professione | Alto | Avvertenze per giurisdizione, posizionamento come strumento di ricerca |
| Dipendenza da Lawstronaut (prezzo, condizioni, disponibilità) | Medio | Fonti alternative per i pack light; degradazione del tier |
| Licenze delle fonti incompatibili con l'open source | Medio | Fonti a pagamento solo come configurazione dell'utente |
| Qualità con modelli non-Claude | Medio | Benchmark per modello prima di abilitarlo |
| Crescita del contesto in pipeline multi-giurisdizione | Medio | Pack on demand, summarizer, subagent isolati |

## 17. Questioni aperte

1. Endpoint, trasporto (Streamable HTTP?) e condizioni di licenza di Lawstronaut per un plugin open source.
2. Modello di accesso: ogni utente con proprio abbonamento Lawstronaut, o accordo tramite l'Associazione?
3. Nome definitivo e prefisso dei comandi (`/intl:` o `/bcc-intl:`).
4. Le edizioni nazionali restano plugin separati o diventano pack deep dell'edizione International?
5. Quali avvocati pilota e in quali giurisdizioni per il golden set.
6. Politica sulla giurisdizione dell'utente per le avvertenze UPL (rilevata o dichiarata nel playbook?).

---

## Appendice A — Esempio di flusso (UC2)

**Richiesta:** contratto di distribuzione tra Alfa AG (Zurigo) e Beta SAS (Lione), nessuna scelta di legge né di foro; Beta non paga tre fatture.

1. **Orchestrator** classifica: questione contrattuale transfrontaliera, complessità 6.
2. **Resolver** individua CH (sede venditore), FR (sede distributore, luogo di esecuzione), quadro Convenzione di Lugano; assegna tier A a CH, tier A/B a FR.
3. **Conflict-of-laws agent**: legge applicabile secondo LDIP svizzera / Roma I (lato francese); foro competente secondo la Convenzione di Lugano; esecuzione della sentenza nell'altro Stato.
4. **Civil-law expert** + pack CH (deep) e FR (light): obblighi di pagamento, interessi di mora, prescrizione.
5. **Researcher** interroga swiss-caselaw, Lawstronaut (portali FR), EUR-Lex.
6. **Adversary** valuta le eccezioni di Beta (difetti, compensazione).
7. **Gatekeeper** segnala i punti di procedura francese da verificare con un avvocato locale.
8. **Citation verifier** controlla tutte le citazioni; **summarizer** produce il memo finale con tabella delle giurisdizioni e tier.
