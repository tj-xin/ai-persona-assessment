import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const browser = await chromium.launch({ channel: 'msedge' });
try {
  const page = await browser.newPage({
    viewport: { width: process.argv.includes('--desktop') ? 1280 : 320, height: 740 },
    isMobile: !process.argv.includes('--desktop'),
    hasTouch: true,
    reducedMotion: 'reduce',
  });
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  const base = process.argv[2] ?? 'http://127.0.0.1:3000';
  page.on('request', request => {
    const url = new URL(request.url());
    if (request.method() !== 'GET' || url.origin !== new URL(base).origin || url.pathname.startsWith('/api/')) errors.push(url.pathname);
  });
  const response = await page.goto(base);
  assert.equal(response.status(), 200);
  assert.match(response.headers()['content-type'], /text\/html/);
  assert.match(response.headers()['content-disposition'] ?? '', /^(?:inline\b.*)?$/i);
  assert.equal(response.request().redirectedFrom(), null);
  const fit = async () => assert.equal(await page.evaluate(() =>
    document.documentElement.scrollWidth <= window.innerWidth), true);
  await fit();
  await page.getByRole('link', { name: '开启测评' }).click();
  const start = page.getByRole('button', { name: '开始作答' });
  await start.waitFor();
  assert.equal(await start.isDisabled(), true);
  await page.getByRole('checkbox').focus();
  await page.keyboard.press('Space');
  await start.click();
  const next = page.getByRole('button', { name: '下一题' });
  assert.equal(await next.isDisabled(), true);
  const agree = page.getByRole('radio', { name: '非常同意', exact: true });
  await agree.check();
  await next.click();
  await page.getByRole('button', { name: '上一题' }).click();
  assert.equal(await agree.isChecked(), true);
  await page.getByRole('radio', { name: '非常不同意', exact: true }).check();
  assert.equal(await agree.isChecked(), false);
  for (let number = 1; number <= 30; number++) {
    await page.getByText('第 ' + number + ' / 30 题', { exact: true }).waitFor();
    if (number === 17) await page.getByRole('heading', { name: '为了确认你正在认真阅读，请在本题中选择五点量表的中间选项。' }).waitFor();
    await fit();
    const radios = page.getByRole('radio');
    const values = await radios.evaluateAll((inputs) => inputs.map((input) => input.value));
    assert.deepEqual(values, number <= 25 ? ['5', '4', '3', '2', '1'] : ['A', 'B', 'C', 'D']);
    const advance = page.getByRole('button', { name: number === 30 ? '检查答卷' : '下一题' });
    if (number > 1) {
      assert.equal(await advance.isDisabled(), true);
      await radios.nth(number === 17 && !process.argv.includes('--attention-fail') ? 2 : 0).check();
    }
    await advance.click();
  }
  await page.getByRole('heading', { name: '已完成 30 道题' }).waitFor();
  await page.getByRole('button', { name: '返回检查' }).click();
  assert.equal(await page.getByRole('radio').first().isChecked(), true);
  await page.getByRole('button', { name: '检查答卷' }).click();
  await page.getByRole('button', { name: '查看结果' }).click();
  await page.getByRole('heading', { name: '理性掌舵者' }).waitFor();
  await fit();
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: '保存图片' }).click(),
  ]);
  assert.equal(await download.failure(), null);
  assert.deepEqual(errors, []);
  console.log('Passed 30 questions, report, PNG and request checks');
} finally {
  await browser.close();
}
