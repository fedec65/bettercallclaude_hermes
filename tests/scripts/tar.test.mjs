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
