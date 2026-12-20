import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { cp, mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

import { writeAggregateEvaluation } from '../../scripts/evaluate.mjs';

const projectRoot = fileURLToPath(new URL('../..', import.meta.url));

test('UC2 golden harness passes and reports jurist approval', () => {
  const result = spawnSync(
    process.execPath,
    ['scripts/evaluate.mjs', '--case', 'uc2'],
    { cwd: projectRoot, encoding: 'utf8' },
  );
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /UC2.*PASS/);
  assert.match(result.stdout, /approved/);
  assert.match(result.stdout, /sources=4/);
  assert.match(result.stdout, /conflict=validated/);
});

test('UC2 golden harness does not require a Python runtime', () => {
  const result = spawnSync(
    process.execPath,
    ['scripts/evaluate.mjs', '--case', 'uc2'],
    {
      cwd: projectRoot,
      encoding: 'utf8',
      env: { ...process.env, PATH: dirname(process.execPath) },
    },
  );
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /conflict=validated/);
});

test('MVP catalog golden checks native and portable capabilities', () => {
  const result = spawnSync(
    process.execPath,
    ['scripts/evaluate.mjs', '--case', 'mvp-catalog'],
    { cwd: projectRoot, encoding: 'utf8' },
  );
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /MVP-CATALOG.*PASS/);
  assert.match(result.stdout, /review_status: (approved|pending_jurist)/);
});

test('golden harness rejects an unknown case', () => {
  const result = spawnSync(
    process.execPath,
    ['scripts/evaluate.mjs', '--case', 'unknown'],
    { cwd: projectRoot, encoding: 'utf8' },
  );
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /unknown|not found/i);
});

test('a failed aggregate evaluation replaces a stale passing report', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-eval-stale-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const root = join(directory, 'project');
  await cp(projectRoot, root, {
    recursive: true,
    filter: (source) => !source.split(sep).includes('node_modules')
      && !source.split(sep).includes('.git')
      && !source.split(sep).includes('dist'),
  });
  const goldenPath = join(root, 'tests', 'golden', 'uc2.yaml');
  await writeFile(
    goldenPath,
    (await readFile(goldenPath, 'utf8')).replace('ch: B', 'ch: A'),
  );
  const outputPath = join(root, 'dist', 'evaluation-report.json');
  await mkdir(dirname(outputPath), { recursive: true });
  await writeFile(outputPath, `${JSON.stringify({ technical_status: 'pass' })}\n`);

  await assert.rejects(writeAggregateEvaluation({ rootDir: root, outputPath }));
  const report = JSON.parse(await readFile(outputPath, 'utf8'));
  assert.equal(report.technical_status, 'fail');
  assert.ok(report.error);
});

test('a declared but malformed conflict expectation is rejected', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-eval-conflict-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const root = join(directory, 'project');
  await cp(projectRoot, root, {
    recursive: true,
    filter: (source) => !source.split(sep).includes('node_modules')
      && !source.split(sep).includes('.git')
      && !source.split(sep).includes('dist'),
  });
  const goldenPath = join(root, 'tests', 'golden', 'uc2.yaml');
  await writeFile(
    goldenPath,
    (await readFile(goldenPath, 'utf8')).replace('conflict_results: [fr]', 'conflict_results: fr'),
  );

  await assert.rejects(
    writeAggregateEvaluation({ rootDir: root, outputPath: join(root, 'dist', 'evaluation-report.json') }),
    /must be an array/,
  );
});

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
  assert.deepEqual(report.cases.map((item) => item.id), ['document-memo', 'mcp-routing', 'mvp-catalog', 'phase-c-conflict', 'phase-c-potential-conflict', 'phase-c-supervision', 'practice-corporate', 'practice-data-protection', 'practice-employment', 'practice-litigation', 'routing-fr-legifrance', 'routing-gb-openlaw', 'uc2']);
  assert.equal(report.metrics.citation_accuracy.numerator, 23);
  assert.equal(report.metrics.citation_accuracy.denominator, 23);
  assert.equal(report.metrics.coverage_tier_accuracy.value, 1);
  assert.equal(report.metrics.conflict_law_accuracy.value, 1);
  assert.equal(report.metrics.tier_c_gatekeeper_violations.value, 0);
  assert.equal(report.mvp_success_status, 'not_established');
});
