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

test('archive creation rejects non-ASCII source filenames', async (t) => {
  const sourceDir = await fixture(t);
  await writeFile(join(sourceDir, 'café.txt'), 'value\n');
  await assert.rejects(
    createDeterministicTarGz({ sourceDir, prefix: 'package-0.1.0' }),
    /unsafe archive path/i,
  );
});

test('archive creation rejects embedded control characters in source filenames', async (t) => {
  const sourceDir = await fixture(t);
  await writeFile(join(sourceDir, 'bad\x01name.txt'), 'value\n');
  await assert.rejects(
    createDeterministicTarGz({ sourceDir, prefix: 'package-0.1.0' }),
    /unsafe archive path/i,
  );
});

test('archive supports USTAR prefix/name split for long representable paths', async (t) => {
  const sourceDir = await fixture(t);
  const longDir = 'a'.repeat(80);
  const fileName = 'b'.repeat(90) + '.txt';
  await mkdir(join(sourceDir, longDir), { recursive: true });
  await writeFile(join(sourceDir, longDir, fileName), 'long\n');
  const archive = await createDeterministicTarGz({ sourceDir, prefix: 'pkg' });
  const raw = gunzipSync(archive);
  assert.match(raw.toString('utf8'), /ustar/);
  const fileHeaderOffset = raw.indexOf(Buffer.from(`${fileName}\0`, 'utf8'));
  assert.notEqual(fileHeaderOffset, -1);
  const prefix = raw.toString('utf8', fileHeaderOffset + 345, fileHeaderOffset + 345 + 155).replace(/\0.*$/, '');
  assert.equal(prefix, `pkg/${longDir}`);
});

test('archive creation rejects a single filename too long for USTAR', async (t) => {
  const sourceDir = await fixture(t);
  const longName = 'x'.repeat(110) + '.txt';
  await writeFile(join(sourceDir, longName), 'value\n');
  await assert.rejects(
    createDeterministicTarGz({ sourceDir, prefix: 'package-0.1.0' }),
    /ustar|representable/i,
  );
});
