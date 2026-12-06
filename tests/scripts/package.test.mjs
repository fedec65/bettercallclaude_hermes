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
