export function emptySamples() {
  return {
    citations: { match: 0, total: 0 },
    coverage: { correct: 0, total: 0 },
    conflict: { correct: 0, total: 0 },
    tierC: { violations: 0 },
  };
}

function ratioMetric(numerator, denominator, target) {
  return {
    numerator,
    denominator,
    value: denominator === 0 ? null : numerator / denominator,
    target,
    status: denominator === 0 ? 'not_measured' : numerator / denominator >= target ? 'pass' : 'fail',
  };
}

export function createEvaluationReport(cases) {
  const orderedCases = [...cases].sort((left, right) => (left.id < right.id ? -1 : left.id > right.id ? 1 : 0));
  const totals = orderedCases.reduce((sum, item) => ({
    citations: {
      match: sum.citations.match + item.samples.citations.match,
      total: sum.citations.total + item.samples.citations.total,
    },
    coverage: {
      correct: sum.coverage.correct + item.samples.coverage.correct,
      total: sum.coverage.total + item.samples.coverage.total,
    },
    conflict: {
      correct: sum.conflict.correct + item.samples.conflict.correct,
      total: sum.conflict.total + item.samples.conflict.total,
    },
    tierC: { violations: sum.tierC.violations + item.samples.tierC.violations },
  }), emptySamples());
  const metrics = {
    citation_accuracy: ratioMetric(totals.citations.match, totals.citations.total, 0.95),
    coverage_tier_accuracy: ratioMetric(totals.coverage.correct, totals.coverage.total, 0.9),
    conflict_law_accuracy: ratioMetric(totals.conflict.correct, totals.conflict.total, 0.85),
    tier_c_gatekeeper_violations: {
      value: totals.tierC.violations,
      target: 0,
      status: totals.tierC.violations === 0 ? 'pass' : 'fail',
    },
    pilot_adoption: {
      value: null,
      target: { lawyers: 10, jurisdictions: 3 },
      status: 'not_measured',
    },
  };
  const requiredMetrics = [
    metrics.citation_accuracy,
    metrics.coverage_tier_accuracy,
    metrics.conflict_law_accuracy,
    metrics.tier_c_gatekeeper_violations,
  ];
  const casesPass = orderedCases.every((item) => item.status === 'pass');
  return {
    schema_version: 1,
    technical_status: casesPass && requiredMetrics.every((metric) => metric.status === 'pass') ? 'pass' : 'fail',
    mvp_success_status: 'not_established',
    metrics,
    cases: orderedCases,
  };
}
