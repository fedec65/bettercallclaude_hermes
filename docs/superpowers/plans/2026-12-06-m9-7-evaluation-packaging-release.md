# M9.7 Evaluation, Packaging and Release Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce an aggregate offline quality report and deterministic, checksummed native and portable release candidates gated by the technical §15 metrics.

**Architecture:** Keep golden execution in `scripts/evaluate.mjs`, put deterministic metric aggregation in a pure library, and add a standard-library-only USTAR/GZIP writer. Build and evaluate before staging release files; generate hashes and move the staging directory to `dist/release/` only after every check succeeds.

**Tech Stack:** Node 22 ES modules, `node:test`, YAML, Ajv 2020-12, Node binary buffers, `node:zlib`, `node:crypto`; existing Python/Hermes checks remain unchanged.

## Global Constraints

- Do not publish, merge, tag, deploy, contact live legal sources, change legal content, or edit approved golden expected outcomes.
- No new dependency and no platform `tar` executable.
- `npm run eval -- --case <id>` remains supported; `npm run eval` evaluates all cases and writes `dist/evaluation-report.json`.
- `npm run build` still creates only unpacked artifacts; `npm run package` creates fresh artifacts plus `dist/release/`.
- A ratio with denominator zero is `not_measured`; pilot adoption is always `not_measured` from repository evidence and does not block a technical release candidate.
- Technical metric targets are citation accuracy >= 0.95, coverage accuracy >= 0.90, conflict accuracy >= 0.85, and zero tier C gatekeeper violations.
- Archive metadata is fixed and portable MCP remains empty. Identical inputs produce byte-identical release outputs.
- Commit commands below document the intended review checkpoints; execute them only when the user explicitly authorizes git commits.

---

### Task 1: Pure metric aggregation

**Files:**

- Create: `scripts/lib/evaluation.mjs`
- Create: `tests/scripts/evaluation-metrics.test.mjs`

**Interfaces:**

- Produces: `emptySamples()` returning fresh citation, coverage, conflict, and tier C counters.
- Produces: `createEvaluationReport(cases)` returning the deterministic aggregate report consumed by the CLI and packager.
- Consumes: case objects shaped as `{ id, kind, review_status, status, samples }`.

- [ ] **Step 1: Write failing metric tests**

Create `tests/scripts/evaluation-metrics.test.mjs`:

```javascript
import assert from 'node:assert/strict';
import test from 'node:test';

import { createEvaluationReport, emptySamples } from '../../scripts/lib/evaluation.mjs';

function caseWith(samples) {
  return {
    id: 'synthetic',
    kind: 'pipeline',
    review_status: 'approved',
    status: 'pass',
    samples: { ...emptySamples(), ...samples },
  };
}

test('metric aggregation calculates exact ratios and violation counts', () => {
  const report = createEvaluationReport([
    caseWith({
      citations: { match: 19, total: 20 },
      coverage: { correct: 9, total: 10 },
      conflict: { correct: 1, total: 1 },
      tierC: { violations: 0 },
    }),
  ]);

  assert.equal(report.technical_status, 'pass');
  assert.equal(report.mvp_success_status, 'not_established');
  assert.equal(report.metrics.citation_accuracy.value, 0.95);
  assert.equal(report.metrics.coverage_tier_accuracy.value, 0.9);
  assert.equal(report.metrics.conflict_law_accuracy.value, 1);
  assert.equal(report.metrics.tier_c_gatekeeper_violations.value, 0);
  assert.equal(report.metrics.pilot_adoption.status, 'not_measured');
});

test('metric aggregation fails thresholds and never turns empty samples into 100 percent', () => {
  const empty = createEvaluationReport([caseWith({})]);
  assert.equal(empty.technical_status, 'fail');
  assert.equal(empty.metrics.citation_accuracy.status, 'not_measured');
  assert.equal(empty.metrics.citation_accuracy.value, null);

  const failing = createEvaluationReport([
    caseWith({
      citations: { match: 18, total: 20 },
      coverage: { correct: 8, total: 10 },
      conflict: { correct: 0, total: 2 },
      tierC: { violations: 2 },
    }),
  ]);
  assert.equal(failing.technical_status, 'fail');
  assert.equal(failing.metrics.citation_accuracy.value, 0.9);
  assert.equal(failing.metrics.coverage_tier_accuracy.value, 0.8);
  assert.equal(failing.metrics.conflict_law_accuracy.value, 0);
  assert.equal(failing.metrics.tier_c_gatekeeper_violations.value, 2);
});

test('case output is sorted without mutating the caller array', () => {
  const cases = [
    { ...caseWith({}), id: 'z-last' },
    { ...caseWith({}), id: 'a-first' },
  ];
  const report = createEvaluationReport(cases);
  assert.deepEqual(report.cases.map((item) => item.id), ['a-first', 'z-last']);
  assert.deepEqual(cases.map((item) => item.id), ['z-last', 'a-first']);
});
```

