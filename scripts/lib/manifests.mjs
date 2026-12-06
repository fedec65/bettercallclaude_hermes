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
  if (typeof portable.name !== 'string' || portable.name.length > 64
      || !/^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$/.test(portable.name)) {
    errors.push('plugin.json: name does not satisfy Agent Plugins v1 constraints');
  }
  if (portable.author !== undefined) {
    if (typeof portable.author !== 'object' || portable.author === null || Array.isArray(portable.author)) {
      errors.push('plugin.json: author must be an object');
    } else if (Object.keys(portable.author).some((key) => !['name', 'email', 'url'].includes(key))
        || Object.values(portable.author).some((value) => typeof value !== 'string')) {
      errors.push('plugin.json: author may contain only string name, email, and url fields');
    }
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
