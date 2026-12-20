const assert = require('node:assert/strict');
const fs = require('node:fs');
const {spawn} = require('node:child_process');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright-core');
const base = process.env.DEMO_URL || 'http://127.0.0.1:8765';
const out = process.env.UI_OUTPUT || '/private/tmp/pakka-ui';

(async () => {
  const fixture = spawn('python3', ['tests/voice_fixture.py'], {stdio:['ignore','pipe','pipe']});
  const fixtureReady = new Promise((resolve, reject) => {
    fixture.stdout.once('data', resolve);
    fixture.once('error', reject);
    fixture.once('exit', code => reject(new Error(`Fixture exited ${code}`)));
  });
  let browser;
  const checks = [];
  const pass = name => { checks.push(name); console.log('PASS', name); };
  try {
    await fixtureReady;
    browser = await chromium.launch({executablePath:process.env.BROWSER_PATH, headless:true});
    const context = await browser.newContext({viewport:{width:1440,height:1000}, reducedMotion:'reduce', acceptDownloads:true});
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const layout = async name => {
      for (const width of [320,390,768,1024,1440]) {
        await page.setViewportSize({width,height:1000});
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, `${name} ${width}`);
        assert.equal(await page.locator('h1:visible').count(), 1);
        if ([390,1440].includes(width)) await page.screenshot({path:`${out}/voice-${name}-${width}.png`,fullPage:true});
      }
      pass(`${name}: five widths, no overflow`);
    };
    await page.goto(base+'/call');
    await page.getByRole('button',{name:'Calling isn’t connected',exact:true}).waitFor();
    assert.equal(await page.locator('#start').isDisabled(),true);
    await page.keyboard.press('Tab');
    assert.equal(await page.evaluate(()=>document.activeElement.className),'skip');
    assert.equal(await page.evaluate(()=>getComputedStyle(document.activeElement).outlineStyle),'solid');
    await page.keyboard.press('Enter');
    pass('Keyboard skip link has a visible focus ring');
    await layout('unconfigured');
    await page.getByText('Set up calling',{exact:true}).click();
    await page.getByRole('button',{name:'Check connection setup',exact:true}).click();
    await page.getByRole('button',{name:'Calling isn’t connected',exact:true}).waitFor();
    await page.getByRole('button',{name:'Copy invitation link',exact:true}).click();
    assert.match(await page.locator('#share-status').innerText(), /local rehearsal/);
    pass('Missing key is honest; setup retry and local-sharing message work');

    // Simulate transport events only. Speech quality and model behaviour require a real key.
    await context.addInitScript(() => {
      window.fixtureTracks = [];
      navigator.mediaDevices.getUserMedia = async () => {
        if (window.rejectMic) throw new DOMException('Denied','NotAllowedError');
        const track = {enabled:true, stopped:false, stop(){this.stopped=true;}};
        window.fixtureTracks.push(track);
        return {getTracks:()=>[track], getAudioTracks:()=>[track]};
      };
      window.RTCPeerConnection = class {
        addTrack() {}
        createDataChannel() {
          window.voiceChannel = this.channel = {readyState:'connecting',
            close(){this.readyState='closed';},
            send(raw) {
              const event = JSON.parse(raw);
              window.sentEvents.push(event);
              if (event.type==='response.create' && event.response?.tool_choice?.name==='save_call_review') {
                setTimeout(()=>window.emitVoice({type:'response.done',response:{status:'completed',output:[{
                  type:'function_call',name:'save_call_review',arguments:JSON.stringify(window.fixtureReview)
                }]}}),100);
              }
            }};
          return this.channel;
        }
        async createOffer(){return {type:'offer',sdp:'v=0\r\nfixture-offer'};}
        async setLocalDescription(){}
        async setRemoteDescription(){this.channel.readyState='open';this.channel.onopen();}
        close(){this.connectionState='closed';}
      };
      window.sentEvents = [];
      window.emitVoice = event => window.voiceChannel.onmessage({data:JSON.stringify(event)});
    });
    const start = async () => {
      await page.locator('#consent').check();
      await page.getByRole('button',{name:'Start the call',exact:true}).click();
    };
    await page.goto('http://127.0.0.1:8766/call#invite=judge-only');
    await page.getByRole('button',{name:'Start the call',exact:true}).waitFor();
    assert.equal(new URL(page.url()).hash,'');
    assert.equal(await page.locator('#access-code').inputValue(),'judge-only');
    await page.evaluate(()=>{window.rejectMic=true;});
    await start();
    await page.getByText('Microphone access was declined.',{exact:false}).waitFor();
    assert.equal(await page.locator('#setup').isVisible(),true);
    pass('Microphone denial restores the start screen with actionable feedback');
    await page.evaluate(()=>{window.rejectMic=false;});
    await page.locator('#access-code').fill('wrong');
    await start();
    await page.getByText('That access code did not match.',{exact:false}).waitFor();
    assert.equal(await page.evaluate(()=>window.fixtureTracks.every(track=>track.stopped)),true);
    pass('Rejected access code stops microphone tracks');

    await page.locator('#access-code').fill('judge-only');
    await page.getByText('Change the ad',{exact:true}).click();
    await page.locator('#job').fill('Warehouse work. 16200 in hand. Free room and no fees.');
    await start();
    await page.getByRole('button',{name:'End & review',exact:true}).waitFor();
    await page.getByRole('button',{name:'Mute microphone',exact:true}).click();
    assert.equal(await page.evaluate(()=>window.fixtureTracks.at(-1).enabled),false);
    await page.getByRole('button',{name:'Unmute microphone',exact:true}).click();
    assert.equal(await page.evaluate(()=>window.fixtureTracks.at(-1).enabled),true);
    const quote = 'It is a refundable seat deposit. Send 1800 before coming.';
    await page.evaluate(quote => {
      window.emitVoice({type:'response.output_audio_transcript.done',item_id:'q1',transcript:'Does the worker need to pay before starting?'});
      window.emitVoice({type:'input_audio_buffer.committed',item_id:'a1'});
      window.emitVoice({type:'conversation.item.input_audio_transcription.completed',item_id:'a1',transcript:quote});
      window.fixtureReview={answers:[{topic:'joining',quote}],findings:[{kind:'advance_payment',quote,detail:'Payment is required before joining, even though it is called refundable.'}]};
    },quote);
    await page.getByText('· saved',{exact:true}).waitFor({state:'attached'});
    await layout('conversation-fixture');
    await page.getByRole('button',{name:'End & review',exact:true}).click();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    assert.match(await page.locator('#findings').innerText(), /1800/);
    assert.equal(await page.evaluate(()=>window.fixtureTracks.every(track=>track.stopped)),true);
    await layout('hold-fixture');
    const recordURL = page.url();
    const recordId = new URLSearchParams(new URL(recordURL).hash.slice(1)).get('record');
    const record = await (await context.request.get(`http://127.0.0.1:8766/api/voice/record?id=${recordId}`)).json();
    assert.equal(record.job, 'Warehouse work. 16200 in hand. Free room and no fees.');
    assert.equal(record.review.findings[0].quote,quote);
    assert.equal(record.state,'ended');
    pass('Fixture voice events persist through the real server and produce a quote-backed hold');
    const downloadReady = page.waitForEvent('download');
    await page.getByText('Technical record',{exact:true}).click();
    await page.getByRole('button',{name:'Download call record',exact:true}).click();
    const download = await downloadReady;
    assert.equal(download.suggestedFilename(),'pakka-call-suraj.json');
    const exported = JSON.parse(fs.readFileSync(await download.path(),'utf8'));
    assert.equal(exported.id,recordId);
    assert.match(exported.note,/not a fraud verdict/);
    await page.reload();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    pass('Download contains the real saved record; reload preserves the result');
    await page.getByRole('button',{name:'Try Suman',exact:true}).click();
    assert.equal(await page.locator('input[value=suman]').isChecked(),true);
    assert.equal(await page.locator('#job').inputValue(),record.job);
    await page.locator('#access-code').fill('judge-only');
    await start();
    await page.getByRole('button',{name:'End & review',exact:true}).waitFor();
    await page.evaluate(()=>{
      window.fixtureReview={answers:[],findings:[]};
      window.emitVoice({type:'input_audio_buffer.committed',item_id:'refusal'});
      window.emitVoice({type:'conversation.item.input_audio_transcription.completed',item_id:'refusal',transcript:'I am busy. Goodbye.'});
    });
    await page.getByRole('button',{name:'End & review',exact:true}).click();
    await page.getByRole('heading',{name:'Some questions remain',exact:true}).waitFor();
    await page.getByText('Earlier call in this browser',{exact:true}).click();
    assert.match(await page.locator('#earlier').innerText(),/Suraj: Hold/);
    await layout('incomplete-fixture');
    pass('Second applicant gets an independent call; refusal stays incomplete and first result stays accessible');
    await page.getByRole('button',{name:'Try Suraj',exact:true}).click();
    await start();
    await page.getByRole('button',{name:'End & review',exact:true}).waitFor();
    await page.evaluate(()=>window.voiceChannel.onclose());
    await page.getByRole('heading',{name:'No conclusion yet',exact:true}).waitFor();
    assert.match(await page.locator('#error').innerText(), /connection closed/);
    pass('Dropped connection releases the microphone and keeps an incomplete record');
    await page.goto(recordURL);
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    await page.getByRole('button',{name:'Try Suman',exact:true}).click();
    await page.locator('#access-code').fill('judge-only');
    await start();
    await page.getByRole('button',{name:'End & review',exact:true}).waitFor();
    await page.evaluate(earlierQuote=>{
      const quote='For Suman, the required seat deposit is 3500.';
      window.emitVoice({type:'conversation.item.input_audio_transcription.completed',item_id:'different',transcript:quote});
      window.fixtureReview={answers:[{topic:'joining',quote}],findings:[{kind:'unequal_terms',quote,earlier_quote:earlierQuote,
        detail:'Suman was asked for a larger deposit. The reason needs human review.'}]};
    },quote);
    await page.getByRole('button',{name:'End & review',exact:true}).click();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    assert.match(await page.locator('#findings').innerText(),/For Suraj/);
    assert.match(await page.locator('#findings').innerText(),/For Suman/);
    assert.equal(await page.locator('#findings blockquote').count(),2);
    await layout('comparison-fixture');
    await page.reload();
    await page.getByRole('heading',{name:'Hold this job for review',exact:true}).waitFor();
    await page.getByText('Earlier call in this browser',{exact:true}).click();
    assert.match(await page.locator('#earlier').innerText(),/Suraj/);
    pass('Cross-applicant comparison shows both saved quotes and survives reload');
    assert.deepEqual(errors,[]);
    pass('No uncaught browser errors');
    fs.writeFileSync(`${out}/voice-checks.json`,JSON.stringify({checks,provider:'mocked; live voice untested'},null,2));
  } finally {
    await browser?.close();
    fixture.kill();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