- [ ] **Step 2: Run the tests and verify RED**

Run: `node --test tests/scripts/evaluation-metrics.test.mjs`
Expected: FAIL with `ERR_MODULE_NOT_FOUND` for `scripts/lib/evaluation.mjs`.

- [ ] **Step 3: Implement deterministic aggregation**

Create `scripts/lib/evaluation.mjs`:

```javascript
export function emptySamples() {
  return {
    citations: { match: 0, total: 0 },
    coverage: { correct: 0, total: 0 },
    conflict: { correct: 0, total: 0 },
    tierC: { violations: 0 },
  };
}

function ratioMetric(numerator, denominator, target) {
  return {
    numerator,
    denominator,
    value: denominator === 0 ? null : numerator / denominator,
    target,
    status: denominator === 0 ? 'not_measured' : numerator / denominator >= target ? 'pass' : 'fail',
  };
}

export function createEvaluationReport(cases) {
  const orderedCases = [...cases].sort((left, right) => left.id.localeCompare(right.id));
  const totals = orderedCases.reduce((sum, item) => ({
    citations: {
      match: sum.citations.match + item.samples.citations.match,
      total: sum.citations.total + item.samples.citations.total,
    },
    coverage: {
      correct: sum.coverage.correct + item.samples.coverage.correct,
      total: sum.coverage.total + item.samples.coverage.total,
    },
    conflict: {
      correct: sum.conflict.correct + item.samples.conflict.correct,
      total: sum.conflict.total + item.samples.conflict.total,
    },
    tierC: { violations: sum.tierC.violations + item.samples.tierC.violations },
  }), emptySamples());
  const metrics = {
    citation_accuracy: ratioMetric(totals.citations.match, totals.citations.total, 0.95),
    coverage_tier_accuracy: ratioMetric(totals.coverage.correct, totals.coverage.total, 0.9),
    conflict_law_accuracy: ratioMetric(totals.conflict.correct, totals.conflict.total, 0.85),
    tier_c_gatekeeper_violations: {
      value: totals.tierC.violations,
      target: 0,
      status: totals.tierC.violations === 0 ? 'pass' : 'fail',
    },
    pilot_adoption: {
      value: null,
      target: { lawyers: 10, jurisdictions: 3 },
      status: 'not_measured',
    },
  };
  const requiredMetrics = [
    metrics.citation_accuracy,
    metrics.coverage_tier_accuracy,
    metrics.conflict_law_accuracy,
    metrics.tier_c_gatekeeper_violations,
  ];
  const casesPass = orderedCases.every((item) => item.status === 'pass');
  return {
    schema_version: 1,
    technical_status: casesPass && requiredMetrics.every((metric) => metric.status === 'pass') ? 'pass' : 'fail',
    mvp_success_status: 'not_established',
    metrics,
    cases: orderedCases,
  };
}
```

- [ ] **Step 4: Run the tests and verify GREEN**

Run: `node --test tests/scripts/evaluation-metrics.test.mjs`
Expected: three tests PASS.

- [ ] **Step 5: Commit the pure evaluator when authorized**

```bash
git add scripts/lib/evaluation.mjs tests/scripts/evaluation-metrics.test.mjs
git commit -m "feat(eval): aggregate MVP quality metrics"
```

### Task 2: All-golden evaluation and real metric samples

**Files:**

- Modify: `scripts/evaluate.mjs`
- Modify: `tests/scripts/evaluate.test.mjs`

**Interfaces:**

