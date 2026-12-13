import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { access, cp, mkdir, mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

import { packageRelease, verifySha256Sums } from '../../scripts/package.mjs';

const projectRoot = fileURLToPath(new URL('../..', import.meta.url));

async function copyProject(t) {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-package-copy-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const root = join(directory, 'project');
  await cp(projectRoot, root, {
    recursive: true,
    filter: (source) => !source.split(sep).includes('node_modules')
      && !source.split(sep).includes('.git')
      && !source.split(sep).includes('dist'),
  });
  return root;
}

async function copyProjectWithApprovedGoldens(t) {
  const root = await copyProject(t);
  const goldenDir = join(root, 'tests', 'golden');
  for (const name of await readdir(goldenDir)) {
    if (!name.endsWith('.yaml')) continue;
    const path = join(goldenDir, name);
    let content = await readFile(path, 'utf8');
    content = content.replace(/^review_status: .*/m, 'review_status: approved');
    await writeFile(path, content);
  }
  const sourcesPath = join(root, 'mcp', 'sources.json');
  const sources = JSON.parse(await readFile(sourcesPath, 'utf8'));
  const lawve = sources.sources.find((source) => source.id === 'lawve');
  const lawveEligible = Boolean(lawve && lawve.bundle_status === 'packaged');
  for (const source of sources.sources) {
    source.legal_review = 'approved';
    if (source.id === 'lawve' && lawveEligible) {
      source.technical_review = 'verified';
    }
  }
  await writeFile(sourcesPath, JSON.stringify(sources, null, 2));
  if (lawveEligible) {
    const routingPath = join(goldenDir, 'mcp-routing.yaml');
    let routing = await readFile(routingPath, 'utf8');
    routing = routing.replace(
      /^  method_candidates: \[lawve\]\n  method_sources: \[\]$/m,
      '  method_candidates: []\n  method_sources: [lawve]',
    );
    await writeFile(routingPath, routing);
  }
  return root;
}

test('release packaging is reproducible and checksums verify', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-package-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const root = await copyProjectWithApprovedGoldens(t);
  const first = await packageRelease({ rootDir: root, outputDir: join(directory, 'one') });
  const second = await packageRelease({ rootDir: root, outputDir: join(directory, 'two') });
  const names = (await readdir(first.releaseDir)).sort();
  const { version } = JSON.parse(await readFile(join(projectRoot, 'package.json'), 'utf8'));
  assert.deepEqual(names, [
    'SHA256SUMS',
    `bettercallclaude-international-agent-plugins-v1-${version}.tar.gz`,
    `bettercallclaude-international-hermes-native-${version}.tar.gz`,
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
  const root = await copyProjectWithApprovedGoldens(t);
  const { releaseDir } = await packageRelease({ rootDir: root, outputDir: directory });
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

test('packaging rejects unreviewed legal content', async (t) => {
  const root = await copyProject(t);
  const pack = join(root, 'packs', 'de', 'SKILL.md');
  await writeFile(pack, `${await readFile(pack, 'utf8')}\n<!-- UNREVIEWED -->\n`);
  await assert.rejects(
    packageRelease({ rootDir: root, outputDir: join(root, 'dist') }),
    /UNREVIEWED/,
  );
});

test('packaging rejects a pending_jurist MCP source even when all goldens are approved', async (t) => {
  const root = await copyProjectWithApprovedGoldens(t);
  const sourcesPath = join(root, 'mcp', 'sources.json');
  const sources = JSON.parse(await readFile(sourcesPath, 'utf8'));
  const lawstronaut = sources.sources.find((source) => source.id === 'lawstronaut');
  lawstronaut.legal_review = 'pending_jurist';
  await writeFile(sourcesPath, JSON.stringify(sources, null, 2));
  await assert.rejects(
    packageRelease({ rootDir: root, outputDir: join(root, 'dist') }),
    /jurist.*pending|pending.*jurist/i,
  );
});

test('packaging rejects a plugin manifest that does not match the package version', async (t) => {
  const root = await copyProject(t);
  const { version } = JSON.parse(await readFile(join(root, 'package.json'), 'utf8'));
  const manifest = join(root, 'plugin.yaml');
  await writeFile(
    manifest,
    (await readFile(manifest, 'utf8')).replace(`version: ${version}`, 'version: 9.9.9'),
  );
  await assert.rejects(
    packageRelease({ rootDir: root, outputDir: join(root, 'dist') }),
    /version/,
  );
});

test('a failed packaging run removes a previously published candidate', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-package-stale-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const outputDir = join(directory, 'dist');
  const root = await copyProjectWithApprovedGoldens(t);
  await packageRelease({ rootDir: root, outputDir });
  await access(join(outputDir, 'release'));
  await assert.rejects(
    packageRelease({ rootDir: join(directory, 'missing'), outputDir }),
  );
  await assert.rejects(access(join(outputDir, 'release')));
});

test('the release invalidation script removes a publishable directory', async () => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-package-invalidate-'));
  const target = join(directory, 'release');
  await mkdir(target, { recursive: true });
  await writeFile(join(target, 'SHA256SUMS'), 'stale\n');
  const result = spawnSync(
    process.execPath,
    [join(projectRoot, 'scripts', 'invalidate-release.mjs'), target],
    { encoding: 'utf8' },
  );
  assert.equal(result.status, 0, result.stderr);
  await assert.rejects(access(target));
  await rm(directory, { recursive: true, force: true });
});
