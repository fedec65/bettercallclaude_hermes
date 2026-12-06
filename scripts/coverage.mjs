import { fileURLToPath } from 'node:url';

import { generateCoverage } from './lib/packs.mjs';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
await generateCoverage(projectRoot);
console.log('Coverage matrix generated.');