- Consumes: `createEvaluationReport` and `emptySamples` from Task 1.
- Produces: `evaluateCase(caseId, { rootDir })`, `evaluateAll({ rootDir })`, and the unchanged single-case CLI.
- Produces: aggregate `dist/evaluation-report.json`; packager imports `evaluateAll` without triggering the CLI.

- [ ] **Step 1: Add failing aggregate CLI coverage**

Append to `tests/scripts/evaluate.test.mjs`:

```javascript
test('all-golden evaluation writes measured aggregate metrics', async () => {
  const result = spawnSync(process.execPath, ['scripts/evaluate.mjs'], {
    cwd: projectRoot,
    encoding: 'utf8',
  });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /TECHNICAL STATUS: pass/);
  assert.match(result.stdout, /Pilot adoption: not_measured/);

  const { readFile } = await import('node:fs/promises');
  const report = JSON.parse(await readFile(`${projectRoot}/dist/evaluation-report.json`, 'utf8'));
  assert.deepEqual(report.cases.map((item) => item.id), ['mvp-catalog', 'uc2']);
  assert.equal(report.metrics.citation_accuracy.numerator, 4);
  assert.equal(report.metrics.citation_accuracy.denominator, 4);
  assert.equal(report.metrics.coverage_tier_accuracy.value, 1);
  assert.equal(report.metrics.conflict_law_accuracy.value, 1);
  assert.equal(report.metrics.tier_c_gatekeeper_violations.value, 0);
  assert.equal(report.mvp_success_status, 'not_established');
});
```

- [ ] **Step 2: Run the new test and verify RED**

Run: `node --test tests/scripts/evaluate.test.mjs`
Expected: the new test FAILs because a case argument is still required.

- [ ] **Step 3: Return samples from both evaluators**

In `scripts/evaluate.mjs`, import `mkdir`, `readdir`, and `writeFile` from `node:fs/promises`, `resolve` from `node:path`, and the Task 1 functions. Change `evaluateCatalog(golden)` to accept `rootDir`, replace its hard-coded `projectRoot` uses with `rootDir`, retain every assertion, and return:

```javascript
return {
  id: golden.id,
  kind: 'catalog',
  review_status: golden.review_status,
  status: 'pass',
  samples: emptySamples(),
};
```

Change the pipeline evaluator into `evaluatePipeline(caseId, golden, rootDir)`, replacing hard-coded root paths and retaining existing assertions. Replace order-sensitive conflict comparison with:

```javascript
const actualConflictResults = [...new Set(conflict.applicable_law.map((item) => item.result))].sort();
const expectedConflictResults = [...expected.conflict_results].sort();
assert.deepEqual(actualConflictResults, expectedConflictResults);
```

Compute actual metric samples from fixture stages before returning:

```javascript
const gatedClaims = new Set(
  gatekeeper.flags.map((flag) => `${flag.jurisdiction}:${flag.claim_ref}`),
);
const tierCViolations = fixture.stages
  .filter((stage) => stage.contract === 'JurisdictionFinding' && stage.payload.coverage_tier === 'C')
  .flatMap((stage) => stage.payload.claims
    .filter((claim) => !gatedClaims.has(`${stage.payload.jurisdiction}:${claim.id}`))
    .map((claim) => `${stage.payload.jurisdiction}:${claim.id}`));
assert.deepEqual(tierCViolations, [], 'Tier C claims require matching gatekeeper flags');
const coverageByCode = Object.fromEntries(
  deliverable.jurisdiction_table.map((row) => [row.code, row.coverage_tier]),
);
const coverageCorrect = Object.entries(expected.coverage)
  .filter(([code, tier]) => coverageByCode[code] === tier).length;
```

Return this object after the existing success log:

```javascript
return {
  id: caseId,
  kind: 'pipeline',
  review_status: golden.review_status,
  status: 'pass',
  samples: {
    citations: {
      match: citation.results.filter((result) => result.status === 'MATCH').length,
      total: citation.results.length,
    },
    coverage: { correct: coverageCorrect, total: Object.keys(expected.coverage).length },
    conflict: { correct: 1, total: 1 },
    tierC: { violations: tierCViolations.length },
  },
};
```

- [ ] **Step 4: Export case/all APIs and add the CLI guard**

Replace the current unguarded argument handling with these exports and entry point. Keep the existing golden-file error messages inside `evaluateCase`:

