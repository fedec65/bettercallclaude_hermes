import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'yaml';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));

async function evaluate(caseId) {
  if (!/^[a-z0-9-]+$/.test(caseId)) {
    throw new Error(`Invalid golden case '${caseId}'`);
  }
  const goldenPath = join(projectRoot, 'tests', 'golden', `${caseId}.yaml`);
  let golden;
  try {
    golden = parse(await readFile(goldenPath, 'utf8'));
  } catch (error) {
    if (error.code === 'ENOENT') {
      throw new Error(`Golden case '${caseId}' not found`);
    }
    throw error;
  }
  const fixture = JSON.parse(await readFile(join(projectRoot, golden.fixture), 'utf8'));
  const stages = new Map(fixture.stages.map((stage) => [stage.id, stage.payload]));
  const deliverable = structuredClone(stages.get('deliverable'));
  const conflict = stages.get('conflict');
  deliverable.conflict_of_laws = structuredClone(conflict);
  deliverable.sources = fixture.stages
    .filter((stage) => stage.contract === 'SourceRecord')
    .map((stage) => structuredClone(stage.payload));
  const gatekeeper = stages.get('gatekeeper');
  const citation = stages.get('citation');
  const expected = golden.expected;

  assert.equal(golden.id, caseId);
  assert.equal(deliverable.contract, expected.final_contract);
  assert.deepEqual(
    Object.fromEntries(deliverable.jurisdiction_table.map((row) => [row.code, row.coverage_tier])),
    expected.coverage,
  );
  assert.deepEqual(
    [...new Set(conflict.applicable_law.map((item) => item.result))],
    expected.conflict_results,
  );
  assert.equal(gatekeeper.delivery_allowed, expected.gatekeeper_delivery_allowed);
  assert.equal(citation.delivery_allowed, expected.citation_delivery_allowed);
  assert.equal(citation.summary.match, expected.citation_match);
  assert.deepEqual(
    fixture.stages
      .filter((stage) => stage.contract === 'SourceRecord')
      .map((stage) => stage.payload.id),
    expected.source_ids,
  );
  assert.deepEqual(deliverable.conflict_of_laws, conflict);
  assert.deepEqual(
    deliverable.sources.map((source) => source.id),
    expected.source_ids,
  );
  const schema = JSON.parse(
    await readFile(join(projectRoot, 'schemas', 'deliverable.schema.json'), 'utf8'),
  );
  const validation = spawnSync('python3', ['-c', [
    'import json, sys',
    'from jsonschema.validators import validator_for',
    'data = json.load(sys.stdin)',
    'validator_for(data["schema"])(data["schema"]).validate(data["payload"])',
  ].join('; ')], {
    input: JSON.stringify({ payload: deliverable, schema }),
    encoding: 'utf8',
  });
  if (validation.status !== 0) {
    throw new Error(`Deliverable schema validation failed: ${validation.stderr}`);
  }
  if (citation.summary.mismatch > 0 || citation.summary.unverified > 0) {
    throw new Error('Citation gate blocks delivery');
  }
  console.log(
    `${caseId.toUpperCase()} fixture PASS (review_status: ${golden.review_status}; sources=${deliverable.sources.length}; conflict=validated)`,
  );
}

const args = process.argv.slice(2);
const caseId = args[0] === '--case' ? args[1] : undefined;
if (!caseId) {
  console.error('Usage: npm run eval -- --case <id>');
  process.exitCode = 1;
} else {
  evaluate(caseId).catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
