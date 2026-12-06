import assert from 'node:assert/strict';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

import { validateManifests } from '../../scripts/lib/manifests.mjs';
import { validateSkills } from '../../scripts/lib/skills.mjs';

async function temporaryDirectory(t) {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-validation-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  return directory;
}

async function write(directory, path, content) {
  const destination = join(directory, path);
  await mkdir(join(destination, '..'), { recursive: true });
  await writeFile(destination, content);
}

test('validateSkills accepts a valid skill', async (t) => {
  const directory = await temporaryDirectory(t);
  await write(directory, 'skills/intl-legal/SKILL.md', [
    '---',
    'name: intl-legal',
    'description: Valid installation check.',
    '---',
    '# Skill',
    '',
  ].join('\n'));

  assert.deepEqual(await validateSkills(join(directory, 'skills')), []);
});

test('validateSkills reports a directory-name mismatch and missing description', async (t) => {
  const directory = await temporaryDirectory(t);
  await write(directory, 'skills/intl-legal/SKILL.md', [
    '---',
    'name: wrong-name',
    '---',
    '# Skill',
    '',
  ].join('\n'));

  const errors = await validateSkills(join(directory, 'skills'));
  assert.equal(errors.length, 2);
  assert.match(errors[0], /intl-legal.*wrong-name/);
  assert.match(errors[1], /description/);
});

test('validateManifests accepts matching native and portable manifests', async (t) => {
  const directory = await temporaryDirectory(t);
  await write(directory, 'plugin.yaml', [
    'name: bettercallclaude-international',
    'version: 0.1.0',
    'description: Native plugin',
    'requires_hermes: ">=0.21.6"',
    '',
  ].join('\n'));
  await write(directory, 'plugin.json', JSON.stringify({
    $schema: 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
    name: 'bettercallclaude-international',
    version: '0.1.0',
    description: 'Portable plugin',
  }));
  await write(directory, 'mcp.json', JSON.stringify({
    $schema: 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json',
    mcpServers: {},
  }));

  assert.deepEqual(await validateManifests(directory), []);
});

test('validateManifests rejects invalid portable fields with a supported schema', async (t) => {
  const directory = await temporaryDirectory(t);
  await write(directory, 'plugin.yaml', 'name: Invalid_Name\nversion: 0.1.0\n');
  await write(directory, 'plugin.json', JSON.stringify({
    $schema: 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
    name: 'Invalid_Name',
    version: '0.1.0',
    author: 'BetterCallClaude Associazione',
  }));
  await write(directory, 'mcp.json', JSON.stringify({
    $schema: 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json',
    mcpServers: {},
  }));

  const errors = await validateManifests(directory);
  assert.equal(errors.length, 2);
  assert.match(errors[0], /plugin\.json: name/);
  assert.match(errors[1], /plugin\.json: author must be an object/);
});

test('validateManifests reports version drift and an unsupported schema', async (t) => {
  const directory = await temporaryDirectory(t);
  await write(directory, 'plugin.yaml', 'name: bettercallclaude-international\nversion: 0.1.0\n');
  await write(directory, 'plugin.json', JSON.stringify({
    $schema: 'https://example.invalid/schema.json',
    name: 'bettercallclaude-international',
    version: '0.2.0',
  }));
  await write(directory, 'mcp.json', JSON.stringify({
    $schema: 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json',
    mcpServers: {},
  }));

  const errors = await validateManifests(directory);
  assert.equal(errors.length, 2);
  assert.match(errors[0], /schema/);
  assert.match(errors[1], /version.*0\.1\.0.*0\.2\.0/);
});
