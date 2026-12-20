import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdir, mkdtemp, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import Ajv2020 from 'ajv/dist/2020.js';
import { parse } from 'yaml';

import { buildPackages } from './build.mjs';
import { createEvaluationReport, emptySamples } from './lib/evaluation.mjs';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));

async function evaluateCatalog(golden, rootDir) {
  const temporaryDirectory = await mkdtemp(join(tmpdir(), 'bcc-mvp-catalog-'));
  try {
    const { portable } = await buildPackages({
      rootDir,
      outputDir: join(temporaryDirectory, 'dist'),
    });
    const skills = await readdir(join(rootDir, 'skills'));
    const packs = await readdir(join(rootDir, 'packs'));
    const nativeMcp = JSON.parse(await readFile(join(rootDir, 'mcp.json'), 'utf8'));
    const portableSkills = await readdir(join(portable, 'skills'));
    const portableMcp = JSON.parse(await readFile(join(portable, 'mcp.json'), 'utf8'));
    const expected = golden.expected;

    for (const skill of expected.native_skills) {
      assert.ok(skills.includes(skill), `Missing native skill ${skill}`);
    }
    for (const pack of expected.native_packs) {
      assert.ok(packs.includes(pack), `Missing native pack ${pack}`);
    }
    for (const server of expected.native_mcp) {
      assert.ok(nativeMcp.mcpServers[server], `Missing native MCP server ${server}`);
      assert.equal(nativeMcp.mcpServers[server].type, 'http');
    }
    assert.deepEqual(portableSkills.sort(), [...expected.portable_skills].sort());
    assert.deepEqual(Object.keys(portableMcp.mcpServers), expected.portable_mcp);
  } finally {
    await rm(temporaryDirectory, { recursive: true, force: true });
  }
  console.log(`${golden.id.toUpperCase()} fixture PASS (review_status: ${golden.review_status})`);
  return {
    id: golden.id,
    kind: 'catalog',
    review_status: golden.review_status,
    status: 'pass',
    samples: emptySamples(),
  };
}

async function evaluateSourceSelection(golden, rootDir) {
  const expected = golden.expected;
  const selectorScript = [
    'import json, sys',
    'from hermes_bcc.sources import select_sources',
    'print(json.dumps(select_sources(**json.load(sys.stdin)), ensure_ascii=False))',
  ].join('\n');
  const actual = await new Promise((resolve, reject) => {
    const child = spawn('python3', ['-c', selectorScript], { cwd: rootDir });
    child.stdout.setEncoding('utf8');
    child.stderr.setEncoding('utf8');
    let stdout = '';
    let stderr = '';
    const timer = setTimeout(() => {
      child.kill('SIGKILL');
      reject(new Error('source selector subprocess timed out after 30000 ms'));
    }, 30000);
    child.stdout.on('data', (data) => { stdout += data; });
    child.stderr.on('data', (data) => { stderr += data; });
    child.on('error', (error) => {
      clearTimeout(timer);
      reject(error);
    });
    child.on('close', (code) => {
      clearTimeout(timer);
      if (code !== 0) {
        reject(new Error(`source selector exited ${code}: ${stderr || stdout}`));
        return;
      }
      try {
        resolve(JSON.parse(stdout));
      } catch (error) {
        reject(new Error(`source selector returned invalid JSON: ${stdout}`));
      }
    });
    child.stdin.write(JSON.stringify(expected.request));
    child.stdin.end();
  });

  for (const [jurisdiction, sourceIds] of Object.entries(expected.configured)) {
    assert.deepEqual(
      actual.jurisdiction_status[jurisdiction]?.source_ids?.sort(),
      [...sourceIds].sort(),
    );
    assert.equal(actual.jurisdiction_status[jurisdiction]?.state, 'configured');
  }
  for (const [jurisdiction, sourceIds] of Object.entries(expected.candidates)) {
    assert.deepEqual(
      actual.jurisdiction_status[jurisdiction]?.candidate_ids?.sort(),
      [...sourceIds].sort(),
    );
    assert.equal(actual.jurisdiction_status[jurisdiction]?.state, 'candidate');
  }
  assert.deepEqual(
    actual.unavailable.map((item) => item.jurisdiction).sort(),
    [...expected.unavailable].sort(),
  );
  assert.deepEqual(
    actual.method_candidates.map((source) => source.id).sort(),
    [...expected.method_candidates].sort(),
  );
  assert.deepEqual(
    actual.method_sources.map((source) => source.id).sort(),
    [...(expected.method_sources ?? [])].sort(),
  );
  console.log(`${golden.id.toUpperCase()} fixture PASS (review_status: ${golden.review_status})`);
  return {
    id: golden.id,
    kind: 'source-selection',
    review_status: golden.review_status,
    status: 'pass',
    samples: emptySamples(),
  };
}

