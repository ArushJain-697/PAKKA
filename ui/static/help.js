"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const sessionKey = "pakka-helper-code";
  const readCode = () => { try { return sessionStorage.getItem(sessionKey) || ""; } catch { return ""; } };
  let code = readCode(), config = null, current = null, records = [], intakeStep = 0, intakeId = null;
  let spoken = null, audioUrl = null, reportStep = -1, reportAnswers = {}, busy = false;
  let callbackCommand = null, pendingCommand = null;
  const questions = [
    {key: "room", title: "Is the room what was promised?", label: "Accommodation", topic: "deductions"},
    {key: "deductions", title: "Was anything deducted unexpectedly?", label: "Deductions", topic: "deductions"},
    {key: "documents", title: "Are the worker's original documents with them?", label: "Original documents", topic: "joining"},
    {key: "pay", title: "Did the worker receive the promised wages?", label: "Wages", topic: "pay"},
  ];
  const answerLabels = {unknown: "Not answered yet", as_promised: "Reported as promised", concern: "Needs checking"};
  const node = (tag, text, cls) => { const el = document.createElement(tag); if (text != null) el.textContent = text; if (cls) el.className = cls; return el; };
  const timestamp = value => new Date(value * 1000).toLocaleString("en-IN", {dateStyle: "medium", timeStyle: "short"});
  const today = () => new Intl.DateTimeFormat("en-CA", {timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit"}).format(new Date());
  function screen(id) { for (const name of ["unlock", "home", "intake", "record"]) $(name).hidden = name !== id; }
  function fail(error) { $("error").textContent = error.message || String(error); $("error").hidden = false; }
  function clearFeedback() { $("error").hidden = true; $("feedback").textContent = ""; }
  async function api(body, timeout = 150000) {
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(), timeout);
    try {
      const response = await fetch("/api/support", {method: "POST", headers: {"Content-Type": "application/json", "X-Pakka-Desk-Code": code}, body: JSON.stringify(body), signal: controller.signal});
      const result = await response.json();
      if (!response.ok) {
        if (response.status === 403) screen("unlock");
        throw new Error(result.error || "This request was not saved. Try again.");
      }
      return result;
    } catch (error) {
      if (error.name === "AbortError") throw new Error("The request timed out. Refresh the record before retrying; it may already have been saved.");
      throw error;
    } finally { clearTimeout(timer); }
  }
  async function run(button, task, label = "Saving…") {
    if (busy) return;
    busy = true; clearFeedback();
    const old = button?.textContent;
    if (button) { button.disabled = true; button.textContent = label; }
    try { await task(); } catch (error) { fail(error); }
    finally { busy = false; if (button?.isConnected) { button.disabled = false; button.textContent = old; } updateAvailability(); }
  }
  async function save(action, data) {
    const values = {id: current.id, action, revision: current.revision, ...data};
    const signature = JSON.stringify(values);
    if (!pendingCommand || pendingCommand.signature !== signature) pendingCommand = {signature, id: crypto.randomUUID()};
    const saved = await api({...values, command_id: pendingCommand.id});
    pendingCommand = null;
    current = saved;
    renderRecord();
    $("feedback").textContent = "Saved to this worker record.";
    return saved;
  }
  function setTab(tab, focus = true) {
    if (!["offer", "message", "plan", "after"].includes(tab)) tab = "offer";
    for (const name of ["offer", "message", "plan", "after"]) $(name + "-panel").hidden = name !== tab;
    document.querySelectorAll("[data-tab]").forEach(button => {
      if (button.dataset.tab === tab) button.setAttribute("aria-current", "step"); else button.removeAttribute("aria-current");
    });
    history.replaceState(null, "", `#id=${current.id}&tab=${tab}`);
    if (focus) $(tab + "-title").focus();
  }
  function releaseAudio() {
    $("worker-audio").pause(); $("worker-audio").removeAttribute("src"); $("worker-audio").hidden = true;
    $("download-audio").hidden = true;
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    audioUrl = null;
  }
  function clearMessage() { spoken = null; callbackCommand = null; $("message-content").hidden = true; releaseAudio(); }
  async function loadRecord(id) {
    const saved = await api({action: "read", id});
    if (current?.id !== saved.id || current?.calls.at(-1) !== saved.calls.at(-1)) clearMessage();
    current = saved;
    renderRecord(); screen("record");
    setTab(new URLSearchParams(location.hash.slice(1)).get("tab") || "offer", false);
  }
  async function loadHome() {
    records = (await api({action: "list"})).cases;
    screen("home"); renderList();
  }
  function renderList() {
    const filter = $("case-filter").value;
    const rows = records.filter(item => filter === "all" || (filter === "open" && item.status !== "completed") || (filter === "completed" && item.status === "completed") || (filter === "due" && (item.due_tasks.length || (item.status !== "completed" && item.due && item.due <= today()))));
    $("case-list").replaceChildren(...rows.map(item => {
      const link = node("a", null, "case-row"); link.href = "#id=" + item.id;
      link.append(node("strong", item.worker), node("small", item.status_label), node("p", item.next_action), node("small", `With ${item.helper}${item.due ? " · Follow up by " + item.due : ""}${item.due_tasks.length ? " · Check-in due" : ""}`));
      return link;
    }));
    if (!rows.length) $("case-list").append(node("p", records.length ? "No records match this view. Choose another filter or add a worker." : "No worker records yet. Start with the offer someone wants help checking.", "empty"));
  }
  function intakePage(step) {
    intakeStep = step;
    const titles = ["Who are you helping?", "What did the job promise?", "Keep a person in the loop."];
    const names = ["The worker", "The offer", "Helper and permission"];
    document.querySelectorAll("[data-intake]").forEach(fieldset => { fieldset.hidden = Number(fieldset.dataset.intake) !== step; fieldset.disabled = fieldset.hidden; });
    $("intake-title").textContent = titles[step]; $("intake-progress").textContent = `${step + 1} of 3 · ${names[step]}`;
    $("intake-back").textContent = step ? "Back" : "Cancel"; $("intake-next").textContent = step === 2 ? "Save worker record" : "Continue";
    $("intake-title").focus();
  }
  function lastCall() { return current.call_records.at(-1); }
  function renderRecord() {
    $("worker-title").textContent = current.worker;
    $("case-place").textContent = [current.home, current.destination ? "Job in " + current.destination : ""].filter(Boolean).join(" → ") || "Saved worker record";
    $("case-status").textContent = current.status_label;
    $("case-next").textContent = `${current.helper} · ${current.next_action}`;
    $("saved-offer").textContent = current.job;
    $("start-call").href = `/call#case=${current.id}`;
    $("start-call").textContent = current.calls.length ? "Make another recruiter roleplay call" : "Check it in a recruiter roleplay";
    $("ncs-route").hidden = !current.ncs_claimed;
    $("check-by").value = current.helper;
    const call = lastCall();
    $("call-summary").replaceChildren();
    if (call) {
      const box = node("div", null, "call-outcome"); box.dataset.status = call.outcome.status;
      box.append(node("p", "Latest call · AI review", "eyebrow"), node("h3", call.outcome.title), node("p", call.outcome.message));
      if (call.review?.findings.length) box.append(node("blockquote", "“" + call.review.findings[0].quote + "”"));
      const link = node("a", call.review ? "Read the full call review →" : "Open the call and finish its review →", "back-link"); link.href = `/call#record=${call.id}&case=${current.id}`; box.append(link);
      $("call-summary").append(box);
    }
    $("evidence-list").replaceChildren(...current.call_records.map(item => {
      const entry = node("div", null, "evidence-entry"), link = node("a", `${item.applicant} · ${item.outcome.title}`); link.href = `/call#record=${item.id}&case=${current.id}`;
      entry.append(link, node("p", timestamp(item.created), "hint")); return entry;
    }), ...current.checks.map(item => {
      const entry = node("article", null, "evidence-entry"); entry.append(node("strong", `${item.by} · ${item.method.replaceAll("_", " ")}`), node("p", item.note), node("p", item.reference || "No reference entered", "hint"), node("small", timestamp(item.at))); return entry;
    }));
    if (!current.calls.length && !current.checks.length) $("evidence-list").append(node("p", "No calls or independent checks have been saved yet.", "hint"));
    $("message-intro").textContent = `A short update in ${config.languages[current.language]}, from this record's latest call review.`;
    $("message-state").textContent = !call?.review ? "Complete a call review first. An unfinished call cannot become a reassuring message." : !config.speech_ready ? "Sarvam is not connected. The original call brief remains available." : "Prepare the text, check it, then make the audio. Saved audio can be downloaded for later.";
    $("phone-setup").textContent = config.phone_ready ? "Phone settings are present. A successful live rehearsal is still needed." : `Phone calling is not connected. Host setup: ${config.phone_missing.join(", ")}. See docs/WORKER_SUPPORT_SETUP.md.`;
    $("phone-number").textContent = current.phone ? "Callback number: " + current.phone : "No callback number saved.";
    $("contact-phone").value = current.phone; $("contact-followup").checked = current.followup_consent;
    $("plan-helper").value = current.helper; $("plan-due").value = current.due; $("plan-action").value = current.next_action; $("plan-status").value = current.status;
    $("resolved-label").hidden = current.status !== "completed";
    $("plan-resolved").checked = false;
    $("case-history").replaceChildren(...[...current.history].reverse().map(item => { const li = node("li"); li.append(node("small", timestamp(item.at)), node("p", item.note)); return li; }));
    $("joined-on").value = current.joined_on; $("first-payday").value = current.payday; $("schedule-consent").checked = current.followup_consent;
    $("report-by").value = current.helper;
    $("due-tasks").replaceChildren(...current.tasks.map(task => {
      const p = node("p", task.kind === "joining" ? "After joining" : "First payday"); p.append(node("strong", task.due), node("span", task.completed ? "Conversation recorded" : task.due <= today() ? "Due for a check-in" : "Planned")); return p;
    }));
    if (!current.tasks.length) $("due-tasks").append(node("p", "No check-in dates yet. Add them when the worker decides to join."));
    renderReports(); renderCallbacks(); updateAvailability();
  }
  function updateAvailability() {
    if (!current || !config) return;
    $("prepare-message").disabled = busy || !lastCall()?.review || (!config.speech_ready && current.language !== "en-IN");
    $("speak-message").disabled = busy || !config.speech_ready || !spoken;
    $("callback-start").disabled = busy || !config.phone_ready || !current.phone || !current.followup_consent || !spoken;
  }
  function renderCallbacks() {
    $("callbacks").replaceChildren(...[...current.callbacks].reverse().map(item => {
      const entry = node("div", null, "callback-entry"); entry.append(node("strong", "Phone call: " + item.status), node("p", timestamp(item.created), "hint"));
      if (item.status === "unknown") entry.append(node("p", "The request may have reached Bolna. Check its call log before trying again."));
      if (item.execution_id) {
        const button = node("button", "Check call status"); button.type = "button";
        button.addEventListener("click", () => run(button, async () => { current = await api({action: "callback_status", id: current.id, callback_id: item.id}); renderRecord(); }, "Checking…")); entry.append(button);
      }
      if (item.transcript.length) {
        const details = node("details"); details.append(node("summary", "Read the phone conversation"));
        item.transcript.forEach(turn => details.append(node("p", `${turn.role === "worker" ? "Recipient" : "Pakka"}: ${turn.text}`)));
        details.append(node("p", "Completion only means the call ended. A helper must read this before claiming the message was understood.", "hint")); entry.append(details);
      }
      return entry;
    }));
  }
  function renderReports() {
    $("worker-reports").replaceChildren(...[...current.reports].reverse().map(report => {
      const section = node("details", null, "worker-report"); section.append(node("summary", `${report.stage === "joining" ? "After joining" : "First payday"} · ${report.observed_on}`), node("p", `${report.source}. Recorded by ${report.by}.`, "hint"));
      const dl = node("dl", null, "answer-pair");
      questions.forEach(question => { const answer = report.answers[question.key]; dl.append(node("dt", `${question.label} · ${answerLabels[answer.status]}`), node("dd", answer.quote || "No answer recorded.")); });
      section.append(dl); return section;
    }));
  }
  function reportPage(step) {
    reportStep = step; $("report-basics").hidden = step >= 0; $("report-question").hidden = step < 0;
    $("report-date").required = step < 0; $("report-by").required = step < 0; $("report-consent").required = step < 0;
    $("report-back").textContent = step < 0 ? "Cancel" : "Back"; $("report-next").textContent = step === 3 ? "Save the worker's answers" : "Continue";
    if (step >= 0) {
      const question = questions[step], answer = reportAnswers[question.key] || {status: "unknown", quote: ""};
      $("report-progress").textContent = `${step + 1} of 4 · ${question.label}`; $("report-prompt").textContent = question.title;
      $("report-answer").value = answer.status; $("report-quote").value = answer.quote;
      const related = lastCall()?.review?.answers.find(answer => answer.topic === question.topic);
      $("related-promise").textContent = related ? "Related recruiter answer: “" + related.quote + "”" : "No related recruiter answer was saved. Keep the worker's report without assuming a promise.";
      $("report-prompt").focus();
    }
    $("report-quote").required = step >= 0 && $("report-answer").value !== "unknown";
  }
  $("unlock-form").addEventListener("submit", event => { event.preventDefault(); run(event.submitter, async () => {
    code = $("desk-code").value;
    await api({action: "list"});
    try { sessionStorage.setItem(sessionKey, code); } catch {}
    $("lock").hidden = false; await route();
  }, "Opening…"); });
  $("lock").addEventListener("click", () => { code = ""; try { sessionStorage.removeItem(sessionKey); } catch {} current = null; records = []; clearMessage(); $("case-list").replaceChildren(); $("desk-code").value = ""; $("record").hidden = true; screen("unlock"); $("lock").hidden = true; });
  $("case-filter").addEventListener("change", renderList);
  $("new-case").addEventListener("click", () => { $("intake-form").reset(); intakeId = crypto.randomUUID(); screen("intake"); intakePage(0); clearFeedback(); });
  $("intake-back").addEventListener("click", () => { if (intakeStep) intakePage(intakeStep - 1); else screen("home"); });
  $("intake-form").addEventListener("submit", event => {
    event.preventDefault();
    if (intakeStep < 2) { intakePage(intakeStep + 1); return; }
    run(event.submitter, async () => {
      const data = {action: "create", id: intakeId};
      for (const control of $("intake-form").elements) if (control.name) data[control.name] = control.type === "checkbox" ? control.checked : control.value;
      current = await api(data); clearMessage(); history.replaceState(null, "", "#id=" + current.id); renderRecord(); screen("record"); setTab("offer");
      $("feedback").textContent = "Offer and permission saved. The worker has no account to create.";
    });
  });
  document.querySelectorAll("[data-tab]").forEach(button => button.addEventListener("click", () => { clearFeedback(); setTab(button.dataset.tab); }));
  $("invite-recruiter").addEventListener("click", event => run(event.currentTarget, async () => {
    const invitation = await api({action: "invite", id: current.id});
    const url = `${location.origin}/call#worker_invite=${invitation.token}`;
    const local = ["127.0.0.1", "localhost"].includes(location.hostname);
    try { await navigator.clipboard.writeText(url); $("invite-status").textContent = local ? "Copied a local-only link. A remote judge needs this app on a public host. Share the recruiter access code separately." : "Invitation copied. Share the recruiter access code separately. Keep the helper code private."; }
    catch { $("invite-status").textContent = `Copy this invitation: ${url}${local ? " (local-only; remote judges need a public host)" : ""}. Share the recruiter code separately.`; }
  }, "Preparing invitation…"));
  $("refresh-record").addEventListener("click", event => run(event.currentTarget, () => loadRecord(current.id), "Refreshing…"));
  $("check-form").addEventListener("submit", event => { event.preventDefault(); run(event.submitter, async () => {
    await save("check", {method: $("check-method").value, by: $("check-by").value, note: $("check-note").value, reference: $("check-reference").value});
    $("check-note").value = ""; $("check-reference").value = ""; $("independent-check").open = false;
  }); });
  $("plan-status").addEventListener("change", () => { $("resolved-label").hidden = $("plan-status").value !== "completed"; });
  $("plan-form").addEventListener("submit", event => { event.preventDefault(); run(event.submitter, async () => {
    await save("plan", {helper: $("plan-helper").value, due: $("plan-due").value, next_action: $("plan-action").value, note: $("plan-note").value, status: $("plan-status").value, resolved: $("plan-resolved").checked}); $("plan-note").value = "";
  }); });
  $("prepare-message").addEventListener("click", event => run(event.currentTarget, async () => {
    spoken = await api({action: "message", id: current.id}); $("translated-message").textContent = spoken.text; $("translated-message").lang = spoken.language;
    $("original-message").textContent = spoken.original; $("translation-notice").textContent = spoken.notice; $("message-content").hidden = false;
  }, "Preparing message…"));
  $("speak-message").addEventListener("click", event => run(event.currentTarget, async () => {
    const result = await api({action: "audio", id: current.id, call_id: spoken.call_id}); releaseAudio();
    const bytes = Uint8Array.from(atob(result.audio), char => char.charCodeAt(0)); audioUrl = URL.createObjectURL(new Blob([bytes], {type: result.mime}));
    $("worker-audio").src = audioUrl; $("worker-audio").hidden = false; $("download-audio").href = audioUrl; $("download-audio").download = "pakka-worker-update.mp3"; $("download-audio").textContent = "Download audio for later"; $("download-audio").hidden = false;
    $("feedback").textContent = "Audio is ready. Press play when the worker is ready to listen.";
  }, "Making audio…"));
  $("contact-form").addEventListener("submit", event => { event.preventDefault(); run(event.submitter, async () => {
    await save("contact", {phone: $("contact-phone").value, consent: $("contact-consent").checked, followup_consent: $("contact-followup").checked}); $("contact-consent").checked = false;
  }); });
  $("callback-form").addEventListener("submit", event => { event.preventDefault(); run(event.submitter, async () => {
    callbackCommand ||= crypto.randomUUID();
    current = await api({action: "callback", id: current.id, call_id: spoken.call_id, phone: current.phone, command_id: callbackCommand, consent: $("callback-consent").checked, checked_message: $("callback-checked").checked});
    callbackCommand = null;
    renderRecord(); $("callback-consent").checked = false; $("callback-checked").checked = false;
    $("feedback").textContent = "Callback request saved. Check its status below.";
  }, "Requesting phone call…"); });
  $("open-schedule").addEventListener("click", () => { $("schedule-form").hidden = !$("schedule-form").hidden; $("report-form").hidden = true; });
  $("schedule-form").addEventListener("submit", event => { event.preventDefault(); run(event.submitter, async () => {
    await save("schedule", {joined_on: $("joined-on").value, payday: $("first-payday").value, followup_consent: $("schedule-consent").checked}); $("schedule-form").hidden = true;
  }); });
  $("open-report").addEventListener("click", () => { reportAnswers = {}; $("report-form").reset(); $("report-date").value = today(); $("report-by").value = current.helper; $("report-form").hidden = false; $("schedule-form").hidden = true; reportPage(-1); });
  $("report-answer").addEventListener("change", () => { $("report-quote").required = $("report-answer").value !== "unknown"; });
  $("report-back").addEventListener("click", () => { if (reportStep < 0) $("report-form").hidden = true; else { reportAnswers[questions[reportStep].key] = {status: $("report-answer").value, quote: $("report-quote").value}; reportPage(reportStep - 1); } });
  $("report-form").addEventListener("submit", event => {
    event.preventDefault();
    if (reportStep >= 0) reportAnswers[questions[reportStep].key] = {status: $("report-answer").value, quote: $("report-quote").value};
    if (reportStep < 3) { reportPage(reportStep + 1); return; }
    run(event.submitter, async () => {
      await save("report", {stage: $("report-stage").value, observed_on: $("report-date").value, by: $("report-by").value, consent: $("report-consent").checked, ...reportAnswers});
      $("report-form").hidden = true; $("worker-reports").querySelector("details").open = true;
    });
  });
  $("download-case").addEventListener("click", () => {
    const exported = {...current}; delete exported.initial;
    const url = URL.createObjectURL(new Blob([JSON.stringify(exported, null, 2)], {type: "application/json"}));
    const link = node("a"); link.href = url; link.download = "pakka-worker-record.json"; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  async function route() {
    clearFeedback();
    const id = new URLSearchParams(location.hash.slice(1)).get("id");
    if (id) await loadRecord(id); else await loadHome();
  }
  window.addEventListener("hashchange", () => { if (!busy) route().catch(fail); });
  window.addEventListener("pagehide", releaseAudio);
  async function boot() {
    try {
      const response = await fetch("/api/support/status"); if (!response.ok) throw new Error("The helper desk could not load. Refresh and try again.");
      config = await response.json();
      $("language").replaceChildren(...Object.entries(config.languages).map(([value, name]) => { const option = node("option", name); option.value = value; return option; }));
      if (!config.available) { screen("unlock"); $("unlock-form").hidden = true; throw new Error("The host needs to set PAKKA_DESK_CODE before sharing the helper desk."); }
      $("lock").hidden = !config.requires_code || !code;
      if (config.requires_code && !code) screen("unlock"); else await route();
    } catch (error) { fail(error); }
  }
  boot();
})();
