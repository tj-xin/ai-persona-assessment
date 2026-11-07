import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const browser = await chromium.launch({ channel: 'msedge' });
try {
  const page = await browser.newPage({
    viewport: { width: 320, height: 740 },
    isMobile: true,
    hasTouch: true,
    reducedMotion: 'reduce',
  });
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  const base = process.argv[2] ?? 'http://127.0.0.1:3000';
  await page.goto(base);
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
  for (let number = 1; number <= 29; number++) {
    const id = 'Q' + String(number).padStart(2, '0');
    await page.getByText(new RegExp('· ' + id + '$')).waitFor();
    await fit();
    const radios = page.getByRole('radio');
    const values = await radios.evaluateAll((inputs) => inputs.map((input) => input.value));
    assert.deepEqual(values, number <= 24 ? ['5', '4', '3', '2', '1'] : ['A', 'B', 'C', 'D']);
    const advance = page.getByRole('button', { name: number === 29 ? '查看试答状态' : '下一题' });
    if (number > 1) {
      assert.equal(await advance.isDisabled(), true);
      await radios.first().check();
    }
    await advance.click();
  }
  await page.getByRole('heading', { name: '已完成 29 道题' }).waitFor();
  await page.getByRole('button', { name: '返回检查' }).click();
  assert.equal(await page.getByRole('radio').first().isChecked(), true);
  await page.getByRole('button', { name: '查看试答状态' }).click();
  await page.getByRole('link', { name: '结束试答' }).click();
  await page.getByRole('link', { name: '开启测评' }).waitFor();
  await page.goto(base + '/assessment');
  assert.equal(await start.isDisabled(), true);
  assert.deepEqual(errors, []);
  console.log('Passed: 320px home, consent, keyboard, 29 questions, edit, review and exit.');
} finally {
  await browser.close();
}
