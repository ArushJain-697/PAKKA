/* Run against a fresh local demo. PLAYWRIGHT_MODULE and BROWSER_PATH may point to existing installations. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright-core');
const base = process.env.DEMO_URL || 'http://127.0.0.1:8765';
const out = process.env.UI_OUTPUT || '/private/tmp/pakka-ui';
const checks = [];
const pass = (name) => { checks.push(name); console.log('PASS', name); };

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.BROWSER_PATH, headless: true });
  try {
    const context = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    const goto = async (path) => { await page.goto(base + path); await page.waitForLoadState('networkidle'); };
    const text = (selector) => page.locator(selector).innerText();
    const reset = async (route) => {
      const response = await context.request.post(base + route, { data: {} });
      assert.equal(response.ok(), true);
    };
    const waitText = (selector, value) => page.waitForFunction(({selector,value}) => document.querySelector(selector)?.textContent.includes(value), {selector,value});

    await goto('/judwa');
    await page.locator('#start').click();
    assert.equal(await page.locator('#rows .wait').count(), 4);
    assert.match(await text('#banner'), /Suraj/);
    await page.locator('#to-verdict').click();
    assert.equal(await page.locator('#rows .wait').count(), 0);
    assert.equal(await page.locator('#rows .bad').count(), 3);
    await page.locator('#to-verdict').click();
    assert.equal(await text('#stamp'), 'Blocked');
    await page.locator('#more summary').click();
    assert.equal(await page.locator('#more li').count(), 5);
    await page.locator('#follow-up summary').click();
    await page.locator('#again').click();
    await waitText('#again-result', 'Still on hold');
    await page.locator('#tamper').click();
    await waitText('#seal', 'Change detected');
    await page.locator('#speak').click();
    await page.locator('#lang').click();
    assert.equal(await page.locator('#line-hi').isVisible(), true);
    assert.equal(await page.locator('#line-en').isVisible(), false);
    await page.locator('#lang').click();
    pass('Guided comparison, all findings, saved-record example, company-name check, language and voice feedback');

    await page.locator('#to-try').click();
    await waitText('#live-word', 'Nothing found');
    await page.locator('[data-key="suman-pay-1"]').click();
    await waitText('#live-word', 'On hold');
    await page.locator('[data-question="fee"]').click();
    await page.locator('[data-key="suman-fee-1"]').click();
    await waitText('#live-word', 'Blocked');
    await page.locator('[data-key="suman-fee-0"]').click();
    await page.locator('[data-question="pay"]').click();
    assert.equal(await page.locator('[data-key="suman-pay-1"]').getAttribute('aria-pressed'), 'true');
    await page.locator('[data-key="suman-pay-2"]').click();
    await waitText('#live-word', 'Incomplete');
    await page.locator('[data-key="suman-pay-0"]').click();
    await waitText('#live-word', 'Nothing found');
    await page.locator('.typing summary').click();
    await page.locator('#typed [name="who"]').selectOption('suman');
    await page.locator('#typed [name="goal"]').selectOption('fee');
    await page.locator('#typed [name="reply"]').fill('1500 security jama karna hoga');
    await page.locator('#typed button').click();
    await waitText('#live-word', 'Blocked');
    assert.match(await text('#pick-question'), /pay to join/);
    await page.locator('#reset').click();
    assert.equal(await page.locator('[data-step="1"]').isVisible(), true);
    await page.locator('[data-go="4"]').click();
    await waitText('#live-word', 'Nothing found');
    await page.goBack();
    assert.equal(await page.locator('[data-step="1"]').isVisible(), true);
    pass('All four results, one-question switching, retained selections, typed replies, reset and browser Back');

    await goto('/judwa#step-4');
    await waitText('#live-word', 'Nothing found');
    await page.route('**/api/judwa', route => route.abort());
    await page.locator('[data-key="suman-pay-1"]').click();
    await waitText('#live-word', 'Check unavailable');
    assert.equal(await page.locator('#error').isVisible(), true);
    await page.unroute('**/api/judwa');
    await page.locator('#retry').click();
    await waitText('#live-word', 'On hold');
    assert.equal(await page.locator('#error').isVisible(), false);
    pass('Failed check clears stale verdict, preserves answers and retries successfully');

    await reset('/api/reset');
    await goto('/stage');
    for (let i = 1; i <= 6; i++) {
      await page.locator('#advance').click();
      await waitText('#stage-progress', `${i} of 6`);
    }
    assert.equal(await page.locator('#advance').isVisible(), false);
    assert.equal(await page.locator('#onward').isVisible(), true);
    assert.match(await text('#board'), /Job blocked/);
    await page.getByText('See the payment record', {exact:true}).click();
    assert.match(await text('#story-record'), /350/);
    await page.getByText('Try answering an employer check call', {exact:true}).click();
    await page.locator('#call-form button').click();
    await waitText('#call-result', 'After the call');
    await page.locator('#call-result summary').click();
    assert.ok(await page.locator('#call-result li').count() > 0);
    await page.getByText('Check a message for a joining fee', {exact:true}).click();
    await page.locator('#forward-form button').click();
    await waitText('#forward-result', 'Do not pay');
    await page.locator('#forward-form textarea').fill('Packing work 14000 mahina. Koi fees nahi.');
    await page.locator('#forward-form button').click();
    await waitText('#forward-result', 'found no request');
    await page.getByText('Compare two more example jobs', {exact:true}).click();
    assert.equal(await page.locator('#split article').count(), 2);
    await page.locator('#reset').click();
    await waitText('#stage-progress', 'Before the first day');
    pass('Six payment steps, final onward action, saved records, call form, fee checker, examples and reset');

    await reset('/api/restart');
    await goto('/worker');
    assert.equal(await page.locator('#jobs .parchi').count(), 1);
    await page.locator('[data-key="choose-ludhiana"]').click();
    assert.match(await text('#selected-job-title'), /Ludhiana/);
    await page.locator('[data-key="choose-electricals"]').click();
    await page.locator('#jobs summary').first().click();
    assert.equal(await page.locator('#jobs table').isVisible(), true);
    await page.locator('#lang').click();
    assert.equal(await page.locator('html').getAttribute('lang'), 'hi');
    await page.locator('#lang').click();
    await page.locator('[data-key="listen-electricals"]').click();
    await page.locator('[data-key="want-electricals"]').click();
    await waitText('#jobs', 'Wait until the employer');
    pass('Worker job selection, cost details, language, voice feedback and interest action');

    await goto('/employer');
    await page.locator('[data-key="pick-electricals"]').click();
    await page.locator('[data-key="lock"]').click();
    await waitText('#job', 'Wages are locked');
    assert.equal(await page.locator('[data-key="again"]').count(), 0);
    await goto('/worker');
    await page.locator('[data-key="accept-electricals"]').click();
    await waitText('#jobs', 'I came to work today');
    await page.locator('[data-key="present-electricals"]').click();
    await waitText('#jobs', 'Your days');
    await page.locator('[data-key="sheet-electricals"]').click();
    await page.waitForSelector('.receipt a');
    const downloadEvent = page.waitForEvent('download');
    await page.locator('.receipt a').first().click();
    const download = await downloadEvent;
    assert.match(download.suggestedFilename(), /pakka-receipt/);
    pass('Employer wage lock, frozen call controls, worker acceptance, day payment and receipt download');

    await goto('/board');
    await page.locator('#pause').click();
    assert.equal(await page.locator('#pause').getAttribute('aria-pressed'), 'true');
    await page.locator('#pause').click();
    await page.getByText('Saved records and questions for the next job', {exact:true}).click();
    assert.equal(await page.locator('#ledger a').isVisible(), true);
    assert.match(await text('#totals'), /paid to workers/);
    await goto('/desk');
    await page.locator('main .fold summary').click();
    assert.ok((await text('#queue')).length > 0);
    await page.locator('#restart').click();
    await waitText('#status', 'Demo data reset');
    await goto('/proof');
    await page.getByText('How these were measured', {exact:true}).click();
    await page.getByText('Detailed test results', {exact:true}).click();
    assert.ok(await page.locator('#proof table').count() >= 3);
    pass('Board pause/resume and records, desk queue/reset, proof disclosures and tables');

    for (const width of [320,390,768,1024,1440]) {
      await page.setViewportSize({width,height:900});
      for (const route of ['/','/play','/judwa','/judwa#step-2','/judwa#end','/judwa#step-4','/stage','/proof','/worker','/employer','/board','/desk']) {
        await page.goto(base+route);
        await page.waitForLoadState('networkidle');
        const dimensions = await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,viewport:innerWidth}));
        assert.ok(dimensions.scroll <= dimensions.viewport, `${route} overflows at ${width}: ${JSON.stringify(dimensions)}`);
        assert.equal(await page.locator('main').count(),1);
        assert.equal(await page.locator('h1:visible').count(),1);
      }
    }
    pass('60 viewport checks: all screens fit at 320, 390, 768, 1024 and 1440 pixels with one visible main heading');

    await page.setViewportSize({width:390,height:844});
    await goto('/judwa');
    await page.locator('.side summary').click();
    assert.equal(await page.locator('.side details').getAttribute('open'), '');
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('.side details').getAttribute('open'), null);
    assert.equal(await page.locator('.side summary').evaluate(el=>el===document.activeElement),true);
    await page.locator('#start').focus();
    await page.keyboard.press('Enter');
    assert.equal(await page.locator('[data-step="2"]').isVisible(), true);
    await page.locator('#to-verdict').focus();
    assert.notEqual(await page.locator('#to-verdict').evaluate(el=>getComputedStyle(el).outlineStyle),'none');
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.locator('#to-verdict').click();
    assert.equal(await page.locator('#rows .new').first().evaluate(el=>getComputedStyle(el).animationName),'none');
    await page.locator('.reply-detail summary').click();
    assert.match(await text('#reply-lines'), /security on arrival/);
    pass('Phone menu, Escape focus return, keyboard step advance, visible focus and reduced motion');
    assert.deepEqual(errors,[]);
    pass('No browser JavaScript errors');
    fs.writeFileSync(out+'/checks.json',JSON.stringify({checks,errors},null,2));
  } finally { await browser.close(); }
})().catch(error=>{ console.error(error);process.exitCode=1; });
