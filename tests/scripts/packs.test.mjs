import assert from 'node:assert/strict';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

import { generateCoverage, validatePacks } from '../../scripts/lib/packs.mjs';

async function temporaryPack(t) {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-packs-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const root = join(directory, 'packs', 'de');
  const files = {
    'SKILL.md': [
      '---',
      'name: pack-de',
      'description: Germany routing and source pack. Do NOT use for unretrieved legal claims.',
      'metadata:',
      '  bcc:',
      '    jurisdiction: de',
      '    legal_family: civil_law',
      '    level: light',
      '    default_tier: B',
      '    languages: [de]',
      '    mcp_sources: []',
      '    reviewed_by: null',
      '    verified: 2026-12-06',
      '---',
      '<!-- UNREVIEWED -->',
      '',
    ].join('\n'),
  };
  for (const name of ['sources', 'courts', 'citation', 'procedure', 'privilege', 'glossary']) {
    files[`references/${name}.md`] = [
      `# ${name}`,
      'Source: https://www.gesetze-im-internet.de/',
      'verified: 2026-12-06',
      '<!-- UNREVIEWED -->',
      '',
    ].join('\n');
  }
  for (const [path, content] of Object.entries(files)) {
    const destination = join(root, path);
    await mkdir(join(destination, '..'), { recursive: true });
    await writeFile(destination, content);
  }
  return directory;
}

test('pack validation accepts explicit unreviewed content only outside release mode', async (t) => {
  const directory = await temporaryPack(t);
  assert.deepEqual(await validatePacks(directory), []);
  const errors = await validatePacks(directory, { release: true });
  assert.ok(errors.length > 0);
  assert.ok(errors.every((error) => /pack-de.*UNREVIEWED/.test(error)));
});

test('coverage generation is deterministic and uses pack metadata', async (t) => {
  const directory = await temporaryPack(t);
  const first = await generateCoverage(directory);
  const second = await generateCoverage(directory);
  assert.equal(first, second);
  const output = await readFile(join(directory, 'docs', 'coverage-matrix.md'), 'utf8');
  assert.match(output, /pack-de/);
  assert.match(output, /light/);
  assert.match(output, /B/);
  assert.match(output, /pending/);
  const bundled = await readFile(
    join(directory, 'skills', 'intl-coverage', 'references', 'coverage-matrix.md'),
    'utf8',
  );
  assert.equal(bundled, output);
});
