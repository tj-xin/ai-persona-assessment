import assert from 'node:assert/strict';
import test from 'node:test';
import { randomBytes, randomUUID } from 'node:crypto';
import { collectionMode } from '../server/collection.ts';
import { submitRequest } from '../server/submission-request.ts';
import { issueResultToken, readResultToken } from '../server/result-token.ts';
import { fixedWindow } from '../server/rate-limit.ts';

test('production defaults closed and incomplete or mixed research configuration fails closed', () => {
  assert.equal(collectionMode({ NODE_ENV: 'production', AI_PERSONA_LOCAL_SUBMISSIONS: '1' }), null);
  assert.equal(collectionMode({ NODE_ENV: 'production', AI_PERSONA_COLLECTION_MODE: 'research' }), null);
  assert.equal(collectionMode({ NODE_ENV: 'development', AI_PERSONA_LOCAL_SUBMISSIONS: '1' }).source, 'local_test');
  const env = {
    NODE_ENV: 'production', AI_PERSONA_COLLECTION_MODE: 'research', AI_PERSONA_CONSENT_APPROVED: '1',
    AI_PERSONA_RESEARCH_ORIGIN: 'https://study.example.test',
    AI_PERSONA_RESEARCH_DATABASE_URL: 'postgres://writer@db.example.test/study?sslmode=verify-full',
    AI_PERSONA_RESEARCH_EXPORT_DATABASE_URL: 'postgres://reader@db.example.test/study?sslmode=verify-full',
    AI_PERSONA_RESULT_KEY: randomBytes(32).toString('hex'),
    AI_PERSONA_RESEARCH_EXPORT_TOKEN: randomBytes(32).toString('hex'),
    AI_PERSONA_EXPORT_PROXY_KEY: randomBytes(32).toString('hex'),
    AI_PERSONA_RESEARCH_CONSENT: JSON.stringify(Object.fromEntries(
      ['purpose', 'eligibility', 'dataUse', 'contact', 'retention', 'withdrawal'].map((key) => [key, 'Automated test fixture']),
    )),
  };
  assert.equal(collectionMode(env), null);
  env.AI_PERSONA_RESEARCH_CONSENT = JSON.stringify({ ...JSON.parse(env.AI_PERSONA_RESEARCH_CONSENT), version: 'fixture-1' });
  assert.equal(collectionMode(env).source, 'research');
  assert.equal(collectionMode({ ...env, DATABASE_URL: 'postgres://other@db.example.test/study' }), null);
  assert.equal(collectionMode({ ...env, AI_PERSONA_RESEARCH_EXPORT_DATABASE_URL: env.AI_PERSONA_RESEARCH_DATABASE_URL }), null);
  assert.equal(collectionMode({ ...env, AI_PERSONA_RESEARCH_CONSENT: env.AI_PERSONA_RESEARCH_CONSENT.replace('Automated test fixture', '待确认') }), null);
});

test('missing or stale consent, invalid answers and oversized bodies never reach persistence', async () => {
  const send = (body) => submitRequest(new Request('http://localhost/api/submissions', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  }), 'current', () => assert.fail('Persistence must not be called'));
  const submissionKey = randomUUID();
  assert.equal((await send({ submissionKey })).status, 400);
  assert.equal((await send({ submissionKey, consent: { accepted: true, version: 'old' } })).status, 400);
  assert.equal((await send({ submissionKey, consent: { accepted: true, version: 'current' }, answers: {} })).status, 400);
  assert.equal((await send({ payload: 'x'.repeat(8200) })).status, 413);
});

test('result credentials reject a raw ID, tampering, wrong source, expiry and another key', () => {
  const id = randomUUID();
  const key = randomBytes(32);
  const token = issueResultToken(id, 'research', key, 1000);
  assert.notEqual(token, issueResultToken(id, 'research', key, 1000));
  assert.equal(readResultToken(token, 'research', key, 1001), id);
  for (const invalid of [id, token.slice(0, 20) + (token[20] === 'A' ? 'B' : 'A') + token.slice(21)]) {
    assert.equal(readResultToken(invalid, 'research', key, 1001), null);
  }
  assert.equal(readResultToken(token, 'local_test', key, 1001), null);
  assert.equal(readResultToken(token, 'research', randomBytes(32), 1001), null);
  assert.equal(readResultToken(token, 'research', key, 1801000), null);
});

test('fixed-window limit rejects over-cap requests and resets', () => {
  const limit = fixedWindow(2, 10000);
  assert.deepEqual([limit(0), limit(1), limit(2), limit(10000)], [0, 0, 10, 0]);
});
