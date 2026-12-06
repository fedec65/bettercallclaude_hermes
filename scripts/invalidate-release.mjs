import { rm } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
const target = resolve(process.argv[2] ?? join(projectRoot, 'dist', 'release'));

await rm(target, { recursive: true, force: true });
