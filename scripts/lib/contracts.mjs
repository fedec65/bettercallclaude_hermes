import { readFileSync } from 'node:fs';
import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const dialect = 'https://json-schema.org/draft/2020-12/schema';
// Source of truth for MatterIntake required fields: the generator would
// otherwise make every example property required. When extending the
// MatterIntake contract, add new required keys here AND to the assertion in
// tests/scripts/contracts.test.mjs, or the keys will be silently dropped.
const matterIntakeRequired = new Set([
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

function fileName(name) {
  return `${name.replace(/([a-z0-9])([A-Z])/g, '$1-$2').toLowerCase()}.schema.json`;
}

function schemaForString(value, key, sharedDefs, contractNames, literal = false) {
  if (key === 'contract' || key === 'version' || (key === 'agent' && value !== 'string')) {
    return { const: value };
  }
  if (value === 'true') {
    return { type: 'boolean' };
  }
  if (/^integer \d+-\d+$/.test(value)) {
    const [, minimum, maximum] = value.match(/^integer (\d+)-(\d+)$/);
    return { type: 'integer', minimum: Number(minimum), maximum: Number(maximum) };
  }

  const union = value.split(' | ').map((part) => part.trim());
  if (union.includes('...')) {
    return { type: 'string' };
  }
  if (union.length > 1) {
    return { anyOf: union.map((part) => schemaForString(part, key, sharedDefs, contractNames, true)) };
  }
  if (value === 'null') {
    return { type: 'null' };
  }
  if (value.startsWith("'") && value.endsWith("'")) {
    return { const: value.slice(1, -1) };
  }
  if (Object.hasOwn(sharedDefs, value)) {
    return { $ref: `#/$defs/${value}` };
  }
  if (contractNames.has(value)) {
    return { $ref: `#/$defs/${value}` };
  }
  if (value === 'date-time') {
    return { type: 'string', format: 'date-time' };
  }
  if (value.startsWith('string')) {
    return value.includes('(uri)') ? { type: 'string', format: 'uri' } : { type: 'string' };
  }
  return literal ? { const: value } : { type: 'string' };
}

function schemaForValue(value, key, sharedDefs, contractNames) {
  if (Array.isArray(value)) {
    const schema = { type: 'array', items: {} };
    if (value.length > 0) {
      const first = value[0];
      if (value.every((item) => typeof item === 'string') && value.length > 1
          && new Set(value).size > 1 && value.every((item) => !Object.hasOwn(sharedDefs, item))) {
        schema.items = { enum: value };
      } else {
        schema.items = schemaForValue(first, key, sharedDefs, contractNames);
      }
      if (value.length > 1 && value.every((item) => item === first)) {
        schema.minItems = value.length;
        schema.maxItems = value.length;
      }
    }
    return schema;
  }
  if (value && typeof value === 'object') {
    const properties = Object.fromEntries(
      Object.entries(value).map(([childKey, childValue]) => [
        childKey,
        schemaForValue(childValue, childKey, sharedDefs, contractNames),
      ]),
    );
    return {
      type: 'object',
      additionalProperties: true,
      required: Object.keys(value),
      properties,
    };
  }
  if (typeof value === 'number') {
    return { type: Number.isInteger(value) ? 'integer' : 'number' };
  }
  if (typeof value === 'boolean') {
    return { type: 'boolean' };
  }
  return schemaForString(value, key, sharedDefs, contractNames);
}

function extractExamples(source) {
  const sharedMatch = source.match(/### 0\.2 Shared types[\s\S]*?```json\r?\n([\s\S]*?)```/);
  if (!sharedMatch) {
    throw new Error('Shared contract definitions are missing');
  }
  const examples = [];
  for (const section of source.matchAll(/^## \d+\. `([A-Za-z]+)`[^\n]*\n([\s\S]*?)(?=^## \d+\.|(?![\s\S]))/gm)) {
    const example = section[2].match(/^```json\r?\n([\s\S]*?)^```/m);
    if (example) {
      examples.push({ name: section[1], value: JSON.parse(example[1]) });
    }
  }
  return { sharedDefs: JSON.parse(sharedMatch[1]).$defs, examples };
}

function packagedSourceIds(rootDir) {
  const registry = JSON.parse(readFileSync(join(rootDir, 'mcp', 'sources.json'), 'utf8'));
  return registry.sources
    .filter((entry) => entry.bundle_status === 'packaged')
    .map((entry) => entry.id)
    .sort();
}

export function generateContractSchemas(rootDir) {
  const source = readFileSync(join(rootDir, 'docs', 'agent-contracts.md'), 'utf8');
  const { sharedDefs, examples } = extractExamples(source);
  const packagedIds = packagedSourceIds(rootDir);
  const contractNames = new Set(examples.map(({ name }) => name));
  const schemas = new Map();

  for (const { name, value } of examples) {
    const schema = {
      $schema: dialect,
      title: name,
      ...schemaForValue(value, name, sharedDefs, contractNames),
      $defs: structuredClone(sharedDefs),
    };
    if (name === 'MatterIntake') {
      schema.required = schema.required.filter((key) => matterIntakeRequired.has(key));
    }
    if (name === 'JurisdictionResolution') {
      // The contract example cannot enumerate the packaged servers without
      // going stale; the enum is the registry (the mcp.json server names).
      schema.properties.jurisdictions.items.properties.mcp_sources = {
        type: 'array',
        items: { type: 'string', enum: packagedIds },
      };
    }
    if (name === 'CitationVerification') {
      // Result-level "section" stays optional: envelope-level results without
      // a section remain valid for documents with no section-scoped assertions.
      const results = schema.properties.results.items;
      results.required = results.required.filter((key) => key !== 'section');
    }
    schemas.set(name, schema);
  }

  for (const [name, schema] of schemas) {
    for (const referencedName of contractNames) {
      if (name !== referencedName
          && JSON.stringify(schema.properties).includes(`"#/$defs/${referencedName}"`)) {
        const definition = structuredClone(schemas.get(referencedName));
        delete definition.$schema;
        delete definition.$defs;
        delete definition.title;
        schema.$defs[referencedName] = definition;
      }
    }
  }
  return schemas;
}

export async function writeContractSchemas(rootDir) {
  const outputDir = join(rootDir, 'schemas');
  await mkdir(outputDir, { recursive: true });
  for (const [name, schema] of generateContractSchemas(rootDir)) {
    await writeFile(join(outputDir, fileName(name)), `${JSON.stringify(schema, null, 2)}\n`);
  }
}

export async function validateContractSchemas(rootDir) {
  const schemas = generateContractSchemas(rootDir);
  const expectedNames = new Set([...schemas.keys()].map(fileName));
  const errors = [];
  let actualNames = [];
  try {
    actualNames = await readdir(join(rootDir, 'schemas'));
  } catch (error) {
    if (error.code !== 'ENOENT') {
      throw error;
    }
  }
  for (const name of actualNames.sort()) {
    if (name.endsWith('.schema.json') && !expectedNames.has(name)) {
      errors.push(`schemas/${name}: unexpected generated schema`);
    }
  }
  for (const [name, schema] of schemas) {
    const generatedName = fileName(name);
    const expected = `${JSON.stringify(schema, null, 2)}\n`;
    try {
      const actual = await readFile(join(rootDir, 'schemas', generatedName), 'utf8');
      if (actual !== expected) {
        errors.push(`schemas/${generatedName}: not in sync with docs/agent-contracts.md`);
      }
    } catch (error) {
      if (error.code !== 'ENOENT') {
        throw error;
      }
      errors.push(`schemas/${generatedName}: missing generated schema`);
    }
  }
  return errors;
}
