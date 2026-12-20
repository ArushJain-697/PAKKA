const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright-core');
const base = process.env.DEMO_URL || 'http://127.0.0.1:8765';
const out = process.env.UI_OUTPUT || '/private/tmp/pakka-ui';

(async () => {
  fs.mkdirSync(out, {recursive:true});
  const browser = await chromium.launch({executablePath:process.env.BROWSER_PATH,headless:true});
  const checks = [];
  const pass = name => { checks.push(name); console.log('PASS', name); };
  try {
    const context = await browser.newContext({viewport:{width:1440,height:1000}});
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const click = async name => {
      await page.getByRole('button', {name,exact:true}).click();
      await page.waitForFunction(() => document.querySelector('#workspace').getAttribute('aria-busy') === 'false');
      assert.equal(await page.locator('#status.error').count(),0,await page.locator('#status').innerText());
    };
    const get = async () => {
      const id = new URL(page.url()).searchParams.get('run');
      const response = await context.request.get(`${base}/api/run?id=${id}`);
      assert.equal(response.ok(),true);
      return response.json();
    };
    const layout = async name => {
      for (const width of [320,390,768,1024,1440]) {
        await page.setViewportSize({width,height:900});
        const bounds = await page.evaluate(() => ({width:innerWidth,scroll:document.documentElement.scrollWidth}));
        assert.ok(bounds.scroll<=bounds.width,`${name} ${width}: ${JSON.stringify(bounds)}`);
        assert.equal(await page.locator('h1:visible').count(),1);
        const ids = await page.evaluate(() => [...document.querySelectorAll('[id]')].map(el=>el.id));
        assert.equal(new Set(ids).size,ids.length,`${name} has duplicate IDs`);
        if (width===390 || width===1440) await page.screenshot({path:`${out}/journey-${name}-${width}.png`,fullPage:true});
      }
    };
    const post = async ({pay=16900,fee=false,away=false}={}) => {
      await page.goto(base+'/play');
      await page.waitForSelector('#create-job');
      await page.getByLabel('Business name').fill('Judge Workshop');
      await page.getByLabel('Job title',{exact:true}).fill('Packing helper');
      await page.getByLabel('Monthly take-home pay').fill(String(pay));
      if (away) await page.getByLabel('Place').selectOption('ludhiana');
      if (fee) {
        await page.getByText('Other promises in the ad',{exact:true}).click();
        await page.getByLabel('Job message').fill('Registration fee 1500 bhejo before joining.');
      }
      await click('Save and check this job');
      return get();
    };
    const check = async (pay=16900, room='0') => {
      await click('Start the check');
      const answers = {in_hand:String(pay),cuts:'none',pre_wage_payment:'no',pay_day:'7th by bank transfer',
        hours:'8 hours, Sunday off',festival_leave_days:'0',position_open:'yes',room_charge:room,yearly_fare:'yes'};
      let data=await get();
      for (let limit=0;!data.job.call.done && limit<30;limit++) {
        if (data.job.call.readback) await click('Yes, save this answer');
        else {
          await page.getByLabel('Employer’s answer').fill(answers[data.job.call.field]);
          await click('Check this answer');
        }
        data=await get();
      }
      assert.equal(data.job.call.done,true);
      return data;
    };
    const work = async () => {
      await click('I’m interested');
      await click('Reserve this amount');
      await click('Accept this job');
      const data = await get();
      if (data.actions.includes('fare')) await click('Pay the simulated fare');
      await click('Record day 1');
    };

    await page.goto(base+'/play');
    await page.waitForSelector('#create-job');
    await layout('create');
    let data=await post();
    const savedURL=page.url();
    assert.equal(data.job.listed_pay,16900);
    await click('Start the check');
    await page.getByLabel('Employer’s answer').fill('16900');
    await click('Check this answer');
    await layout('confirm');
    await page.reload();
    await page.waitForSelector('[data-key="call_key"]');
    assert.match(await page.locator('#task-title').innerText(),/get that right/);
    await click('Change my answer');
    await page.getByLabel('Employer’s answer').fill('16900');
    await click('Check this answer');
    await click('Yes, save this answer');
    data=await get();
    const answers={cuts:'none',pre_wage_payment:'no',pay_day:'7th by bank transfer',hours:'8 hours, Sunday off',festival_leave_days:'0',position_open:'yes'};
    while (!data.job.call.done) {
      if (data.job.call.readback) await click('Yes, save this answer');
      else { await page.getByLabel('Employer’s answer').fill(answers[data.job.call.field]); await click('Check this answer'); }
      data=await get();
    }
    assert.equal(data.job.label,'Checked');
    await layout('checked');
    await work();
    assert.match(await page.locator('#workspace').innerText(),/650/);
    await layout('work');
    pass('Custom job, typed checks, correction, confirmations, reload, agreement and calculated daily payment');

    const before=await get();
    await page.route('**/api/run', async route => { await route.fetch(); await route.abort(); });
    await page.getByRole('button',{name:'Record day 2',exact:true}).click();
    await page.waitForSelector('#status.error');
    await page.unroute('**/api/run');
    await click('Record day 2');
    data=await get();
    assert.equal(data.revision,before.revision+1);
    assert.equal(data.job.days.length,2);
    assert.equal(data.money.wages_paid,1300);
    pass('Lost server reply retries without duplicating the recorded day or payment');

    await click('Go to payday');
    assert.equal(await page.getByRole('button',{name:'Employer',exact:true}).getAttribute('aria-pressed'),'true');
    assert.equal(await page.getByRole('button',{name:'Worker · Ravi',exact:true}).getAttribute('aria-pressed'),'false');
    await page.getByLabel('Amount paid now').fill('14600');
    await layout('payday');
    await click('Record this payment');
    assert.equal((await get()).job.pay_result,null);
    assert.equal(await page.getByText('14,600',{exact:false}).count(),0);
    await click('I received less');
    data=await get();
    assert.equal(data.job.pay_result,'SHORT');
    assert.equal(data.money.shortfall,1000);
    assert.equal(data.job.label,'On hold');
    await layout('short');
    await page.getByText('Record why the promise broke',{exact:true}).click();
    await click('An unexpected uniform deduction');
    assert.match(await page.locator('#workspace').innerText(),/uniform cut/);
    const downloading=page.waitForEvent('download');
    await page.getByRole('button',{name:'Download the worker’s record',exact:true}).click();
    assert.equal((await downloading).suggestedFilename(),'pakka-worker-record.txt');
    await page.getByText(`Saved record · ${data.revision+1} actions`,{exact:true}).click();
    await page.getByText('Payments in this run',{exact:true}).click();
    assert.equal(await page.locator('.flow').count(),3);
    await click('Reload from server');
    assert.match(await page.locator('#task-title').innerText(),/paid less/);
    pass('Independent payday answers, computed shortfall, held job, reason, receipt and saved payment entries');

    await post({fee:true});
    assert.equal((await get()).job.label,'Blocked');
    assert.equal(await page.getByRole('button',{name:'Start the check'}).count(),0);
    await layout('blocked');
    pass('An actual fee in user-entered text blocks the workflow before the check');

    await post({pay:16000,away:true});
    data=await check(13000);
    assert.equal(data.job.label,'Blocked');
    await click('Use the confirmed terms');
    assert.equal((await get()).job.promised_pay,13000);
    await work();
    data=await get();
    assert.equal(data.job.fare_paid,600);
    assert.equal(data.money.wages_paid,500);
    await click('Go to payday');
    await click('Worker · Ravi');
    await click('Yes, I received it all');
    await page.getByLabel('Amount paid now').fill('12500');
    await click('Record this payment');
    assert.equal((await get()).job.pay_result,'FULL');
    await layout('full');
    pass('Changed wage requires corrected terms; travel fare is enforced; worker-first payday reconciles correctly');

    await page.goto(savedURL);
    await page.waitForSelector('#task-title');
    assert.equal((await get()).job.pay_result,'SHORT');
    const stale=await get();
    assert.equal(stale.job.days.length,2);
    pass('Separate saved runs retain independent outcomes');
    assert.deepEqual(errors,[]);
    pass('40 responsive state checks, unique IDs, no overflow and no browser errors');
    fs.writeFileSync(out+'/journey-checks.json',JSON.stringify({checks,errors},null,2));
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
