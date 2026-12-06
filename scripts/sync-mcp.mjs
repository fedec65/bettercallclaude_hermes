import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
const mcpSchema = 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json';

export async function syncMcp({
  source = join(projectRoot, '.mcp.json'),
  destination = join(projectRoot, 'mcp.json'),
} = {}) {
  const config = JSON.parse(await readFile(source, 'utf8'));
  if (!config.mcpServers || typeof config.mcpServers !== 'object' || Array.isArray(config.mcpServers)) {
    throw new Error('.mcp.json must contain an mcpServers object');
  }
  for (const [name, server] of Object.entries(config.mcpServers)) {
    if (server?.type === 'sse') {
      throw new Error(`SSE MCP server '${name}' is not supported`);
    }
  }
  await mkdir(dirname(destination), { recursive: true });
  await writeFile(destination, `${JSON.stringify({ $schema: mcpSchema, ...config }, null, 2)}\n`);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  syncMcp().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
