import { readdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import Ajv2020 from 'ajv/dist/2020.js';

import { readPack } from './packs.mjs';

export async function validateMcpSources(rootDir, { release = false } = {}) {
  const [schemaSource, registrySource, mcpSource] = await Promise.all([
    readFile(join(rootDir, 'mcp', 'sources.schema.json'), 'utf8'),
    readFile(join(rootDir, 'mcp', 'sources.json'), 'utf8'),
    readFile(join(rootDir, 'mcp.json'), 'utf8'),
  ]);
  const schema = JSON.parse(schemaSource);
  const registry = JSON.parse(registrySource);
  const mcp = JSON.parse(mcpSource);
  const ajv = new Ajv2020({ allErrors: true, strict: false, validateFormats: false });
  const validate = ajv.compile(schema);
  if (!validate(registry)) {
    return validate.errors.map((error) => `mcp/sources.json: ${error.instancePath || '/'} ${error.message}`);
  }

  const errors = [];
  const byId = new Map();
  for (const source of registry.sources) {
    if (byId.has(source.id)) {
      errors.push(`mcp/sources.json: duplicate source id '${source.id}'`);
    }
    byId.set(source.id, source);
  }

  for (const [id, server] of Object.entries(mcp.mcpServers ?? {})) {
    const source = byId.get(id);
    if (!source) {
      errors.push(`mcp.json: source '${id}' is missing from the MCP source registry`);
      continue;
    }
    if (source.bundle_status !== 'packaged') {
      errors.push(`mcp/sources.json: '${id}' has an endpoint but bundle_status is '${source.bundle_status}'`);
    }
    if (server.url !== source.endpoint_url) {
      errors.push(`mcp/sources.json: '${id}' endpoint_url does not match mcp.json`);
    }
  }

  for (const source of registry.sources) {
    if (source.bundle_status === 'packaged' && !mcp.mcpServers?.[source.id]) {
      errors.push(`mcp/sources.json: packaged source '${source.id}' is missing from mcp.json`);
    }
    if (release && source.legal_review !== 'approved') {
      errors.push(`mcp/sources.json: source '${source.id}' legal_review '${source.legal_review}' is not approved`);
    }
    if (release && source.bundle_status === 'packaged' && source.technical_review !== 'verified') {
      errors.push(`mcp/sources.json: packaged source '${source.id}' technical_review '${source.technical_review}' is not verified`);
    }
    if (source.role === 'method_library' && source.evidence_role !== 'method_only') {
      errors.push(`mcp/sources.json: method library '${source.id}' must have evidence_role method_only`);
    }
  }

  let packEntries = [];
  try {
    packEntries = (await readdir(join(rootDir, 'packs'), { withFileTypes: true }))
      .filter((entry) => entry.isDirectory());
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
  for (const entry of packEntries) {
    const pack = await readPack(rootDir, entry.name);
    for (const sourceId of pack.metadata.mcp_sources ?? []) {
      if (!byId.has(sourceId)) {
        errors.push(`pack-${entry.name}: mcp_sources references unknown source '${sourceId}'`);
      }
    }
  }
  return errors;
}
