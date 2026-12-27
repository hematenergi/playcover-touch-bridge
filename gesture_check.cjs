// Optional development check. Mock every request so touches cannot reach a live game.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');

async function check(browser) {
  const page = await browser.newPage({ viewport: { width: 850, height: 390 }, hasTouch: true });
  const events = [];
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', async route => {
    const request = route.request();
    switch (new URL(request.url()).pathname) {
      case '/':
        return route.fulfill({ path: path.join(__dirname, 'index.html'), contentType: 'text/html' });
      case '/settings':
        return route.fulfill({ json: { settings: { fps: 60, width: 960, quality: 45, showTouches: true } } });
      case '/input': {
        const body = request.postDataJSON();
        if (body.op === 'touch') events.push(...body.events);
        return route.fulfill({ json: { windowReady: true, width: 1600, height: 1000 } });
      }
      case '/frame':
        await new Promise(resolve => setTimeout(resolve, 50));
        return route.fulfill({ status: 204 });
      default:
        return route.abort();
    }
  });
  await page.goto('http://127.0.0.1:19470/');
  await page.waitForFunction(() => window.playTouchDiagnostics().connected);
  assert.equal(await page.locator('#statsPanel').count(), 1, 'Missing diagnostics panel');
  assert.equal(await page.locator('#statsPanel').isVisible(), false);
  await page.locator('#settingsButton').click();
  await page.locator('#showStats').check();
  await page.locator('#closeSettings').click();
  const session = await page.context().newCDPSession(page);
  const touch = (type, touchPoints) => session.send('Input.dispatchTouchEvent', { type, touchPoints });
  const left = { x: 260, y: 260, id: 1 };
  const right = { x: 530, y: 265, id: 2 };
  await touch('touchStart', [left, right]);
  await page.waitForFunction(() => window.playTouchDiagnostics().fingers === 2);
  await touch('touchMove', [{ ...left, x: 305 }, { ...right, y: 307 }]);
  await touch('touchEnd', []);
  await page.waitForFunction(() => !sending && !queue.length && fingers.size === 0);
  for (const id of [0, 1]) {
    const contact = events.filter(e => e.id === id);
    assert.equal(contact[0].phase, 'down');
    assert(contact.some(e => e.phase === 'move'));
    assert.equal(contact.at(-1).phase, 'up');
    assert(contact.every(e => e.x >= 0 && e.x <= 1 && e.y >= 0 && e.y <= 1));
  }
  await page.waitForFunction(() => /Touch RTT +[0-9.]+ ms/.test(document.querySelector('#statsDetail').textContent));
  assert.deepEqual(await page.evaluate(() => [statMedian([1,6,2,5]), statP95([5,1,3]), statMedian([])]), [3.5,5,null]);
  await page.setViewportSize({ width: 360, height: 760 });
  await page.waitForFunction(() => document.querySelector('#statsPanel').getBoundingClientRect().right <= innerWidth-7);
  await touch('touchStart', [{ x: 240, y: 410, id: 3 }]);
  await touch('touchCancel', []);
  await page.waitForFunction(() => !sending && !queue.length && fingers.size === 0);
  assert.equal(events.at(-1).phase, 'cancel');
  assert.deepEqual(errors, []);
  console.log('PASS: two independent contacts, release, cancel, RTT statistics and rotation with mocked game.');
}

(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try { await check(browser); } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
