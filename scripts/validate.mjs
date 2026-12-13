import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { buildPackages } from './build.mjs';
import { validateContractSchemas } from './lib/contracts.mjs';
import { validateGoldenReviews } from './lib/golden.mjs';
import { validateManifests } from './lib/manifests.mjs';
import { validateMcpSources } from './lib/mcp-sources.mjs';
import { validatePacks } from './lib/packs.mjs';
import { validateSkills } from './lib/skills.mjs';
import { syncMcp } from './sync-mcp.mjs';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
await syncMcp({ source: join(projectRoot, '.mcp.json'), destination: join(projectRoot, 'mcp.json') });
const errors = [
  ...await validateManifests(projectRoot),
  ...await validateSkills(join(projectRoot, 'skills')),
  ...await validateContractSchemas(projectRoot),
  ...await validatePacks(projectRoot, { release: process.env.BCC_RELEASE === '1' }),
  ...await validateGoldenReviews(projectRoot, { release: process.env.BCC_RELEASE === '1' }),
  ...await validateMcpSources(projectRoot, { release: process.env.BCC_RELEASE === '1' }),
];
const temporaryDirectory = await mkdtemp(join(tmpdir(), 'bcc-validate-'));
try {
  await buildPackages({ rootDir: projectRoot, outputDir: join(temporaryDirectory, 'dist') });
} finally {
  await rm(temporaryDirectory, { recursive: true, force: true });
}
if (errors.length > 0) {
  errors.forEach((error) => console.error(error));
  process.exitCode = 1;
} else {
  console.log('Manifests, skills and isolated package build are valid.');
}
