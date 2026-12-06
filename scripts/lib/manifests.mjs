import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { parse } from 'yaml';

const pluginSchema = 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json';
const mcpSchema = 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json';

export async function validateManifests(rootDir) {
  const [nativeSource, portableSource, mcpSource] = await Promise.all([
    readFile(join(rootDir, 'plugin.yaml'), 'utf8'),
    readFile(join(rootDir, 'plugin.json'), 'utf8'),
    readFile(join(rootDir, 'mcp.json'), 'utf8'),
  ]);
  const native = parse(nativeSource);
  const portable = JSON.parse(portableSource);
  const mcp = JSON.parse(mcpSource);
  const errors = [];
  if (portable.$schema !== pluginSchema) {
    errors.push(`plugin.json: unsupported schema '${portable.$schema}'`);
  }
  if (native.version !== portable.version) {
    errors.push(`Manifest version drift: native ${native.version}, portable ${portable.version}`);
  }
  if (native.name !== portable.name) {
    errors.push(`Manifest name drift: native ${native.name}, portable ${portable.name}`);
  }
  if (mcp.$schema !== mcpSchema) {
    errors.push(`mcp.json: unsupported schema '${mcp.$schema}'`);
  }
  return errors;
}
