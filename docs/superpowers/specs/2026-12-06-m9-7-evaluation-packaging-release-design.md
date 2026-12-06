# M9.7 Evaluation, Packaging and Release Design

**Date:** 2026-12-06
**Status:** Approved design and written specification
**Scope:** Product spec §12 and §15, using the existing M9.1–M9.6 implementation

## 1. Purpose and boundaries

M9.7 turns the existing offline golden checks and separate distribution builds into a measurable, reproducible software release candidate. It does not publish a release, deploy infrastructure, contact live legal sources, change legal content, or modify golden expected outcomes.

The release gate distinguishes two outcomes:

- **Technical release readiness:** deterministic checks, approved legal fixtures, measured quality thresholds, and valid artifacts.
- **MVP product success:** all §15 metrics, including pilot adoption. The repository contains no evidence for ten active pilot lawyers in three jurisdictions, so this metric remains `not_measured` and overall MVP success remains `not_established`. Missing pilot evidence does not block creation of a technical release candidate, but no documentation may claim that the MVP adoption target has been met.

## 2. Approach

Extend the current Node.js evaluator and build tooling. Do not introduce a release framework or new dependency. Preserve the existing commands and their behavior where already consumed:

- `npm run eval -- --case <id>` evaluates one named golden.
- `npm run eval` evaluates every golden and writes an aggregate report.
- `npm run build` continues to create only the two unpacked distribution directories.
- `npm run package` creates a fresh build, evaluates all goldens, and produces the release archives and metadata.
- `npm run release:check` runs the normal checks, release-mode validation, and packaging.

The external Hermes doctor/validation commands remain explicit operator checks against the generated directories. They are not hidden inside the Node.js release command and must not install packages or contact legal sources implicitly.

## 3. Evaluation model

### 3.1 Case discovery and results

The evaluator discovers `tests/golden/*.yaml` deterministically by filename. Every case must have a unique `id` matching its filename and a declared `review_status`. Existing UC2 and catalog assertions remain intact.

Each case contributes a structured result containing its ID, review status, available metric counts, and pass/fail status. A missing required stage, malformed golden, schema violation, unapproved release review, or failed expectation is an error; it is never silently converted into a zero-quality sample.

`npm run eval` writes `dist/evaluation-report.json` and prints a human-readable summary. A single-case run prints its existing summary and does not pretend to represent aggregate MVP quality. Any failed expectation or failed measured technical threshold exits nonzero.

### 3.2 Metric definitions

All ratios include numerator, denominator, value, target, and status. A ratio with no eligible samples is `not_measured`, not 100%.

| Metric | Calculation | Technical target |
|---|---|---|
| Verified citation accuracy | `MATCH / all citation results`; PARTIAL, MISMATCH, and UNVERIFIED count in the denominator but not the numerator | At least 0.95 |
| Correct coverage tiers | Correct `deliverable.jurisdiction_table` rows compared with `expected.coverage` / all expected rows | At least 0.90 |
| Correct cross-border applicable law | Eligible cases whose complete actual result set equals `expected.conflict_results` / all eligible cases | At least 0.85 |
| Tier C claims without gatekeeper flags | Count of claims in tier C `JurisdictionFinding` stages with no gatekeeper flag matching both claim ID and jurisdiction | Exactly 0 |
| Active pilot lawyers | No repository data source; report `not_measured` with target ten lawyers in three jurisdictions | Not a technical release-gate input |

For the third metric, eligible cases are non-catalog goldens declaring `expected.conflict_results`. Set comparison is exact and order-independent; missing or additional applicable-law results fail the case.

For the fourth metric, the evaluator examines actual finding and gatekeeper stages rather than trusting `delivery_allowed`. A violation also fails the technical gate even if a fixture incorrectly declares delivery allowed. Catalog cases contribute catalog assertions but do not create empty legal-quality samples.

The report contains `technical_status: pass|fail` and `mvp_success_status: not_established`. The current approved fixtures are a smoke-quality sample, not evidence of statistical representativeness; documentation must state their sample counts.

## 4. Packaging

