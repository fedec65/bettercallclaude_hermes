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
