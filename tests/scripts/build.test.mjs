import assert from 'node:assert/strict';
import { access, mkdir, mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { constants } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

import { buildPackages } from '../../scripts/build.mjs';

async function exists(path) {
  try {
    await access(path, constants.F_OK);
    return true;
  } catch {
    return false;
  }
}

test('buildPackages creates isolated native and portable artifacts', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-build-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const rootDir = join(directory, 'source');
  const outputDir = join(directory, 'dist');
  const files = {
    'plugin.yaml': 'name: bettercallclaude-international\n',
    'plugin.json': JSON.stringify({
      $schema: 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
      name: 'bettercallclaude-international',
    }),
    '__init__.py': 'from hermes_bcc.registration import register\n',
    'pyproject.toml': '[project]\nname = "bettercallclaude-international"\n',
    'LICENSE': 'GNU AFFERO GENERAL PUBLIC LICENSE\n',
    'README.md': '# Fixture\n',
    '.mcp.json': JSON.stringify({
      mcpServers: {
        'fedlex-sparql': {
          type: 'http',
          url: 'https://mcp.bettercallclaude.ch/fedlex-sparql/mcp',
        },
      },
    }),
    'hermes_bcc/__init__.py': '',
    'hermes_bcc/registration.py': 'def register(ctx):\n    pass\n',
    'hermes_bcc/__pycache__/cached.pyc': 'cached',
    'skills/intl-legal/SKILL.md': '---\nname: intl-legal\n---\n',
    'skills/intl-orchestrator/SKILL.md': '---\nname: intl-orchestrator\n---\n',
    'skills/intl-jurisdiction/SKILL.md': '---\nname: intl-jurisdiction\n---\n',
    'skills/jurisdiction-resolver/SKILL.md': '---\nname: jurisdiction-resolver\n---\n',
    'skills/intl-summarizer/SKILL.md': '---\nname: intl-summarizer\n---\n',
    'packs/de/SKILL.md': '---\nname: pack-de\n---\n',
    'schemas/source-record.schema.json': '{"type":"object"}\n',
    'fixtures/uc2/pipeline.json': '{"case_id":"uc2"}\n',
    'mcp/sources.json': '{"version":"0.1","sources":[]}\n',
    'mcp/sources.schema.json': '{"type":"object"}\n',
  };
  for (const [path, content] of Object.entries(files)) {
    const destination = join(rootDir, path);
    await mkdir(join(destination, '..'), { recursive: true });
    await writeFile(destination, content);
  }
  await mkdir(join(outputDir, 'hermes-native'), { recursive: true });
  await writeFile(join(outputDir, 'hermes-native', 'stale.txt'), 'stale');

  await buildPackages({ rootDir, outputDir });

  const native = join(outputDir, 'hermes-native');
  const portable = join(outputDir, 'agent-plugins-v1');
  assert.equal(await exists(join(native, 'plugin.yaml')), true);
  assert.equal(await exists(join(native, '__init__.py')), true);
  assert.equal(await exists(join(native, 'hermes_bcc', 'registration.py')), true);
  assert.equal(await exists(join(native, 'hermes_bcc', '__pycache__')), false);
  assert.equal(await exists(join(native, 'plugin.json')), false);
  assert.equal(await exists(join(native, 'stale.txt')), false);
  assert.equal(await exists(join(portable, 'plugin.json')), true);
  assert.equal(await exists(join(portable, 'plugin.yaml')), false);
  assert.equal(await exists(join(portable, '__init__.py')), false);
  assert.equal(await exists(join(portable, 'hermes_bcc')), false);
  assert.equal(await exists(join(native, 'fixtures', 'uc2', 'pipeline.json')), true);
  assert.equal(await exists(join(portable, 'fixtures')), false);
  assert.equal(await exists(join(native, 'skills', 'intl-orchestrator', 'SKILL.md')), true);
  assert.equal(await exists(join(portable, 'skills', 'intl-orchestrator')), false);
  assert.deepEqual((await readdir(join(portable, 'skills'))).sort(), [
    'intl-jurisdiction',
    'intl-legal',
    'jurisdiction-resolver',
  ]);
  for (const artifact of [native, portable]) {
    assert.equal(await exists(join(artifact, 'LICENSE')), true);
    assert.equal(await readFile(join(artifact, 'LICENSE'), 'utf8'), files.LICENSE);
    assert.equal(await readFile(join(artifact, 'README.md'), 'utf8'), files['README.md']);
    assert.equal(await readFile(join(artifact, 'skills', 'intl-legal', 'SKILL.md'), 'utf8'), files['skills/intl-legal/SKILL.md']);
    assert.equal(await readFile(join(artifact, 'packs', 'de', 'SKILL.md'), 'utf8'), files['packs/de/SKILL.md']);
    assert.equal(await readFile(join(artifact, 'schemas', 'source-record.schema.json'), 'utf8'), files['schemas/source-record.schema.json']);
    assert.equal(JSON.parse(await readFile(join(artifact, 'mcp.json'), 'utf8')).$schema,
      'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json');
  }
  const nativeMcp = JSON.parse(await readFile(join(native, 'mcp.json'), 'utf8'));
  const portableMcp = JSON.parse(await readFile(join(portable, 'mcp.json'), 'utf8'));
  assert.equal(nativeMcp.mcpServers['fedlex-sparql'].type, 'http');
  assert.deepEqual(portableMcp.mcpServers, {});
  assert.equal(await exists(join(native, 'mcp', 'sources.json')), true);
  assert.equal(await readFile(join(native, 'mcp', 'sources.json'), 'utf8'), files['mcp/sources.json']);
  assert.equal(await exists(join(portable, 'mcp')), false);
});
