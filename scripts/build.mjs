import { cp, mkdir, rm, writeFile } from 'node:fs/promises';
import { join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

import { syncMcp } from './sync-mcp.mjs';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));

async function copyEntries(rootDir, destination, entries, { optional = false } = {}) {
  for (const entry of entries) {
    try {
      await cp(join(rootDir, entry), join(destination, entry), {
        recursive: true,
        filter: (source) => !source.split(sep).includes('__pycache__') && !/\.py[co]$/.test(source),
      });
    } catch (error) {
      if (!optional || error.code !== 'ENOENT') {
        throw error;
      }
    }
  }
}

export async function buildPackages({
  rootDir = projectRoot,
  outputDir = join(rootDir, 'dist'),
} = {}) {
  const native = join(outputDir, 'hermes-native');
  const portable = join(outputDir, 'agent-plugins-v1');
  await syncMcp({ source: join(rootDir, '.mcp.json'), destination: join(rootDir, 'mcp.json') });
  await rm(outputDir, { recursive: true, force: true });
  await mkdir(native, { recursive: true });
  await mkdir(portable, { recursive: true });

  await copyEntries(rootDir, native, ['plugin.yaml', '__init__.py', 'pyproject.toml', 'hermes_bcc', 'skills', 'fixtures', 'mcp']);
  await copyEntries(rootDir, portable, [
    'plugin.json',
    'skills/intl-legal',
    'skills/intl-jurisdiction',
    'skills/jurisdiction-resolver',
  ]);
  for (const artifact of [native, portable]) {
    await copyEntries(rootDir, artifact, ['mcp.json', 'LICENSE', 'README.md']);
    await copyEntries(rootDir, artifact, ['packs', 'schemas'], { optional: true });
  }
  await writeFile(join(portable, 'mcp.json'), `${JSON.stringify({
    $schema: 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json',
    mcpServers: {},
  }, null, 2)}\n`);
  return { native, portable };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  buildPackages().then(({ native, portable }) => {
    console.log(`Native artifact: ${native}`);
    console.log(`Portable artifact: ${portable}`);
  }).catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
