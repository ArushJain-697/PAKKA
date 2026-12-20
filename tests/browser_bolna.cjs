const assert = require('node:assert/strict');
const fs = require('node:fs');
const {spawn} = require('node:child_process');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright-core');
const out = process.env.UI_OUTPUT || '/private/tmp/pakka-ui';
const base = 'http://127.0.0.1:8767';

// The SDK/audio and remote API responses are simulated. HTTP, storage and review validation are real.
const sdkFixture = `window.BolnaWebCall = class {
  constructor(options) { this.options=options; this.events={}; this.lines=[]; window.fixtureCall=this; }
  on(name,fn) { this.events[name]=fn; }
  async start() {
    if (window.rejectMic) { const e={code:'microphone_denied'}; this.events.error?.(e); throw new Error('Microphone denied'); }
    this.session=await this.options.getSession(); this.active=true; this.events['call-start']?.();
  }
  async stop() { this.active=false; this.stopped=true; this.events['call-end']?.({reason:'local-hangup'}); }
  setMuted(value) { this.muted=value; }
  getTranscript() { return this.lines; }
  speak(lines) { this.lines=lines; this.events.transcript?.({}); }
};`;

(async () => {
  const fixture = spawn('python3',['tests/bolna_fixture.py'],{stdio:['ignore','pipe','pipe']});
  const ready = new Promise((resolve,reject) => {
    fixture.stdout.once('data',resolve); fixture.once('error',reject);
    fixture.once('exit',code=>reject(new Error(`Fixture exited ${code}`)));
  });
  let browser;
  const checks = [], errors = [];
  const pass = name => { checks.push(name); console.log('PASS',name); };
  try {
    await ready;
    browser=await chromium.launch({executablePath:process.env.BROWSER_PATH,headless:true});
    const context=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:'reduce',acceptDownloads:true});
    const page=await context.newPage();
    page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/bolna-web-call-3.2.0.js', route=>route.fulfill({contentType:'text/javascript',body:sdkFixture}));
    const layout=async name=>{
      for (const width of [320,390,768,1024,1440]) {
        await page.setViewportSize({width,height:1000});
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,`${name}: ${width}`);
        assert.equal(await page.locator('h1:visible').count(),1);
        if ([390,1440].includes(width)) await page.screenshot({path:`${out}/bolna-${name}-${width}.png`,fullPage:true});
      }
      pass(`${name}: five widths without overflow`);
    };
    const start=async()=>{
      await page.locator('#consent').check();
      await page.getByRole('button',{name:'Start the call',exact:true}).click();
    };
    await page.goto(base);
    await layout('landing');
    await page.getByText('What is happening behind the call?',{exact:true}).click();
    assert.match(await page.locator('#how').innerText(),/Python server/);
    await page.getByRole('link',{name:'Play the recruiter',exact:true}).click();
    await page.getByRole('button',{name:'Start the call',exact:true}).waitFor();
    assert.equal(await page.locator('#processors').innerText(),'Bolna and Sarvam');
    await page.keyboard.press('Tab');
    await layout('setup-fixture');
    await page.locator('#access-code').fill('judge-only');
    await page.evaluate(()=>{window.rejectMic=true;});
    await start();
    await page.getByText('Microphone access was declined.',{exact:false}).waitFor();
    await page.evaluate(()=>{window.rejectMic=false;});
    await page.locator('#access-code').fill('wrong');
    await start();
    await page.getByText('That access code did not match.',{exact:false}).waitFor();
    pass('Microphone denial and wrong code return useful errors');
    await page.locator('#access-code').fill('judge-only');
    await page.getByText('Change the ad',{exact:true}).click();
    await page.locator('#job').fill('[WAIT] Packing. 14000 in hand. No joining fee.');
    await start();
    await page.getByRole('button',{name:'End & review',exact:true}).waitFor();
    await page.getByRole('button',{name:'Mute microphone',exact:true}).click();
    assert.equal(await page.evaluate(()=>window.fixtureCall.muted),true);
    await page.getByRole('button',{name:'Unmute microphone',exact:true}).click();
    assert.equal(await page.evaluate(()=>window.fixtureCall.muted),false);
    await page.evaluate(()=>window.fixtureCall.speak([{id:'1',role:'user',text:'This preview is deliberately different from the provider record.'}]));
    await layout('conversation-fixture');
    await page.getByRole('button',{name:'End & review',exact:true}).click();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    assert.equal(await page.evaluate(()=>window.fixtureCall.stopped),true);
    assert.match(await page.locator('#findings').innerText(),/1800/);
    assert.doesNotMatch(await page.locator('#transcript').innerText(),/deliberately different/);
    const recordURL=page.url();
    const id=new URLSearchParams(new URL(recordURL).hash.slice(1)).get('record');
    const fake=await context.request.post(base+'/api/voice/event',{data:{id,action:'review',review:{answers:[],findings:[]}}});
    assert.equal(fake.status(),400);
    await layout('hold-fixture');
    pass('Late provider transcript replaces preview; browser cannot submit the verdict');
    const downloadReady=page.waitForEvent('download');
    await page.getByRole('button',{name:'Download call brief',exact:true}).click();
    const download=await downloadReady;
    const brief=fs.readFileSync(await download.path(),'utf8');
    assert.match(brief,/1800/); assert.match(brief,/Still unanswered/);
    await page.reload();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    pass('Readable brief and saved result retain the actual call');
    await page.getByRole('button',{name:'Try Suman',exact:true}).click();
    await page.locator('#access-code').fill('judge-only');
    await page.getByText('Change the ad',{exact:true}).click();
    await page.locator('#job').fill('[REFUSE] Packing. No joining fee.');
    await start();
    await page.getByRole('button',{name:'End & review',exact:true}).waitFor();
    await page.evaluate(()=>window.fixtureCall.events['call-end']({reason:'remote-hangup'}));
    await page.getByRole('heading',{name:'Some questions remain',exact:true}).waitFor();
    assert.equal(await page.locator('#findings .finding').count(),0);
    await page.getByText('Still unanswered',{exact:true}).click();
    assert.equal(await page.locator('#unanswered li').count(),4);
    await layout('refusal-fixture');
    pass('Recruiter hangup produces unanswered questions, never a fraud accusation');
    await page.getByRole('button',{name:'Try Suraj',exact:true}).click();
    await page.locator('#job').fill('[RETRY] Packing. No joining fee.');
    await start();
    await page.getByRole('button',{name:'End & review',exact:true}).waitFor();
    await page.getByRole('button',{name:'End & review',exact:true}).click();
    await page.getByRole('heading',{name:'No conclusion yet',exact:true}).waitFor();
    await page.getByRole('button',{name:'Finish the review',exact:true}).waitFor();
    await layout('retry-fixture');
    const retryURL=page.url();
    await page.reload();
    await page.getByRole('button',{name:'Finish the review',exact:true}).click();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    assert.equal(page.url(),retryURL);
    pass('Review failure survives reload and retries without another call');
    assert.deepEqual(errors,[]);
    pass('No uncaught browser errors');
    fs.writeFileSync(`${out}/bolna-checks.json`,JSON.stringify({checks,provider:'mocked; real voice still requires rehearsal'},null,2));
  } finally { await browser?.close(); fixture.kill(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