`npm run package` performs, in order:

1. A clean `buildPackages()` run.
2. Evaluation of every golden, with the report copied into the release directory.
3. Creation of two deterministic gzip-compressed tar archives:
   - `bettercallclaude-international-hermes-native-0.1.0.tar.gz`
   - `bettercallclaude-international-agent-plugins-v1-0.1.0.tar.gz`
4. Creation of `release-manifest.json` and `SHA256SUMS`.

All outputs are placed in `dist/release/`. Each archive has one top-level directory named after the archive without `.tar.gz`. Archive entries use normalized relative paths, sorted order, fixed timestamps, uid/gid 0, directory mode 0755, and file mode 0644. Gzip metadata contains no variable timestamp. Absolute paths, parent traversal, and symlinks are rejected. Packaging uses Node.js standard-library binary and compression APIs; no platform `tar` executable or new package is required.

The release manifest includes:

- package name and version;
- native and portable archive filenames and SHA-256 hashes;
- evaluation-report filename and SHA-256 hash;
- golden IDs and review statuses;
- metric values, sample counts, and technical/MVP-success statuses;
- the portable capability limitation and the absence of live-source verification.

The manifest has no wall-clock generation timestamp, so identical inputs produce identical bytes. `SHA256SUMS` covers both archives, the evaluation report, and the release manifest. It does not cover itself.

Running packaging twice from unchanged sources must produce byte-identical archives, manifest, evaluation report, and checksum file. The build continues to exclude Python cache files and to keep portable MCP empty.

## 5. Release gate and failure behavior

`npm run release:check` runs:

```bash
npm run check
BCC_RELEASE=1 npm run validate
npm run package
```

Release validation already rejects unreviewed packs and goldens; M9.7 retains that behavior. Packaging fails closed on any failed measured technical threshold, missing golden approval, invalid artifact, archive path violation, or hash-generation error. It does not create a partial `SHA256SUMS` or present a failed run as a release candidate: outputs are staged in a temporary sibling directory and moved into `dist/release/` only after all packaging checks succeed.

The following remain outside the automated Node gate and are required before calling the artifacts verified:

```bash
hermes plugins doctor dist/hermes-native --ci
hermes plugins validate dist/hermes-native --install-deps
hermes plugins validate dist/agent-plugins-v1
```

No live MCP health check is added. A successful technical gate does not authorize merge, tag, deployment, or publication.

## 6. Tests

Add focused regression coverage using temporary directories and synthetic non-legal data:

- exact citation, coverage, conflict, and tier C metric calculations;
- zero-denominator reporting and threshold failures;
- deterministic all-case discovery and single-case compatibility;
- pending-jurist release rejection and approved-review acceptance;
- archive reproducibility across two runs and correct top-level paths;
- archive/manifest/checksum integrity and rejection of unsafe paths;
- failed packaging leaves no publishable release directory;
- existing build isolation, portable MCP emptiness, and both current goldens remain green.

Do not edit either approved golden's legal expectations to make a metric pass. Do not add legal facts to synthetic tests.

## 7. Documentation and delivery

Update `docs/AGENTS.md` with the new evaluation, packaging, and release-check commands; update the product spec with the actual measured report semantics and explicit pilot-data limitation; add the M9.7 changelog entry. Generated `dist/` output is verification output, not committed source.

Delivery follows the established `dev` branch review workflow. Devin findings must be resolved before merge. Merge, tag, GitHub release publication, deployment, and public claims of MVP success require separate explicit maintainer decisions.

## 8. Completion criteria

M9.7 software is complete when:

1. All Node and Python tests pass.
2. Both existing goldens pass and the aggregate report contains the specified metrics and sample counts.
3. Release-mode validation accepts the approved content and still rejects synthetic unreviewed content in tests.
4. Two consecutive packaging runs are byte-identical and checksums verify.
5. Native and portable Hermes artifact checks pass against `dist/`.
6. Documentation and changelog match actual behavior.
7. The final report states measured results, the small-sample limitation, `not_measured` pilot adoption, and the absence of live-source calls or external publication.
