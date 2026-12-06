import assert from 'node:assert/strict';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

import { validateGoldenReviews } from '../../scripts/lib/golden.mjs';

test('release validation rejects pending golden review but development allows it', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'bcc-release-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  await mkdir(join(directory, 'tests', 'golden'), { recursive: true });
  await writeFile(
    join(directory, 'tests', 'golden', 'mvp-catalog.yaml'),
    'id: mvp-catalog\nreview_status: pending_jurist\n',
  );

  assert.deepEqual(await validateGoldenReviews(directory), []);
  const errors = await validateGoldenReviews(directory, { release: true });
  assert.equal(errors.length, 1);
  assert.match(errors[0], /mvp-catalog.*pending_jurist/);
});