```javascript
export async function evaluateCase(caseId, { rootDir = projectRoot } = {}) {
  if (!/^[a-z0-9-]+$/.test(caseId)) {
    throw new Error(`Invalid golden case '${caseId}'`);
  }
  const goldenPath = join(rootDir, 'tests', 'golden', `${caseId}.yaml`);
  let golden;
  try {
    golden = parse(await readFile(goldenPath, 'utf8'));
  } catch (error) {
    if (error.code === 'ENOENT') {
      throw new Error(`Golden case '${caseId}' not found`);
    }
    throw error;
  }
  assert.equal(golden.id, caseId);
  assert.ok(golden.review_status, `${caseId}: missing review_status`);
  return golden.kind === 'catalog'
    ? evaluateCatalog(golden, rootDir)
    : evaluatePipeline(caseId, golden, rootDir);
}

export async function evaluateAll({ rootDir = projectRoot } = {}) {
  const directory = join(rootDir, 'tests', 'golden');
  const names = (await readdir(directory)).filter((name) => name.endsWith('.yaml')).sort();
  const cases = [];
  for (const name of names) {
    cases.push(await evaluateCase(name.slice(0, -5), { rootDir }));
  }
  return createEvaluationReport(cases);
}

async function main() {
  const args = process.argv.slice(2);
  if (args.length === 0) {
    const report = await evaluateAll();
    const output = join(projectRoot, 'dist', 'evaluation-report.json');
    await mkdir(join(projectRoot, 'dist'), { recursive: true });
    await writeFile(output, `${JSON.stringify(report, null, 2)}\n`);
    for (const [name, metric] of Object.entries(report.metrics)) {
      const value = metric.value === null ? 'not_measured' : String(metric.value);
      console.log(`${name}: ${value} (${metric.status})`);
    }
    console.log(`TECHNICAL STATUS: ${report.technical_status}`);
    console.log(`MVP SUCCESS STATUS: ${report.mvp_success_status}`);
    console.log('Pilot adoption: not_measured');
    if (report.technical_status !== 'pass') {
      process.exitCode = 1;
    }
    return;
  }
  if (args[0] !== '--case' || !args[1] || args.length !== 2) {
    throw new Error('Usage: npm run eval -- --case <id>');
  }
  await evaluateCase(args[1]);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
```

- [ ] **Step 5: Run evaluator regression tests**

Run: `node --test tests/scripts/evaluation-metrics.test.mjs tests/scripts/evaluate.test.mjs`
Expected: all metric and golden tests PASS; aggregate output reports four MATCH citations and no tier C violations.

- [ ] **Step 6: Commit evaluator integration when authorized**

```bash
git add scripts/evaluate.mjs tests/scripts/evaluate.test.mjs
git commit -m "feat(eval): report all golden quality results"
```

### Task 3: Deterministic standard-library TAR/GZIP writer

**Files:**

- Create: `scripts/lib/tar.mjs`
- Create: `tests/scripts/tar.test.mjs`

**Interfaces:**

- Produces: `createDeterministicTarGz({ sourceDir, prefix }) -> Buffer`.
- Consumes: an unpacked artifact directory and a safe archive top-level prefix.
- Rejects: symlinks, non-file/non-directory entries, absolute paths, parent traversal, non-ASCII paths, and paths not representable in USTAR.

- [ ] **Step 1: Write failing reproducibility and safety tests**

Create `tests/scripts/tar.test.mjs`:

```javascript
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, rm, symlink, writeFile } from 'node:fs/promises';
import { gunzipSync } from 'node:zlib';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

import { createDeterministicTarGz } from '../../scripts/lib/tar.mjs';

async function fixture(t) {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-tar-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  await mkdir(join(directory, 'nested'), { recursive: true });
  await writeFile(join(directory, 'nested', 'value.txt'), 'stable\n');
  return directory;
}

test('archive bytes and normalized metadata are reproducible', async (t) => {
  const sourceDir = await fixture(t);
  const first = await createDeterministicTarGz({ sourceDir, prefix: 'package-0.1.0' });
  await new Promise((resolve) => setTimeout(resolve, 10));
  const second = await createDeterministicTarGz({ sourceDir, prefix: 'package-0.1.0' });
  assert.deepEqual(first, second);
  const tar = gunzipSync(first);
  assert.match(tar.toString('utf8'), /package-0\.1\.0\/nested\/value\.txt/);
  assert.match(tar.toString('utf8'), /ustar/);
});

test('archive creation rejects symlinks', async (t) => {
  const sourceDir = await fixture(t);
  await symlink(join(sourceDir, 'nested', 'value.txt'), join(sourceDir, 'link.txt'));
  await assert.rejects(
    createDeterministicTarGz({ sourceDir, prefix: 'package-0.1.0' }),
    /symlink/i,
  );
});

test('archive creation rejects parent traversal in the prefix', async (t) => {
  const sourceDir = await fixture(t);
  await assert.rejects(
    createDeterministicTarGz({ sourceDir, prefix: '../escape' }),
    /unsafe archive path/i,
  );
});
```

