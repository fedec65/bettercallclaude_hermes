import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { cp, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

import {
  generateContractSchemas,
  validateContractSchemas,
  writeContractSchemas,
} from '../../scripts/lib/contracts.mjs';

const projectRoot = fileURLToPath(new URL('../..', import.meta.url));

const contractNames = [
  'MatterIntake',
  'JurisdictionResolution',
  'ConflictOfLawsAnalysis',
  'SourceRecord',
  'JurisdictionFinding',
  'AdversarialAssessment',
  'GatekeeperReport',
  'CitationVerification',
  'Deliverable',
  'AgentError',
  'CorporateAnalysis',
  'LitigationAssessment',
  'DataProtectionAssessment',
  'EmploymentAnalysis',
];

test('generateContractSchemas builds all documented JSON contracts', () => {
  const schemas = generateContractSchemas(projectRoot);
  assert.deepEqual([...schemas.keys()], contractNames);

  for (const name of contractNames) {
    const schema = schemas.get(name);
    assert.equal(schema.$schema, 'https://json-schema.org/draft/2020-12/schema');
    assert.equal(schema.type, 'object');
    assert.equal(schema.additionalProperties, true);
    if (name === 'SourceRecord') {
      assert.equal(schema.properties.contract, undefined);
      assert.equal(schema.properties.version, undefined);
    } else {
      assert.equal(schema.properties.contract.const, name);
      assert.equal(schema.properties.version.const, '0.1');
    }
    assert.deepEqual(schema.$defs.CoverageTier.enum, ['A', 'B', 'C']);
  }

  const resolution = schemas.get('JurisdictionResolution');
  assert.ok(resolution.required.includes('jurisdictions'));
  assert.equal(
    resolution.properties.jurisdictions.items.properties.coverage_tier_expected.$ref,
    '#/$defs/CoverageTier',
  );
  assert.equal(resolution.$defs.FactRef.pattern, '^F[1-9][0-9]*$');
  assert.equal(resolution.$defs.DocumentRef.pattern, '^D[1-9][0-9]*$');
  assert.deepEqual(
    resolution.properties.jurisdictions.items.properties.pack.properties.level.anyOf.map(
      (branch) => branch.const,
    ),
    ['deep', 'light', 'base', 'none'],
  );
  const registry = JSON.parse(readFileSync(join(projectRoot, 'mcp', 'sources.json'), 'utf8'));
  assert.deepEqual(
    resolution.properties.jurisdictions.items.properties.mcp_sources.items.enum,
    registry.sources
      .filter((source) => source.bundle_status === 'packaged')
      .map((source) => source.id)
      .sort(),
    'mcp_sources must enumerate exactly the packaged registry ids',
  );
});

test('generateContractSchemas preserves field requirements and local definitions', () => {
  const schemas = generateContractSchemas(projectRoot);
  assert.deepEqual(schemas.get('MatterIntake').required, [
    'contract',
    'version',
    'run_id',
    'agent',
    'created_at',
    'user_language',
    'privacy_mode',
    'intent',
    'question',
    'adverse_parties',
    'conflict_check',
  ]);

  const deliverable = schemas.get('Deliverable');
  assert.equal(deliverable.$defs.ConflictOfLawsAnalysis.type, 'object');
  assert.equal(deliverable.$defs.SourceRecord.type, 'object');
  assert.deepEqual(
    deliverable.properties.conflict_of_laws.anyOf,
    [
      { $ref: '#/$defs/ConflictOfLawsAnalysis' },
      { type: 'null' },
    ],
  );

  const citation = schemas.get('CitationVerification');
  assert.ok(
    !citation.properties.results.items.required.includes('section'),
    'section must stay optional on citation results',
  );
  assert.deepEqual(citation.properties.results.items.properties.section, {
    anyOf: [{ type: 'string' }, { type: 'null' }],
  });
  assert.ok(deliverable.required.includes('artifact_type'));
  assert.ok(deliverable.required.includes('open_placeholders'));
  assert.equal(deliverable.properties.open_places?.type, undefined);
  assert.equal(deliverable.properties.open_placeholders.type, 'array');
  assert.equal(deliverable.properties.open_placeholders.items.type, 'string');
});

test('validateContractSchemas detects drift from the contract document', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-contracts-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  await cp(
    join(projectRoot, 'docs', 'agent-contracts.md'),
    join(directory, 'docs', 'agent-contracts.md'),
    { recursive: true },
  );
  await cp(join(projectRoot, 'mcp', 'sources.json'), join(directory, 'mcp', 'sources.json'), {
    recursive: true,
  });

  await writeContractSchemas(directory);
  assert.deepEqual(await validateContractSchemas(directory), []);

  const schemaPath = join(directory, 'schemas', 'agent-error.schema.json');
  const original = await readFile(schemaPath, 'utf8');
  await writeFile(schemaPath, `${original}\n`);
  const errors = await validateContractSchemas(directory);
  assert.equal(errors.length, 1);
  assert.match(errors[0], /agent-error\.schema\.json.*not in sync/);
});
