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
  assert.match(result.stdout, /pending_jurist/);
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
