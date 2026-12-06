import { readdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { parse } from 'yaml';

export async function validateSkills(skillsRoot) {
  const errors = [];
  const entries = await readdir(skillsRoot, { withFileTypes: true });
  for (const entry of entries.sort((left, right) => left.name.localeCompare(right.name))) {
    if (!entry.isDirectory()) {
      continue;
    }
    const skillPath = join(skillsRoot, entry.name, 'SKILL.md');
    const source = await readFile(skillPath, 'utf8');
    const match = source.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
    if (!match) {
      errors.push(`${entry.name}: missing YAML frontmatter`);
      continue;
    }
    const frontmatter = parse(match[1]);
    if (frontmatter.name !== entry.name) {
      errors.push(`${entry.name}: name '${frontmatter.name}' must match the directory`);
    }
    if (typeof frontmatter.description !== 'string' || !frontmatter.description.trim()) {
      errors.push(`${entry.name}: description must be a non-empty string`);
    }
  }
  return errors;
}
