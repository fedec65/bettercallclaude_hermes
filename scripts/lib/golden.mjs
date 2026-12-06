import { readdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { parse } from 'yaml';

export async function validateGoldenReviews(rootDir, { release = false } = {}) {
  const directory = join(rootDir, 'tests', 'golden');
  let entries;
  try {
    entries = await readdir(directory);
  } catch (error) {
    if (error.code === 'ENOENT') {
      return [];
    }
    throw error;
  }
  const errors = [];
  for (const name of entries.filter((entry) => entry.endsWith('.yaml')).sort()) {
    const golden = parse(await readFile(join(directory, name), 'utf8'));
    if (release && golden.review_status !== 'approved') {
      errors.push(`${golden.id ?? name}: review_status '${golden.review_status}' is not approved`);
    }
  }
  return errors;
}
