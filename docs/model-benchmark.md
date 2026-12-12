# Model benchmark

Per-model evidence for the multi-agent pipeline, as required by the product specification (§14: *"con valutazione di qualità per modello sulle pipeline multi-agente"*, and the risk row *"Qualità con modelli non-Claude — benchmark per modello prima di abilitarlo"*).

The plugin never selects a model: the main session runs on the operator's model and every delegated child inherits it (Hermes: *"Children inherit the parent model unless pinned via `delegation.provider` / `delegation.model` in config.yaml"*). What a model decides is **the orchestration**: whether the stages are delegated at all, and whether each delegated output satisfies the contract.

## Method

- Artifact: the published native plugin v0.1.3, installed in Hermes 0.21.6 with the documented flow.
- Scenario: `/intl-legal --fixture uc2` in a real interactive Hermes session, the fixture-based UC2 sequence with the gated deliverable.
- Metrics are read from the session record (`hermes sessions export --format jsonl`), not from the transcript:
  - **delegations** — calls to `bcc_delegate_contract`, split into *accepted* (a contract, or a `SourceRecord` without envelope, which the bridge accepts by design), *AgentError* (the bridge refused the output) and *unusable* (anything else);
  - **delivery guard** — the verdict returned by `bcc_delivery_guard`;
  - **final contract** — whether the session emitted exactly one `json bcc-contract` block, and which contract.
- One model at a time: two concurrent Hermes sessions over the same plugin directory left the plugin tools unexposed in one of them, which invalidates the run. The benchmark runs the models sequentially.

## Results

| Model | Delegations | Accepted | AgentError | Unusable | Delivery guard | Final contract |
|---|---|---|---|---|---|---|
| `kimi-k3:cloud` (Ollama cloud) | 18 | 13 | 5 (`contract_unfulfillable`) | 0 | `delivery_allowed: true`, 0 errors | `Deliverable` |
| `qwen4:latest` (local 30B) | 0 | 0 | 0 | 0 | `delivery_allowed: true`, 0 errors | `Deliverable` |
| `gemma4:31b` (local 31B) | 1 | 0 | 1 (`contract_unfulfillable`) | 0 | not reached | not emitted |

The three runs differ in throughput as much as in behaviour: `kimi-k3:cloud` ran at about 128 tokens/s, `qwen4:latest` at 31–44 tokens/s and `gemma4:31b` at about 2 tokens/s on the same machine. `gemma4:31b` did not get through the gated sequence inside a 25-minute session, and the single delegation it made was refused because the child answered with prose instead of the raw record.

## What the numbers say

Both models that reached the end end with a schema-valid `Deliverable` that the delivery guard accepts. They differ in **process adherence**, not in output validity.

- `kimi-k3:cloud` ran the delegated pipeline: 18 calls to `bcc_delegate_contract`, 13 accepted, 5 refused. The refusals are all `contract_unfulfillable` with *"Delegated output was not raw JSON"* — the child answered with prose where the skill required the raw record, and the bridge refused instead of guessing a contract (the designed fail-closed behaviour). The orchestrator recovered and still delivered.
- `qwen4:latest` delegated nothing. Its reasoning was *"the fixture already includes all the stages, the user explicitly provided them"*, so it assembled the deliverable from the injected fixture and called the delivery guard directly. The result is valid, but no stage was validated by the bridge.

That difference matters for the fixture mode only: `--fixture uc2` injects the recorded pipeline data, so a model can legitimately satisfy the **output** contract without executing the **pipeline**. A real matter on the expanded branch has no such shortcut, because there is no recorded answer to copy.

A weaker model can also fail earlier and differently: it can stop after the jurisdiction-resolution stage, or switch to the reduced routing-only path. Neither is a plugin defect — the plugin enforces the output contract, the coverage tiers and the gates, but it cannot force a model to delegate.

## Limits

- One scenario (the UC2 fixture), one run per model, on a single machine: this is a smoke signal, not a statistically representative comparison.
- The local models were measured on an Apple Silicon machine through Ollama; a cloud deployment can behave differently for the same model.
- The measurement does not separate model quality from prompt adherence: a failure can be either.

## Reproducing

```bash
# one model at a time, in a real Hermes session with the plugin installed
hermes chat -m <model>
# then: /intl-legal --fixture uc2

# read the metrics out of the session record
hermes sessions export --format jsonl --session-id <session-id> -
```

Count the `bcc_delegate_contract` tool results by their payload: a `contract` field means accepted, `contract: AgentError` means the bridge refused the output, and a payload with `id`, `jurisdiction` and `citation` but no envelope is a `SourceRecord` the bridge accepts by design.