- [ ] **Step 2: Run tests and verify RED**

Run: `node --test tests/scripts/tar.test.mjs`
Expected: FAIL with `ERR_MODULE_NOT_FOUND` for `scripts/lib/tar.mjs`.

- [ ] **Step 3: Implement path collection and USTAR headers**

Create `scripts/lib/tar.mjs` with this implementation:

```javascript
import { readdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';

function validatePath(path) {
  if (!/^[\x20-\x7e]+$/.test(path) || path.startsWith('/') || path.split('/').includes('..')) {
    throw new Error(`Unsafe archive path: ${path}`);
  }
}

async function collect(sourceDir, directory = '') {
  const entries = await readdir(join(sourceDir, directory), { withFileTypes: true });
  entries.sort((left, right) => left.name.localeCompare(right.name));
  const result = [];
  for (const entry of entries) {
    const path = directory ? `${directory}/${entry.name}` : entry.name;
    validatePath(path);
    if (entry.isSymbolicLink()) {
      throw new Error(`Archive symlink is not allowed: ${path}`);
    }
    if (entry.isDirectory()) {
      result.push({ path: `${path}/`, directory: true, data: Buffer.alloc(0) });
      result.push(...await collect(sourceDir, path));
    } else if (entry.isFile()) {
      result.push({ path, directory: false, data: await readFile(join(sourceDir, path)) });
    } else {
      throw new Error(`Unsupported archive entry: ${path}`);
    }
  }
  return result;
}

function writeText(header, value, offset, length) {
  if (Buffer.byteLength(value) > length) {
    throw new Error(`USTAR field is too long: ${value}`);
  }
  header.write(value, offset, length, 'utf8');
}

function writeOctal(header, value, offset, length) {
  const text = value.toString(8).padStart(length - 1, '0');
  writeText(header, text, offset, length - 1);
}

function splitPath(path) {
  if (Buffer.byteLength(path) <= 100) {
    return { name: path, prefix: '' };
  }
  const trailingSlash = path.endsWith('/') ? '/' : '';
  const clean = path.endsWith('/') ? path.slice(0, -1) : path;
  for (let index = clean.length - 1; index > 0; index -= 1) {
    if (clean[index] !== '/') continue;
    const name = `${clean.slice(index + 1)}${trailingSlash}`;
    const prefix = clean.slice(0, index);
    if (Buffer.byteLength(name) <= 100 && Buffer.byteLength(prefix) <= 155) {
      return { name, prefix };
    }
  }
  throw new Error(`Path is not representable in USTAR: ${path}`);
}

function headerFor(entry) {
  const header = Buffer.alloc(512);
  const { name, prefix } = splitPath(entry.path);
  writeText(header, name, 0, 100);
  writeOctal(header, entry.directory ? 0o755 : 0o644, 100, 8);
  writeOctal(header, 0, 108, 8);
  writeOctal(header, 0, 116, 8);
  writeOctal(header, entry.directory ? 0 : entry.data.length, 124, 12);
  writeOctal(header, 0, 136, 12);
  header.fill(0x20, 148, 156);
  header[156] = entry.directory ? 0x35 : 0x30;
  writeText(header, 'ustar', 257, 5);
  writeText(header, '00', 263, 2);
  writeText(header, prefix, 345, 155);
  const checksum = header.reduce((sum, byte) => sum + byte, 0);
  header.write(`${checksum.toString(8).padStart(6, '0')}\0 `, 148, 8, 'ascii');
  return header;
}

export async function createDeterministicTarGz({ sourceDir, prefix }) {
  validatePath(prefix);
  const entries = await collect(sourceDir);
  const chunks = [];
  for (const entry of [
    { path: `${prefix}/`, directory: true, data: Buffer.alloc(0) },
    ...entries.map((item) => ({ ...item, path: `${prefix}/${item.path}` })),
  ]) {
    chunks.push(headerFor(entry));
    if (!entry.directory) {
      chunks.push(entry.data);
      const remainder = entry.data.length % 512;
      if (remainder !== 0) chunks.push(Buffer.alloc(512 - remainder));
    }
  }
  chunks.push(Buffer.alloc(1024));
  const archive = gzipSync(Buffer.concat(chunks), { level: 9 });
  archive.writeUInt32LE(0, 4);
  archive[9] = 3;
  return archive;
}
```

