import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const base = process.argv[2] ?? 'http://127.0.0.1:3000';
const production = process.argv.includes('--production');
const browser = await chromium.launch({
  channel: 'msedge',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});

try {
  for (const mode of ['desktop', 'mobile', 'reduced', 'unavailable']) {
    const mobile = mode === 'mobile';
    const page = await browser.newPage({
      viewport: mobile ? { width: 320, height: 740 } : { width: 1440, height: 900 },
      isMobile: mobile,
      hasTouch: mobile,
      deviceScaleFactor: mobile ? 3 : 1,
      reducedMotion: mode === 'reduced' ? 'reduce' : 'no-preference',
    });
    if (mode === 'unavailable') {
      await page.addInitScript(() => {
        const original = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function (type, ...args) {
          if (type.startsWith('webgl')) {
            document.documentElement.dataset.webglBlocked = 'true';
            return null;
          }
          return original.call(this, type, ...args);
        };
      });
    }
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await page.goto(base);
    const dynamic = mode === 'desktop' || mobile;
    const stage = page.locator('[data-renderer]');
    if (mode === 'unavailable') await page.locator('html[data-webgl-blocked="true"]').waitFor();
    await page.locator(dynamic ? '[data-renderer="webgl"] canvas' : '[data-renderer="static"]').waitFor();
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
    if (dynamic) {
      const canvas = stage.locator('canvas');
      const title = page.getByRole('heading', { name: /你如何与 AI/ });
      const titleBounds = await title.boundingBox();
      const firstFrame = await canvas.screenshot({ animations: 'disabled' });
      const secondFrame = await canvas.screenshot({ animations: 'disabled' });
      assert.notDeepEqual(firstFrame, secondFrame, 'particle field should change between frames');
      assert.deepEqual(await title.boundingBox(), titleBounds);
      if (mobile) {
        assert.equal(await stage.locator('canvas').evaluate((canvas) => canvas.width === canvas.parentElement.clientWidth), true);
      }
      await page.getByRole('button', { name: '暂停动效' }).click();
      await page.getByRole('button', { name: '播放动效' }).click();
      if (!mobile) {
        await stage.locator('canvas').evaluate((canvas) => canvas.getContext('webgl2').getExtension('WEBGL_lose_context').loseContext());
        await page.locator('[data-renderer="static"]').waitFor();
      }
    } else {
      assert.equal(await stage.locator('canvas:visible').count(), 0);
    }
    const header = page.getByRole('banner');
    assert.equal((await header.innerText()).trim(), 'AI Persona');
    await page.getByRole('link', { name: '开启测评' }).click();
    await page.getByRole('heading', { name: '研究说明与知情同意' }).waitFor();
    assert.equal((await header.innerText()).trim(), 'AI Persona');
    if (production) {
      assert.doesNotMatch(await page.locator('body').innerText(), /本地预览|测试版|V1\.2/);
      assert.equal(await page.getByRole('button', { name: '开始作答' }).count(), 0);
      await page.getByText(/测评暂未开放参与/).waitFor();
    }
    assert.deepEqual(errors, []);
    await page.close();
    console.log('Passed: ' + mode + ' home and consent navigation.');
  }
} finally {
  await browser.close();
}
