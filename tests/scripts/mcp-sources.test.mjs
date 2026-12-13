import assert from 'node:assert/strict';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

import { validateMcpSources } from '../../scripts/lib/mcp-sources.mjs';

async function write(root, path, content) {
  const destination = join(root, path);
  await mkdir(join(destination, '..'), { recursive: true });
  await writeFile(destination, typeof content === 'string' ? content : JSON.stringify(content));
}

function validSource(overrides = {}) {
  return {
    id: 'example-source',
    role: 'national_legal',
    jurisdictions: ['de'],
    capabilities: ['legislation'],
    transport: 'http',
    endpoint_url: 'https://example.invalid/mcp',
    authentication: { type: 'none' },
    allowed_tools: null,
    bundle_status: 'candidate',
    technical_review: 'unverified',
    legal_review: 'pending_jurist',
    evidence_role: 'primary_law',
    provider: 'Example provider',
    provenance: 'https://example.invalid/docs',
    coverage: 'Candidate coverage note.',
    ...overrides,
  };
}

async function temporaryRoot(t, sources) {
  const root = await mkdtemp(join(tmpdir(), 'bcc-mcp-sources-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  await write(root, 'mcp/sources.schema.json', JSON.stringify({
    $schema: 'https://json-schema.org/draft/2020-12/schema',
    type: 'object',
    additionalProperties: false,
    required: ['version', 'sources'],
    properties: {
      version: { const: '0.1' },
      sources: { type: 'array', items: { $ref: '#/$defs/source' } },
    },
    $defs: {
      source: {
        type: 'object',
        additionalProperties: false,
        required: [
          'id', 'role', 'jurisdictions', 'capabilities', 'transport', 'endpoint_url',
          'authentication', 'allowed_tools', 'bundle_status', 'technical_review',
          'legal_review', 'evidence_role', 'provider', 'provenance', 'coverage',
        ],
        properties: {
          id: { type: 'string', pattern: '^[a-z0-9][a-z0-9-]*[a-z0-9]$' },
          role: { enum: ['national_legal', 'auxiliary', 'method_library'] },
          jurisdictions: {
            type: 'array',
            minItems: 1,
            items: { type: 'string', pattern: '^([a-z]{2}(-[a-z]{2})?|\\*)$' },
          },
          capabilities: {
            type: 'array',
            minItems: 1,
            items: { enum: [
              'legislation', 'case_law', 'official_gazette', 'treaty',
              'legal_commentary', 'citation', 'citation_verification',
              'sports_arbitration',
              'sanctions_screening', 'entity_lookup', 'method_search',
              'method_retrieval', 'template_search',
            ] },
          },
          transport: { const: 'http' },
          endpoint_url: { type: ['string', 'null'], pattern: '^https://' },
          authentication: {
            type: 'object',
            additionalProperties: false,
            required: ['type'],
            properties: {
              type: { enum: ['none', 'api_key', 'bearer_token', 'oauth', 'operator'] },
              scope: { type: 'string' },
            },
          },
          allowed_tools: { type: ['array', 'null'], items: { type: 'string' }, uniqueItems: true },
          bundle_status: { enum: ['candidate', 'packaged'] },
          technical_review: { enum: ['unverified', 'verified'] },
          legal_review: { enum: ['pending_jurist', 'approved'] },
          evidence_role: { enum: ['primary_law', 'supporting', 'method_only'] },
          provider: { type: 'string', minLength: 1 },
          provenance: { type: 'string', pattern: '^https://' },
          coverage: { type: 'string', minLength: 1 },
        },
      },
    },
  }));
  await write(root, 'mcp/sources.json', { version: '0.1', sources });
  await write(root, 'mcp.json', {
    $schema: 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json',
    mcpServers: {},
  });
  return root;
}

test('validateMcpSources accepts an unreviewed candidate outside release mode', async (t) => {
  const root = await temporaryRoot(t, [validSource()]);
  assert.deepEqual(await validateMcpSources(root), []);
  const releaseErrors = await validateMcpSources(root, { release: true });
  assert.ok(releaseErrors.some((error) => /pending_jurist/.test(error)));
});

test('validateMcpSources requires packaged endpoint coherence and unique IDs', async (t) => {
  const root = await temporaryRoot(t, [
    validSource({ id: 'duplicate', bundle_status: 'packaged', technical_review: 'verified', legal_review: 'approved' }),
    validSource({ id: 'duplicate', bundle_status: 'packaged', technical_review: 'verified', legal_review: 'approved' }),
  ]);
  const errors = await validateMcpSources(root);
  assert.ok(errors.some((error) => /duplicate.*duplicate/.test(error)));
  assert.ok(errors.some((error) => /packaged.*missing from mcp.json/.test(error)));
});

test('validateMcpSources rejects runtime servers missing from the registry', async (t) => {
  const root = await temporaryRoot(t, [validSource({ id: 'candidate-only' })]);
  const mcp = JSON.parse(await readFile(join(root, 'mcp.json'), 'utf8'));
  mcp.mcpServers['packaged-only'] = { type: 'http', url: 'https://example.invalid/mcp' };
  await write(root, 'mcp.json', mcp);

  const errors = await validateMcpSources(root);
  assert.ok(errors.some((error) => /packaged-only.*registry/.test(error)));
});

const CANDIDATE_IDS = [
  'lawstronaut',
  'courtlistener',
  'openlaw',
  'legifrance-judilibre',
  'german-federal-law',
  'govinfo',
  'opensanctions',
  'gleif',
  'dutch-law',
];

test('project candidates stay out of packaged endpoints and remain technically unverified', async (t) => {
  const root = fileURLToPath(new URL('../..', import.meta.url));
  const registry = JSON.parse(await readFile(join(root, 'mcp', 'sources.json'), 'utf8'));
  const mcp = JSON.parse(await readFile(join(root, 'mcp.json'), 'utf8'));
  const byId = new Map(registry.sources.map((source) => [source.id, source]));

  for (const id of CANDIDATE_IDS) {
    const source = byId.get(id);
    assert.ok(source, `Missing candidate ${id}`);
    assert.equal(source.bundle_status, 'candidate');
    assert.equal(source.technical_review, 'unverified');
    assert.equal(source.legal_review, 'approved');
    assert.equal(mcp.mcpServers[id], undefined, `${id} must not be packaged`);
  }
  const releaseErrors = await validateMcpSources(root, { release: true });
  assert.ok(CANDIDATE_IDS.every((id) => !releaseErrors.some((error) => error.includes(id))));
});
