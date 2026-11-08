import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import pg from 'pg';
import { exportResponse } from '../server/research-export.ts';
import { submitRequest } from '../server/submission-request.ts';
import { saveSubmission } from '../server/submissions.ts';

function fixture(code) {
  return Object.fromEntries(Array.from({ length: 29 }, (_, index) => [
    'Q' + String(index + 1).padStart(2, '0'),
    index < 24 ? (code[Math.floor(index / 8)] === 'H' ? 4 : 3) : ['B', 'C', 'B', 'A', 'D'][index - 24],
  ]));
}

function request(submissionKey, answers) {
  return new Request('http://localhost/api/submissions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ submissionKey, answers, personaCode: 'HHH', situationTotal: 5, dataSource: 'research',
      consent: { accepted: true, version: 'local-test-1' } }),
  });
}

test('PostgreSQL persists, deduplicates, rolls back and exports synthetic submissions', async () => {
  const connectionString = process.env.DATABASE_URL;
  assert.ok(connectionString, 'Configure DATABASE_URL in .env.local');
  const url = new URL(connectionString);
  assert.ok(['127.0.0.1', 'localhost'].includes(url.hostname), 'Use a local test database');
  assert.equal(url.pathname, '/ai_persona_dev', 'Use the dedicated development database');
  process.env.NODE_ENV = 'development';
  const schema = 'ai_test_' + randomUUID().replaceAll('-', '');
  const settings = { connectionString, connectionTimeoutMillis: 3000 };
  const admin = new pg.Pool(settings);
  const pool = new pg.Pool({ ...settings, options: '-c search_path=' + schema });
  let created = false;
  try {
    await admin.query('CREATE SCHEMA ' + schema);
    created = true;
    await pool.query(await readFile(new URL('../db/001_submissions.sql', import.meta.url), 'utf8'));
    const legacyId = randomUUID();
    const original = fixture('HLL');
    await pool.query(`INSERT INTO submissions (id, submission_key, answers, d1, d2, d3, sjt_scores, sjt_total,
      persona_code, persona_name, questionnaire_version, scoring_version, data_source)
      VALUES ($1, $2, $3, 4, 3, 3, '{"Q25":1,"Q26":0,"Q27":1,"Q28":0,"Q29":1}', 3,
      'HLL', '灵感驱动者', 'V1.2', '1.0.0', 'local_test')`, [legacyId, randomUUID(), JSON.stringify(original)]);
    const before = (await pool.query('SELECT * FROM submissions WHERE id = $1', [legacyId])).rows[0];
    await pool.query(await readFile(new URL('../db/002_submission_consent.sql', import.meta.url), 'utf8'));
    const after = (await pool.query('SELECT * FROM submissions WHERE id = $1', [legacyId])).rows[0];
    assert.deepEqual(after, { ...before, consent_version: null, consent_at: null });
    const submit = (key, answers) => submitRequest(request(key, answers), 'local-test-1',
      (k, scored) => saveSubmission(pool, k, scored, 'local_test', 'local-test-1'));
    const key = randomUUID();
    const [first, duplicate] = await Promise.all([submit(key, original), submit(key, original)]);
    assert.equal(first.status, 200);
    assert.deepEqual(duplicate, first);
    assert.equal((await submit(key, fixture('HHH'))).status, 409);
    const { rows: [stored] } = await pool.query('SELECT * FROM submissions WHERE id = $1', [first.id]);
    assert.deepEqual(stored.answers, original);
    assert.deepEqual([stored.d1, stored.d2, stored.d3], ['4', '3', '3']);
    assert.equal(stored.persona_code, 'HLL');
    assert.equal(stored.sjt_total, 3);
    assert.deepEqual(stored.sjt_scores, { Q25: 1, Q26: 0, Q27: 1, Q28: 0, Q29: 1 });
    assert.equal(stored.questionnaire_version, 'V1.2');
    assert.equal(stored.scoring_version, '1.0.0');
    assert.equal(stored.data_source, 'local_test');
    assert.equal(stored.consent_version, 'local-test-1');
    assert.ok(stored.consent_at instanceof Date);
    const remaining = ['HHH', 'HHL', 'HLH', 'LHH', 'LHL', 'LLH', 'LLL'];
    for (const code of remaining) assert.equal((await submit(randomUUID(), fixture(code))).status, 200);
    const { rows: codes } = await pool.query('SELECT persona_code FROM submissions WHERE consent_version IS NOT NULL');
    assert.deepEqual(codes.map((row) => row.persona_code).sort(), [...remaining, 'HLL'].sort());
    assert.equal((await submit(randomUUID(), { ...original, Q01: null })).status, 400);

    await pool.query('ALTER TABLE submissions ADD CONSTRAINT force_failure CHECK (false) NOT VALID');
    const failingKey = randomUUID();
    const failed = await submit(failingKey, original);
    assert.equal(failed.status, 503);
    assert.equal(Object.hasOwn(failed, 'id'), false);
    assert.equal((await pool.query('SELECT id FROM submissions WHERE submission_key = $1', [failingKey])).rowCount, 0);

    const token = randomUUID() + randomUUID();
    const route = 'http://localhost/api/admin/export';
    for (const authorization of ['', 'Bearer wrong']) {
      const denied = await exportResponse(new Request(route, { headers: { authorization } }), token, () => {
        assert.fail('Unauthorized export must not access PostgreSQL');
      }, 'local_test');
      assert.equal(denied.status, 401);
    }
    const csv = await exportResponse(new Request(route, { headers: { authorization: 'Bearer ' + token } }), token, () => pool, 'local_test');
    assert.equal(csv.status, 200);
    assert.match(csv.headers.get('content-type'), /text\/csv/);
    const bytes = Buffer.from(await csv.arrayBuffer());
    assert.deepEqual([...bytes.subarray(0, 3)], [0xef, 0xbb, 0xbf]);
    const [header, ...lines] = bytes.subarray(3).toString('utf8').trimEnd().split('\r\n');
    const columns = header.split(',');
    assert.deepEqual(columns.slice(1, 30), Object.keys(original));
    assert.equal(lines.length, 9);
    const row = lines.find((line) => line.startsWith('"' + first.id + '"')).split(',').map((field) => field.slice(1, -1));
    assert.deepEqual(row.slice(1, 30), Object.values(original).map(String));
    assert.equal(row[columns.indexOf('persona_name')], '灵感驱动者');
    assert.equal(row[columns.indexOf('SJT_total')], '3');
  } finally {
    await pool.end();
    try {
      if (created) await admin.query('DROP SCHEMA ' + schema + ' CASCADE');
    } finally {
      await admin.end();
    }
  }
});