async function evaluatePipeline(caseId, golden, rootDir) {
  const fixture = JSON.parse(await readFile(join(rootDir, golden.fixture), 'utf8'));
  const stageAjv = new Ajv2020({ allErrors: true, strict: false, validateFormats: false });
  for (const stage of fixture.stages) {
    const kebab = stage.contract
      .replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`)
      .replace(/^-/, '');
    let stageSchema;
    try {
      stageSchema = JSON.parse(await readFile(join(rootDir, 'schemas', `${kebab}.schema.json`), 'utf8'));
    } catch {
      continue;
    }
    const validateStage = stageAjv.compile(stageSchema);
    if (!validateStage(stage.payload)) {
      throw new Error(
        `${caseId}: stage '${stage.id}' failed ${stage.contract} schema validation: ${JSON.stringify(validateStage.errors)}`,
      );
    }
  }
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
  const conflictIsEligible = Object.hasOwn(expected, 'conflict_results');
  const actualConflictResults = [...new Set(conflict.applicable_law.map((item) => item.result))].sort();
  if (conflictIsEligible) {
    assert.ok(Array.isArray(expected.conflict_results), 'expected.conflict_results must be an array');
    assert.deepEqual(actualConflictResults, [...expected.conflict_results].sort());
  }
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
    await readFile(join(rootDir, 'schemas', 'deliverable.schema.json'), 'utf8'),
  );
  const ajv = new Ajv2020({ allErrors: true, strict: false, validateFormats: false });
  const validate = ajv.compile(schema);
  if (!validate(deliverable)) {
    throw new Error(`Deliverable schema validation failed: ${JSON.stringify(validate.errors)}`);
  }
  if (citation.summary.mismatch > 0 || citation.summary.unverified > 0) {
    throw new Error('Citation gate blocks delivery');
  }

  const gatedClaims = new Set(
    gatekeeper.flags.map((flag) => `${flag.jurisdiction}:${flag.claim_ref}`),
  );
  const tierCViolations = fixture.stages
    .filter((stage) => stage.contract === 'JurisdictionFinding' && stage.payload.coverage_tier === 'C')
    .flatMap((stage) => stage.payload.claims
      .filter((claim) => !gatedClaims.has(`${stage.payload.jurisdiction}:${claim.id}`))
      .map((claim) => `${stage.payload.jurisdiction}:${claim.id}`));
  assert.deepEqual(tierCViolations, [], 'Tier C claims require matching gatekeeper flags');
  const coverageByCode = Object.fromEntries(
    deliverable.jurisdiction_table.map((row) => [row.code, row.coverage_tier]),
  );
  const coverageCorrect = Object.entries(expected.coverage)
    .filter(([code, tier]) => coverageByCode[code] === tier).length;

  console.log(
    `${caseId.toUpperCase()} fixture PASS (review_status: ${golden.review_status}; sources=${deliverable.sources.length}; conflict=${conflictIsEligible ? 'validated' : 'not-applicable'})`,
  );

  return {
    id: caseId,
    kind: 'pipeline',
    review_status: golden.review_status,
    status: 'pass',
    samples: {
      citations: {
        match: citation.results.filter((result) => result.status === 'MATCH').length,
        total: citation.results.length,
      },
      coverage: { correct: coverageCorrect, total: Object.keys(expected.coverage).length },
      conflict: {
        correct: conflictIsEligible ? 1 : 0,
        total: conflictIsEligible ? 1 : 0,
      },
      tierC: { violations: tierCViolations.length },
    },
  };
}

const firmGateHarness = [
  'import copy, json, os, sys',
  'from pathlib import Path',
  'try:',
  '    import jsonschema  # noqa: F401',
  'except ImportError:',
  '    sys.stderr.write(',
  '        "firm-gate evaluation requires the Python package `jsonschema`"',
  '        " (pip install jsonschema).\\n"',
  '    )',
  '    raise SystemExit(2)',
  'from hermes_bcc.delivery import delivery_guard',
  'from hermes_bcc.matter import matter_store',
  'from hermes_bcc.research import research_query',
  '',
  'scenario = json.load(sys.stdin)',
  'matter_root = Path(os.environ["BCC_MATTER_DIR"])',
  'for matter_id, matter in scenario.get("existing_matters", {}).items():',
  '    (matter_root / f"{matter_id}.matter.json").write_text(json.dumps(matter), encoding="utf-8")',
  '',
  'new_id = scenario["new_matter_id"]',
  'matter_store({"operation": "open", "matter_id": new_id, "run_id": scenario["run_id"]})',
  'recorded = json.loads(matter_store({',
  '    "operation": "record", "matter_id": new_id, "run_id": scenario["run_id"],',
  '    "section": "intake",',
  '    "entry": {',
  '        "parties": scenario["parties"],',
  '        "adverse_parties": scenario["adverse_parties"],',
  '    },',
  '}))',
  '',
  'class ResearchContext:',
  '    def get_config(self, key, default=None):',
  '        return default',
  '    def call_mcp(self, server, tool, arguments=None, **kwargs):',
  '        return {"ok": True, "result": {"records": []}}',
  '',
  'research = json.loads(research_query(ResearchContext(), {',
  '    "source": "fedlex-sparql", "tool": "get_article",',
  '    "arguments": {"query": "characteristic performance"},',
  '    "privacy_review": {"status": "public", "confirmed_no_client_data": True},',
  '    "run_id": scenario["run_id"], "matter_id": new_id,',
  '}))',
  '',
  'def build_args(delivery_args):',
  '    base = delivery_args.get("base")',
  '    if base in {"uc2", "uc2-practice"}:',
  '        fixture = json.loads(Path("fixtures/uc2/pipeline.json").read_text(encoding="utf-8"))',
  '        stages = {stage["id"]: stage["payload"] for stage in fixture["stages"]}',
  '        args = {',
  '            "deliverable": copy.deepcopy(stages["deliverable"]),',
  '            "findings": [copy.deepcopy(stages["finding-ch"]), copy.deepcopy(stages["finding-fr"])],',
  '            "gatekeeper": copy.deepcopy(stages["gatekeeper"]),',
  '            "citation": copy.deepcopy(stages["citation"]),',
  '        }',
  '        args["deliverable"]["conflict_of_laws"] = copy.deepcopy(stages["conflict"])',
  '        args["deliverable"]["sources"] = [',
  '            copy.deepcopy(stages[key])',
  '            for key in ("source-ldip", "source-rome-i",',
  '                        "source-lugano-jurisdiction", "source-lugano-enforcement")',
  '        ]',
  '        if base == "uc2-practice":',
  '            args["practice"] = [scenario["practice_contract"]]',
  '            args["citation"]["results"].extend(scenario["extra_citation_results"])',
  '            args["citation"]["summary"]["match"] += len(scenario["extra_citation_results"])',
  '        return args',
  '    return json.loads(json.dumps(delivery_args["args"]))',
  '',
  'deliveries = []',
  'for delivery_args in scenario["delivery_runs"]:',
  '    for approval in delivery_args.get("approvals", []):',
  '        matter_store({',
  '            "operation": "record", "matter_id": new_id, "run_id": scenario["run_id"],',
  '            "section": "supervision", "entry": approval,',
  '        })',
  '    args = build_args(delivery_args)',
  '    args["matter_id"] = new_id',
  '    deliveries.append(json.loads(delivery_guard(args)))',
  '',
  'print(json.dumps({',
  '    "conflict_check": recorded["matter"]["conflict_check"],',
  '    "research_success": research.get("success", False),',
  '    "deliveries": deliveries,',
  '}))',
].join('\n');

const documentPipelineHarness = [
  'import copy, json, sys',
  'from pathlib import Path',
  'try:',
  '    import jsonschema  # noqa: F401',
  'except ImportError:',
  '    sys.stderr.write(',
  '        "document-pipeline evaluation requires the Python package `jsonschema`"',
  '        " (pip install jsonschema).\\n"',
  '    )',
  '    raise SystemExit(2)',
  'from hermes_bcc.delivery import delivery_guard',
  '',
  'scenario = json.load(sys.stdin)',
  'fixture = json.loads(Path("fixtures/uc2/pipeline.json").read_text(encoding="utf-8"))',
  'stages = {stage["id"]: stage["payload"] for stage in fixture["stages"]}',
  '',
  'deliverable = copy.deepcopy(stages["deliverable"])',
  'deliverable["conflict_of_laws"] = copy.deepcopy(stages["conflict"])',
  'deliverable["sources"] = [',
  '    copy.deepcopy(stages[key])',
  '    for key in ("source-ldip", "source-rome-i",',
  '                "source-lugano-jurisdiction", "source-lugano-enforcement")',
  ']',
  'deliverable.update(copy.deepcopy(scenario["deliverable_overrides"]))',
  '',
  'base = copy.deepcopy(stages["citation"])',
  'for extra in scenario["extra_citation_results"]:',
  '    base["results"].append(copy.deepcopy(extra))',
  '',
  'def summarize(citation):',
  '    results = citation["results"]',
  '    citation["summary"] = {',
  '        "match": sum(r["status"] == "MATCH" for r in results),',
  '        "partial": sum(r["status"] == "PARTIAL" for r in results),',
  '        "mismatch": sum(r["status"] == "MISMATCH" for r in results),',
  '        "unverified": sum(r["status"] == "UNVERIFIED" for r in results),',
  '    }',
  '',
  'args = {',
  '    "deliverable": deliverable,',
  '    "findings": [copy.deepcopy(stages["finding-ch"]), copy.deepcopy(stages["finding-fr"])],',
  '    "gatekeeper": copy.deepcopy(stages["gatekeeper"]),',
  '}',
  'deliveries = []',
  'for run in scenario["delivery_runs"]:',
  '    citation = copy.deepcopy(base)',
  '    for flip in run.get("flips", []):',
  '        for result in citation["results"]:',
  '            if result["claim_ref"] == flip["claim_ref"]:',
  '                result["status"] = flip["status"]',
  '    summarize(citation)',
  '    deliveries.append(json.loads(delivery_guard({**args, "citation": citation})))',
  '',
  'print(json.dumps({"deliveries": deliveries}))',
].join('\n');

async function evaluateFirmGate(golden, rootDir) {
  const scenario = JSON.parse(await readFile(join(rootDir, golden.fixture), 'utf8'));
  const expected = golden.expected;
  const temporaryDirectory = await mkdtemp(join(tmpdir(), 'bcc-firm-gate-'));
  let actual;
  try {
    actual = await new Promise((resolvePromise, reject) => {
      const child = spawn('python3', ['-c', firmGateHarness], {
        cwd: rootDir,
        env: {
          ...process.env,
          BCC_MATTER_DIR: temporaryDirectory,
          BCC_ATTORNEYS: 'responsible-attorney',
        },
      });
      child.stdout.setEncoding('utf8');
      child.stderr.setEncoding('utf8');
      let stdout = '';
      let stderr = '';
      const timer = setTimeout(() => {
        child.kill('SIGKILL');
        reject(new Error('firm-gate harness timed out after 30000 ms'));
      }, 30000);
      child.stdout.on('data', (data) => { stdout += data; });
      child.stderr.on('data', (data) => { stderr += data; });
      child.on('error', (error) => { clearTimeout(timer); reject(error); });
      child.on('close', (code) => {
        clearTimeout(timer);
        if (code !== 0) {
          reject(new Error(`firm-gate harness exited ${code}: ${stderr || stdout}`));
          return;
        }
        try {
          resolvePromise(JSON.parse(stdout));
        } catch (error) {
          reject(new Error(`firm-gate harness returned invalid JSON: ${stdout}`));
        }
      });
      child.stdin.write(JSON.stringify(scenario));
      child.stdin.end();
    });
  } finally {
    await rm(temporaryDirectory, { recursive: true, force: true });
  }

  assert.equal(actual.conflict_check, expected.conflict_check);
  assert.equal(actual.research_success, expected.research_success);
  assert.deepEqual(
    actual.deliveries.map((delivery) => delivery.delivery_allowed),
    expected.delivery_allowed,
  );
  if (expected.error_contains) {
    assert.ok(
      actual.deliveries.some(
        (delivery) => (delivery.errors ?? []).some((error) => error.includes(expected.error_contains)),
      ),
      `expected an error containing ${expected.error_contains}`,
    );
  }
  console.log(`${golden.id.toUpperCase()} fixture PASS (review_status: ${golden.review_status})`);
  return {
    id: golden.id,
    kind: 'firm-gate',
    review_status: golden.review_status,
    status: 'pass',
    samples: emptySamples(),
  };
}

async function evaluateDocumentPipeline(golden, rootDir) {
  const scenario = JSON.parse(await readFile(join(rootDir, golden.fixture), 'utf8'));
  const expected = golden.expected;
  const temporaryDirectory = await mkdtemp(join(tmpdir(), 'bcc-document-'));
  let actual;
  try {
    actual = await new Promise((resolvePromise, reject) => {
      const child = spawn('python3', ['-c', documentPipelineHarness], {
        cwd: rootDir,
        env: { ...process.env, BCC_MATTER_DIR: temporaryDirectory },
      });
      child.stdout.setEncoding('utf8');
      child.stderr.setEncoding('utf8');
      let stdout = '';
      let stderr = '';
      const timer = setTimeout(() => {
        child.kill('SIGKILL');
        reject(new Error('document-pipeline harness timed out after 30000 ms'));
      }, 30000);
      child.stdout.on('data', (data) => { stdout += data; });
      child.stderr.on('data', (data) => { stderr += data; });
      child.on('error', (error) => { clearTimeout(timer); reject(error); });
      child.on('close', (code) => {
        clearTimeout(timer);
        if (code !== 0) {
          reject(new Error(`document-pipeline harness exited ${code}: ${stderr || stdout}`));
          return;
        }
        try {
          resolvePromise(JSON.parse(stdout));
        } catch {
          reject(new Error(`document-pipeline harness returned invalid JSON: ${stdout}`));
        }
      });
      child.stdin.write(JSON.stringify(scenario));
      child.stdin.end();
    });
  } finally {
    await rm(temporaryDirectory, { recursive: true, force: true });
  }

  assert.deepEqual(
    actual.deliveries.map((delivery) => delivery.delivery_allowed),
    expected.delivery_allowed,
  );
  if (expected.error_contains) {
    assert.ok(
      actual.deliveries.some(
        (delivery) => (delivery.errors ?? []).some((error) => error.includes(expected.error_contains)),
      ),
      `expected an error containing ${expected.error_contains}`,
    );
  }
  console.log(`${golden.id.toUpperCase()} fixture PASS (review_status: ${golden.review_status})`);
  return {
    id: golden.id,
    kind: 'document-pipeline',
    review_status: golden.review_status,
    status: 'pass',
    samples: emptySamples(),
  };
}

export async function evaluateCase(caseId, { rootDir = projectRoot } = {}) {
  if (!/^[a-z0-9-]+$/.test(caseId)) {
    throw new Error(`Invalid golden case '${caseId}'`);
  }
  const goldenPath = join(rootDir, 'tests', 'golden', `${caseId}.yaml`);
  let golden;
  try {
    golden = parse(await readFile(goldenPath, 'utf8'));
  } catch (error) {
    if (error.code === 'ENOENT') {
      throw new Error(`Golden case '${caseId}' not found`);
    }
    throw error;
  }
  assert.equal(golden.id, caseId);
  assert.ok(golden.review_status, `${caseId}: missing review_status`);
  if (golden.kind === 'catalog') {
    return evaluateCatalog(golden, rootDir);
  }
  if (golden.kind === 'source-selection') {
    return evaluateSourceSelection(golden, rootDir);
  }
  if (golden.kind === 'firm-gate') {
    return evaluateFirmGate(golden, rootDir);
  }
  if (golden.kind === 'document-pipeline') {
    return evaluateDocumentPipeline(golden, rootDir);
  }
  return evaluatePipeline(caseId, golden, rootDir);
}

export async function evaluateAll({ rootDir = projectRoot } = {}) {
  const directory = join(rootDir, 'tests', 'golden');
  const names = (await readdir(directory)).filter((name) => name.endsWith('.yaml')).sort();
  const cases = [];
  for (const name of names) {
    cases.push(await evaluateCase(name.slice(0, -5), { rootDir }));
  }
  return createEvaluationReport(cases);
}

export async function writeAggregateEvaluation({
  rootDir = projectRoot,
  outputPath = join(rootDir, 'dist', 'evaluation-report.json'),
} = {}) {
  await rm(outputPath, { force: true });
  try {
    const report = await evaluateAll({ rootDir });
    await mkdir(dirname(outputPath), { recursive: true });
    await writeFile(outputPath, `${JSON.stringify(report, null, 2)}\n`);
    return report;
  } catch (error) {
    const failed = {
      schema_version: 1,
      technical_status: 'fail',
      mvp_success_status: 'not_established',
      error: error.message,
      metrics: {},
      cases: [],
    };
    await mkdir(dirname(outputPath), { recursive: true });
    await writeFile(outputPath, `${JSON.stringify(failed, null, 2)}\n`);
    throw error;
  }
}

async function main() {
  const args = process.argv.slice(2);
  if (args.length === 0) {
    const report = await writeAggregateEvaluation();
    for (const [name, metric] of Object.entries(report.metrics)) {
      const value = metric.value === null ? 'not_measured' : String(metric.value);
      console.log(`${name}: ${value} (${metric.status})`);
    }
    console.log(`TECHNICAL STATUS: ${report.technical_status}`);
    console.log(`MVP SUCCESS STATUS: ${report.mvp_success_status}`);
    console.log('Pilot adoption: not_measured');
    if (report.technical_status !== 'pass') {
      process.exitCode = 1;
    }
    return;
  }
  if (args[0] !== '--case' || !args[1] || args.length !== 2) {
    throw new Error('Usage: npm run eval -- --case <id>');
  }
  await evaluateCase(args[1]);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