- [ ] **Step 4: Run archive tests and verify GREEN**

Run: `node --test tests/scripts/tar.test.mjs`
Expected: three tests PASS and two archives created at different times are byte-identical.

- [ ] **Step 5: Commit the archive writer when authorized**

```bash
git add scripts/lib/tar.mjs tests/scripts/tar.test.mjs
git commit -m "feat(package): add deterministic tar archives"
```

### Task 4: Atomic release packaging, checksums, and commands

**Files:**

- Create: `scripts/package.mjs`
- Create: `tests/scripts/package.test.mjs`
- Modify: `package.json`

**Interfaces:**

- Consumes: `buildPackages`, `evaluateAll`, and `createDeterministicTarGz` from Tasks 1–3.
- Produces: `packageRelease({ rootDir, outputDir }) -> { releaseDir, report }`.
- Produces: `verifySha256Sums(directory)`, used by packaging and tests.
- Adds: `npm run package` and `npm run release:check`.

- [ ] **Step 1: Write failing packaging and integrity tests**

Create `tests/scripts/package.test.mjs`:

```javascript
import assert from 'node:assert/strict';
import { access, mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

import { packageRelease, verifySha256Sums } from '../../scripts/package.mjs';

const projectRoot = fileURLToPath(new URL('../..', import.meta.url));

test('release packaging is reproducible and checksums verify', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-package-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const first = await packageRelease({ rootDir: projectRoot, outputDir: join(directory, 'one') });
  const second = await packageRelease({ rootDir: projectRoot, outputDir: join(directory, 'two') });
  const names = (await readdir(first.releaseDir)).sort();
  assert.deepEqual(names, [
    'SHA256SUMS',
    'bettercallclaude-international-agent-plugins-v1-0.1.0.tar.gz',
    'bettercallclaude-international-hermes-native-0.1.0.tar.gz',
    'evaluation-report.json',
    'release-manifest.json',
  ]);
  for (const name of names) {
    assert.deepEqual(
      await readFile(join(first.releaseDir, name)),
      await readFile(join(second.releaseDir, name)),
      name,
    );
  }
  await verifySha256Sums(first.releaseDir);
  assert.equal(first.report.technical_status, 'pass');
});

test('checksum verification detects tampering', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-package-tamper-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const { releaseDir } = await packageRelease({ rootDir: projectRoot, outputDir: directory });
  await writeFile(join(releaseDir, 'evaluation-report.json'), '{}\n');
  await assert.rejects(verifySha256Sums(releaseDir), /checksum mismatch/i);
});

test('failed packaging leaves no release directory', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-package-fail-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  await assert.rejects(
    packageRelease({ rootDir: join(directory, 'missing'), outputDir: join(directory, 'dist') }),
  );
  await assert.rejects(access(join(directory, 'dist', 'release')));
});
```

- [ ] **Step 2: Run tests and verify RED**

Run: `node --test tests/scripts/package.test.mjs`
Expected: FAIL with `ERR_MODULE_NOT_FOUND` for `scripts/package.mjs`.

- [ ] **Step 3: Implement release orchestration and checksum verification**

Create `scripts/package.mjs`:

