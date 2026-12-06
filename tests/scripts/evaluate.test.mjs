import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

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
  assert.match(result.stdout, /approved/);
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
