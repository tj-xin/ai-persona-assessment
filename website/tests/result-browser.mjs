import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { database } from '../server/database.ts';
import { personaContent } from '../app/assessment/result/persona-content.ts';

const base = new URL(process.argv[2] ?? 'http://127.0.0.1:3000');
assert.equal(base.hostname, '127.0.0.1');
const connection = new URL(process.env.DATABASE_URL);
assert.ok(['127.0.0.1', 'localhost'].includes(connection.hostname));
assert.equal(connection.pathname, '/ai_persona_dev');
const pool = database();
const keys = [];
const browser = await chromium.launch({ channel: 'msedge' });

try {
  for (const [researchCode, report] of Object.entries(personaContent)) {
    const mobile = researchCode.startsWith('L');
    const context = await browser.newContext({
      viewport: mobile ? { width: 320, height: 740 } : { width: 1440, height: 900 },
      reducedMotion: mobile ? 'reduce' : 'no-preference',
      acceptDownloads: true,
    });
    const page = await context.newPage();
    const key = randomUUID();
    keys.push(key);
    const dimensions = researchCode === 'LLH' ? [1, 3, 5] : [...researchCode].map((side) => side === 'H' ? 4 : 3);
    const answers = Object.fromEntries(Array.from({ length: 29 }, (_, index) => [
      'Q' + String(index + 1).padStart(2, '0'),
      index < 24 ? dimensions[Math.floor(index / 8)] : 'A',
    ]));
    if (researchCode === 'HHH') {
      const endpoint = new URL('/api/submissions', base).href;
      assert.equal((await context.request.post(endpoint, {
        headers: { origin: 'https://foreign.example.test' }, data: { submissionKey: key, answers },
      })).status(), 403);
      assert.equal((await context.request.post(endpoint, {
        headers: { origin: base.origin }, data: { submissionKey: key, answers },
      })).status(), 400);
    }
    const save = await context.request.post(new URL('/api/submissions', base).href, {
      headers: { origin: base.origin },
      data: { submissionKey: key, answers, consent: { accepted: true, version: 'local-test-1' } },
    });
    assert.equal(save.status(), 200);
    await page.goto(new URL('/assessment/result', base).href);
    await page.getByRole('heading', { name: report.name, exact: true }).waitFor();
    assert.equal(await page.getByText(report.code, { exact: true }).count(), 2);
    for (const text of [report.subtitle, ...report.profile, ...report.strengths, ...report.scenarios, ...report.advice, report.quote]) {
      await page.getByText(text, { exact: true }).first().waitFor();
    }
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
    const visible = await page.locator('main').innerText();
    assert.doesNotMatch(visible, /\b[HL]{3}\b|\bD[123]\b|\bQ2[5-9]\b/);
    const axes = page.getByRole('region', { name: '你的三维使用倾向' }).locator('[style*="--axis-position"]');
    assert.deepEqual(await axes.evaluateAll((items) => items.map((item) => item.style.getPropertyValue('--axis-position'))),
      dimensions.map((value) => (50 + (value - 3) * 25) + '%'));
    if (mobile) {
      assert.equal(await axes.first().locator('i').last().evaluate((marker) => getComputedStyle(marker).animationName), 'none');
    }
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', { name: '保存图片' }).click(),
    ]);
    assert.equal(download.suggestedFilename(), `AI-Persona-${report.code}.png`);
    await page.getByRole('status').filter({ hasText: '图片保存已开始' }).waitFor();
    const png = await readFile(await download.path());
    assert.equal(png.subarray(1, 4).toString(), 'PNG');
    assert.equal(png.readUInt32BE(16), 900);
    assert.equal(png.readUInt32BE(20), 1120);
    if (process.env.AI_PERSONA_CAPTURE_RESULTS === '1' && ['AVC', 'ROF'].includes(report.code)) {
      await download.saveAs('.npm-cache/result-' + report.code + '.png');
      await page.screenshot({ path: '.npm-cache/report-' + report.code + '.png', fullPage: true });
    }
    await page.reload();
    await page.getByRole('heading', { name: report.name, exact: true }).waitFor();
    await context.close();
    console.log('Result and PNG verified: ' + report.code);
  }
  const anonymous = await browser.newContext();
  assert.equal((await anonymous.request.get(new URL('/assessment/result', base).href)).status(), 404);
  const { rows: [row] } = await pool.query('SELECT id FROM submissions WHERE submission_key = $1', [keys[0]]);
  await anonymous.addCookies([{ name: 'ai_persona_result', value: row.id, url: base.origin }]);
  assert.equal((await anonymous.request.get(new URL('/assessment/result', base).href)).status(), 404);
  const exportUrl = new URL('/api/admin/export', base).href;
  assert.equal((await anonymous.request.get(exportUrl)).status(), 401);
  const exported = await anonymous.request.get(exportUrl, {
    headers: { authorization: 'Bearer ' + process.env.AI_PERSONA_ADMIN_TOKEN },
  });
  assert.equal(exported.status(), 200);
  assert.match(await exported.text(), /local-test-1/);
  await anonymous.close();
} finally {
  await browser.close();
  try {
    await pool.query("DELETE FROM submissions WHERE submission_key = ANY($1::uuid[]) AND data_source = 'local_test'", [keys]);
  } finally {
    await pool.end();
  }
}