```javascript
import { createHash } from 'node:crypto';
import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { buildPackages } from './build.mjs';
import { evaluateAll } from './evaluate.mjs';
import { createDeterministicTarGz } from './lib/tar.mjs';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
const jsonBytes = (value) => `${JSON.stringify(value, null, 2)}\n`;
const sha256 = (data) => createHash('sha256').update(data).digest('hex');

export async function verifySha256Sums(directory) {
  const source = await readFile(join(directory, 'SHA256SUMS'), 'utf8');
  for (const line of source.trimEnd().split('\n')) {
    const match = /^([a-f0-9]{64})  (.+)$/.exec(line);
    if (!match) throw new Error(`Invalid SHA256SUMS line: ${line}`);
    const actual = sha256(await readFile(join(directory, match[2])));
    if (actual !== match[1]) throw new Error(`Checksum mismatch: ${match[2]}`);
  }
}

export async function packageRelease({ rootDir = projectRoot, outputDir = join(rootDir, 'dist') } = {}) {
  const { native, portable } = await buildPackages({ rootDir, outputDir });
  const releaseDir = join(outputDir, 'release');
  const stagingDir = join(outputDir, `.release-${process.pid}`);
  await rm(releaseDir, { recursive: true, force: true });
  await rm(stagingDir, { recursive: true, force: true });
  try {
    const report = await evaluateAll({ rootDir });
    if (report.technical_status !== 'pass') {
      throw new Error('Technical evaluation thresholds failed');
    }
    if (report.cases.some((item) => item.review_status !== 'approved')) {
      throw new Error('Every golden must be approved for release packaging');
    }
    const { name, version } = JSON.parse(await readFile(join(rootDir, 'package.json'), 'utf8'));
    await mkdir(stagingDir, { recursive: true });
    const artifacts = [
      { kind: 'hermes-native', source: native },
      { kind: 'agent-plugins-v1', source: portable },
    ];
    const manifestArtifacts = [];
    for (const artifact of artifacts) {
      const filename = `${name}-${artifact.kind}-${version}.tar.gz`;
      const data = await createDeterministicTarGz({
        sourceDir: artifact.source,
        prefix: filename.slice(0, -'.tar.gz'.length),
      });
      await writeFile(join(stagingDir, filename), data);
      manifestArtifacts.push({ kind: artifact.kind, filename, sha256: sha256(data) });
    }
    const evaluationBytes = jsonBytes(report);
    await writeFile(join(stagingDir, 'evaluation-report.json'), evaluationBytes);
    const manifest = {
      schema_version: 1,
      name,
      version,
      artifacts: manifestArtifacts,
      evaluation: {
        filename: 'evaluation-report.json',
        sha256: sha256(evaluationBytes),
        technical_status: report.technical_status,
        mvp_success_status: report.mvp_success_status,
        metrics: report.metrics,
      },
      golden_reviews: report.cases.map((item) => ({ id: item.id, review_status: item.review_status })),
      live_sources_verified: false,
      portable_limitations: 'Routing-only; no MCP servers, native orchestration, schema enforcement, or privacy hooks.',
    };
    await writeFile(join(stagingDir, 'release-manifest.json'), jsonBytes(manifest));
    const checksumNames = [
      ...manifestArtifacts.map((artifact) => artifact.filename),
      'evaluation-report.json',
      'release-manifest.json',
    ].sort();
    const checksumLines = [];
    for (const filename of checksumNames) {
      checksumLines.push(`${sha256(await readFile(join(stagingDir, filename)))}  ${filename}`);
    }
    await writeFile(join(stagingDir, 'SHA256SUMS'), `${checksumLines.join('\n')}\n`);
    await verifySha256Sums(stagingDir);
    await rename(stagingDir, releaseDir);
    return { releaseDir, report };
  } catch (error) {
    await rm(stagingDir, { recursive: true, force: true });
    throw error;
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  packageRelease().then(({ releaseDir, report }) => {
    console.log(`Release candidate: ${releaseDir}`);
    console.log(`Technical status: ${report.technical_status}`);
    console.log(`MVP success status: ${report.mvp_success_status}`);
  }).catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
```

Add these exact scripts to `package.json` without changing existing commands:

```json
"package": "node scripts/package.mjs",
"release:check": "npm run check && BCC_RELEASE=1 npm run validate && npm run package"
```

- [ ] **Step 4: Run packaging tests and verify GREEN**

Run: `node --test tests/scripts/package.test.mjs tests/scripts/tar.test.mjs`
Expected: all tests PASS; two complete release directories are byte-identical and tampering fails checksum verification.

