import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

import { validateSkills } from './lib/skills.mjs';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
const errors = await validateSkills(join(projectRoot, 'skills'));
if (errors.length > 0) {
  errors.forEach((error) => console.error(error));
  process.exitCode = 1;
} else {
  console.log('Skill frontmatter validation passed.');
}
