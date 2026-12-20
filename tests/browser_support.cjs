const assert = require('node:assert/strict');
const fs = require('node:fs');
const {spawn} = require('node:child_process');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright-core');
const out = process.env.UI_OUTPUT || '/private/tmp/pakka-ui';
const base = 'http://127.0.0.1:8768';
const sdkFixture = `window.BolnaWebCall = class {
  constructor(options) { this.options=options; this.events={}; this.lines=[]; }
  on(name,fn) { this.events[name]=fn; }
  async start() { this.session=await this.options.getSession(); this.events['call-start']?.(); }
  async stop() { this.events['call-end']?.({reason:'local-hangup'}); }
  setMuted(value) { this.muted=value; }
  getTranscript() { return this.lines; }
};`;

(async () => {
  fs.mkdirSync(out,{recursive:true});
  const fixture=spawn('python3',['tests/support_fixture.py'],{stdio:['ignore','pipe','pipe']});
  let providerLog=''; fixture.stderr.on('data', data=>providerLog+=data);
  const ready=new Promise((resolve,reject)=>{fixture.stdout.once('data',resolve);fixture.once('error',reject);fixture.once('exit',code=>reject(new Error(`Fixture exited ${code}: ${providerLog}`)));});
  let browser;
  const checks=[],errors=[];
  const pass=name=>{checks.push(name);console.log('PASS',name);};
  try {
    await ready;
    browser=await chromium.launch({executablePath:process.env.BROWSER_PATH,headless:true});
    const context=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:'reduce',acceptDownloads:true});
    const page=await context.newPage(); page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/bolna-web-call-3.2.0.js',route=>route.fulfill({contentType:'text/javascript',body:sdkFixture}));
    const layout=async name=>{
      for(const width of [320,390,768,1024,1440]) {
        await page.setViewportSize({width,height:1000});
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,`${name}: ${width}px`);
        assert.equal(await page.locator('h1:visible').count(),1,`${name}: one page heading`);
        if([390,1440].includes(width)) await page.screenshot({path:`${out}/support-${name}-${width}.png`,fullPage:true});
      }
      pass(`${name}: five widths without overflow`);
    };
    const saved=async()=>{await page.getByText('Saved to this worker record.',{exact:true}).waitFor();};
    await page.goto(base+'/help'); await page.locator('#unlock:visible').waitFor();
    await page.locator('#desk-code').fill('judge-only'); await page.locator('#unlock-form button').click();
    await page.getByText('Enter the helper access code.',{exact:false}).waitFor();
    await page.locator('#desk-code').fill('helper-only'); await page.locator('#unlock-form button').click();
    await page.locator('#home:visible').waitFor(); await layout('empty');
    await page.locator('#new-case').click();
    await page.locator('#worker-name').fill('Suman · demo'); await page.locator('#language').selectOption('hi-IN'); await page.locator('#home-district').fill('Bahraich, Uttar Pradesh');
    await layout('intake');
    await page.locator('#intake-next').click(); await page.locator('#job-offer').fill('Packing in Ludhiana. 14000 rupees in hand. Free room. No joining fee.'); await page.locator('#job-place').fill('Ludhiana, Punjab'); await page.locator('#ncs-claimed').check();
    await page.locator('#intake-next').click(); await page.locator('#helper-name').fill('Demo placement officer'); await page.locator('#save-consent').check(); await page.locator('#followup-consent').check();
    await page.locator('#intake-next').click(); await page.locator('#record:visible').waitFor();
    const caseUrl=page.url(), id=new URLSearchParams(new URL(caseUrl).hash.slice(1)).get('id');
    const inviteReply=await context.request.post(base+'/api/support',{headers:{'X-Pakka-Desk-Code':'helper-only'},data:{action:'invite',id}});
    const invitation=(await inviteReply.json()).token;
    const guest=await browser.newContext({viewport:{width:390,height:844}});
    const guestPage=await guest.newPage();
    await guestPage.goto(base+'/call#worker_invite='+invitation);
    await guestPage.getByRole('button',{name:'Start the call',exact:true}).waitFor();
    assert.equal(await guestPage.locator('#edit-ad').isVisible(),false);
    assert.match(await guestPage.locator('#ad-preview').innerText(),/14000/);
    assert.equal((await guest.request.post(base+'/api/support',{data:{action:'read',id}})).status(),403);
    await guest.close();
    pass('Judge invitation shows the offer in a separate browser without helper access');
    assert.match(await page.locator('#ncs-route').innerText(),/not connected to NCS/);
    await layout('offer');
    await page.locator('#start-call').click(); await page.getByRole('button',{name:'Start the call',exact:true}).waitFor();
    assert.match(await page.locator('#ad-preview').innerText(),/14000/);
    assert.equal(await page.locator('#edit-ad').isVisible(),false);
    await page.locator('#access-code').fill('judge-only'); await page.locator('#consent').check(); await page.locator('#start').click();
    await page.getByRole('button',{name:'End & review',exact:true}).waitFor(); await page.locator('#end').click();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor(); await page.locator('#worker-record-link').click();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    pass('Saved worker offer starts a roleplay and receives its provider review automatically');
    await page.locator('[data-tab=message]').click(); await page.locator('#prepare-message').click(); await page.locator('#message-content:visible').waitFor();
    assert.match(await page.locator('#translated-message').innerText(),/1800/); assert.match(await page.locator('#original-message').textContent(),/not been verified/);
    await page.locator('#speak-message').click(); await page.locator('#worker-audio:visible').waitFor();
    const downloadReady=page.waitForEvent('download'); await page.locator('#download-audio').click(); const audio=await downloadReady;
    assert.equal(fs.readFileSync(await audio.path()).subarray(0,3).toString(),'ID3');
    await layout('message-fixture');
    await page.locator('#phone-section > summary').click(); await page.getByText('Add or update callback permission',{exact:true}).click();
    await page.locator('#contact-phone').fill('9876543210'); await page.locator('#contact-consent').check(); await page.locator('#contact-form button').click(); await saved();
    await page.locator('#callback-consent').check(); await page.locator('#callback-checked').check(); await page.locator('#callback-start').click(); await page.getByText('Phone call: queued',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Check call status',exact:true}).click(); await page.getByText('Phone call: completed',{exact:true}).waitFor();
    await page.getByText('Read the phone conversation',{exact:true}).click(); assert.match(await page.locator('#callbacks').innerText(),/Recipient: Yes/);
    pass('Translated update, cached audio download and consented callback use provider adapters (mocked)');
    await page.locator('[data-tab=plan]').click(); await page.locator('#plan-helper').fill('Neha · demo officer'); await page.locator('#plan-action').fill('Check the deposit with the employer through an independent contact.'); await page.locator('#plan-note').fill('The payment demand still needs checking.'); await page.locator('#plan-status').selectOption('checking'); await page.locator('#plan-form button').click(); await saved();
    await page.reload(); await page.locator('#plan-panel:visible').waitFor(); assert.equal(await page.locator('#plan-helper').inputValue(),'Neha · demo officer'); await layout('followup');
    await page.locator('[data-tab=offer]').click(); await page.locator('#independent-check > summary').click(); await page.locator('#check-method').selectOption('ncs'); await page.locator('#check-note').fill('Demo note: the claimed NCS association has not been confirmed.'); await page.locator('#check-form button').click(); await saved();
    assert.equal(await page.locator('#case-status').innerText(),'Being checked');
    pass('Named follow-up survives reload; recording an NCS check does not clear the job');
    await page.locator('[data-tab=after]').click(); await page.locator('#open-schedule').click();
    const iso=new Date().toISOString().slice(0,10); await page.locator('#joined-on').fill(iso); await page.locator('#first-payday').fill(iso); await page.locator('#schedule-form button').click(); await saved();
    await page.locator('#open-report').click(); await page.locator('#report-consent').check(); await page.locator('#report-next').click();
    for(const [index,status,quote] of [[0,'as_promised','The room is free, as promised.'],[1,'unknown',''],[2,'concern','They kept my original certificate when I arrived.'],[3,'unknown','']]) {
      await page.locator('#report-answer').selectOption(status); await page.locator('#report-quote').fill(quote);
      if(index===2) await layout('worker-answer');
      await page.locator('#report-next').click();
    }
    await saved(); assert.equal(await page.locator('#case-status').innerText(),'Needs follow-up'); assert.match(await page.locator('#worker-reports').innerText(),/original certificate/); await layout('worker-report');
    const recordReady=page.waitForEvent('download'); await page.locator('#download-case').click(); const record=await recordReady; const json=JSON.parse(fs.readFileSync(await record.path(),'utf8'));
    assert.equal(json.reports[0].answers.documents.quote,'They kept my original certificate when I arrived.'); assert.equal(json.calls.length,1); assert.equal(json.callbacks.length,1);
    assert.doesNotMatch(JSON.stringify(json),/test-bolna-secret|private-test-key|test-sarvam-secret/);
    pass('Post-joining answers preserve the worker’s words, leave missing answers open and reopen follow-up');
    await page.goto(base+'/help'); await page.locator('#home:visible').waitFor(); assert.match(await page.locator('#case-list').innerText(),/Suman/); await layout('saved-list');
    await page.locator('#lock').click(); await page.locator('#unlock:visible').waitFor();
    assert.equal(await page.evaluate(()=>sessionStorage.getItem('pakka-helper-code')),null);
    await page.reload(); await page.locator('#unlock:visible').waitFor();
    await page.keyboard.press('Tab');
    assert.equal(await page.evaluate(()=>document.activeElement.classList.contains('skip')),true);
    assert.ok(await page.locator('.skip').evaluate(element=>element.getBoundingClientRect().top>=0));
    assert.deepEqual(errors,[]); pass('Desk lock clears tab access; no uncaught browser errors');
    fs.writeFileSync(`${out}/support-checks.json`,JSON.stringify({checks,providers:'Simulated. No external calls or real speech synthesis were made.',caseId:id},null,2));
  } catch(error) { console.error(providerLog.slice(-5000)); throw error; }
  finally { await browser?.close(); fixture.kill(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
