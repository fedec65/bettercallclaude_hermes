import assert from 'node:assert/strict';
import test from 'node:test';

import { createEvaluationReport, emptySamples } from '../../scripts/lib/evaluation.mjs';

function caseWith(samples) {
  return {
    id: 'synthetic',
    kind: 'pipeline',
    review_status: 'approved',
    status: 'pass',
    samples: { ...emptySamples(), ...samples },
  };
}

test('metric aggregation calculates exact ratios and violation counts', () => {
  const report = createEvaluationReport([
    caseWith({
      citations: { match: 19, total: 20 },
      coverage: { correct: 9, total: 10 },
      conflict: { correct: 1, total: 1 },
      tierC: { violations: 0 },
    }),
  ]);

  assert.equal(report.technical_status, 'pass');
  assert.equal(report.mvp_success_status, 'not_established');
  assert.equal(report.metrics.citation_accuracy.value, 0.95);
  assert.equal(report.metrics.coverage_tier_accuracy.value, 0.9);
  assert.equal(report.metrics.conflict_law_accuracy.value, 1);
  assert.equal(report.metrics.tier_c_gatekeeper_violations.value, 0);
  assert.equal(report.metrics.pilot_adoption.status, 'not_measured');
});

test('metric aggregation fails thresholds and never turns empty samples into 100 percent', () => {
  const empty = createEvaluationReport([caseWith({})]);
  assert.equal(empty.technical_status, 'fail');
  assert.equal(empty.metrics.citation_accuracy.status, 'not_measured');
  assert.equal(empty.metrics.citation_accuracy.value, null);

  const failing = createEvaluationReport([
    caseWith({
      citations: { match: 18, total: 20 },
      coverage: { correct: 8, total: 10 },
      conflict: { correct: 0, total: 2 },
      tierC: { violations: 2 },
    }),
  ]);
  assert.equal(failing.technical_status, 'fail');
  assert.equal(failing.metrics.citation_accuracy.value, 0.9);
  assert.equal(failing.metrics.coverage_tier_accuracy.value, 0.8);
  assert.equal(failing.metrics.conflict_law_accuracy.value, 0);
  assert.equal(failing.metrics.tier_c_gatekeeper_violations.value, 2);
});

test('case output is sorted without mutating the caller array', () => {
  const cases = [
    { ...caseWith({}), id: 'z-last' },
    { ...caseWith({}), id: 'a-first' },
  ];
  const report = createEvaluationReport(cases);
  assert.deepEqual(report.cases.map((item) => item.id), ['a-first', 'z-last']);
  assert.deepEqual(cases.map((item) => item.id), ['z-last', 'a-first']);
});