- [ ] **Step 5: Run release validation and the complete Node suite**

Run: `npm test && BCC_RELEASE=1 npm run validate`
Expected: all Node tests PASS and release validation accepts the approved packs and goldens.

- [ ] **Step 6: Commit release packaging when authorized**

```bash
git add scripts/package.mjs scripts/lib/tar.mjs tests/scripts/package.test.mjs tests/scripts/tar.test.mjs package.json
git commit -m "feat(release): package verified distribution archives"
```

### Task 5: Documentation and end-to-end verification

**Files:**

- Modify: `docs/AGENTS.md`
- Modify: `docs/BCC-SPEC-INTL-001_BetterCallClaude_International.md`
- Modify: `CHANGELOG.md`
- Modify: `docs/superpowers/specs/2026-12-06-m9-7-evaluation-packaging-release-design.md`
- Modify: `.claude/session-state.md`

**Interfaces:**

- Documents the exact commands and report/package semantics from Tasks 1–4.
- Records only observed values from the final `dist/evaluation-report.json`.

- [ ] **Step 1: Align operator and product documentation**

In `docs/AGENTS.md` §5, document these commands and state that release archives contain fixed metadata, portable MCP stays empty, and pilot adoption is not measured by repository tests:

```bash
npm run eval
npm run package
npm run release:check
```

In product spec §12/§15, add an M9.7 subsection explaining the four technical metrics and their actual denominator counts. Record `mvp_success_status: not_established` because the ten-pilot/three-jurisdiction target has no repository evidence. Do not claim live-source verification. Add an M9.7 entry to `CHANGELOG.md`; generated `dist/` files remain ignored and uncommitted.

- [ ] **Step 2: Run the standard checks and complete release gate**

Run:

```bash
npm run check
npm run release:check
```

Expected: lint, validation, all Node/Python tests, release-mode review validation, both goldens, and deterministic packaging PASS. The final report has `technical_status: pass`, `mvp_success_status: not_established`, four verified MATCH citations, two correct coverage rows, one correct conflict case, and zero tier C violations.

- [ ] **Step 3: Verify both generated Hermes artifacts**

Run:

```bash
hermes plugins doctor dist/hermes-native --ci
hermes plugins validate dist/hermes-native --install-deps
hermes plugins validate dist/agent-plugins-v1
```

Expected: native doctor and native/portable validation succeed. The pre-existing bundled Solstice `httpx` warning may remain non-blocking; any new failure blocks completion.

- [ ] **Step 4: Verify release hashes and reproducibility on the deliverable**

Run `npm run package` a second time and compare the release files against a temporary copy made before that run:

```bash
temporary_directory="$(mktemp -d)"
cp -R dist/release "$temporary_directory/release-before"
npm run package
diff -ru "$temporary_directory/release-before" dist/release
(cd dist/release && shasum -a 256 -c SHA256SUMS)
rm -rf "$temporary_directory"
```

Expected: `diff` produces no output and every checksum reports OK. No live call is made.

- [ ] **Step 5: Inspect repository state and update handoff**

Run `git status --short`. Keep only intended source/docs/test changes and the existing handoff modification; do not commit generated `dist/` content. Append final measured results, commands run, artifact paths, and remaining publication gates to `.claude/session-state.md`.

- [ ] **Step 6: Commit documentation when authorized and open review only on request**

```bash
git add docs CHANGELOG.md .claude/session-state.md
git commit -m "docs: complete M9.7 evaluation and release"
```

After explicit release-workflow authorization, push `dev` and open the M9.7 PR. Resolve Devin findings before merge. Do not merge, tag, publish a GitHub release, or deploy without separate explicit approval.

## Plan Self-Review Notes

- Spec §3 metrics map to Tasks 1–2; §4 deterministic archives and manifest map to Tasks 3–4; §5 fail-closed release checks map to Task 4 and final verification; §6 regression coverage is embedded in each TDD task; §7 documentation and §8 completion criteria map to Task 5.
- No task changes legal content or approved golden outcomes, adds a dependency, or requires a live source.
- Interfaces are consistent: `emptySamples`/`createEvaluationReport`, `evaluateCase`/`evaluateAll`, `createDeterministicTarGz`, and `packageRelease`/`verifySha256Sums` retain the same names and shapes at every use.
