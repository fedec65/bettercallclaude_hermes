import assert from 'node:assert/strict';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

import { syncMcp } from '../../scripts/sync-mcp.mjs';

async function temporaryDirectory(t) {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-sync-mcp-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  return directory;
}

test('syncMcp adds the Agent Plugins schema and preserves server definitions', async (t) => {
  const directory = await temporaryDirectory(t);
  const source = join(directory, '.mcp.json');
  const destination = join(directory, 'mcp.json');
  const config = {
    mcpServers: {
      lawstronaut: {
        type: 'streamable-http',
        url: 'https://example.invalid/mcp',
        headers: { Authorization: 'Bearer ${LAWSTRONAUT_TOKEN}' },
      },
    },
  };
  await writeFile(source, JSON.stringify(config));

  await syncMcp({ source, destination });

  assert.deepEqual(JSON.parse(await readFile(destination, 'utf8')), {
    $schema: 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json',
    ...config,
  });
  assert.deepEqual(JSON.parse(await readFile(source, 'utf8')), config);
});

test('syncMcp rejects SSE servers', async (t) => {
  const directory = await temporaryDirectory(t);
  const source = join(directory, '.mcp.json');
  const destination = join(directory, 'mcp.json');
  await writeFile(source, JSON.stringify({
    mcpServers: { legacy: { type: 'sse', url: 'https://example.invalid/sse' } },
  }));

  await assert.rejects(
    syncMcp({ source, destination }),
    /SSE MCP server 'legacy' is not supported/,
  );
});
