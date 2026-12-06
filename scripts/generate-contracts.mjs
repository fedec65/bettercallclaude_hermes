import { fileURLToPath } from 'node:url';

import { writeContractSchemas } from './lib/contracts.mjs';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
await writeContractSchemas(projectRoot);
console.log('Contract JSON Schemas generated.');
