"use strict";

let run = null;
let busy = false;
let retryCommand = null;
let paydayOpen = false;
let payRole = "employer";
const phases = ["check", "agree", "work", "pay", "result"];
const phaseNames = ["Check", "Agree", "Work", "Payday", "Record"];
const input = (name, props = {}) => el("input", { name, id: `field-${name}`, ...props });
const label = (name, content, hint) => el("label", {}, name, content, hint ? el("small", {}, hint) : null);
const p = (text, className) => el("p", { class: className }, text);
const action = (name, title, args = {}, props = {}) => button(name, title, () => send(name, args), props);
const fold = (title, ...children) => el("details", {}, el("summary", {}, title), el("div", {}, ...children));

function remembered() {
  try { return JSON.parse(localStorage.getItem("pakka-last-job") || "null"); } catch { return null; }
}

function remember() {
  try { localStorage.setItem("pakka-last-job", JSON.stringify({ id: run.id, title: run.job.title })); } catch {}
}

async function api(path, body) {
  let response;
  try {
    response = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  } catch {
    throw new Error("Could not reach the server. Your answers are still here. Try again.");
  }
  let data;
  try { data = await response.json(); } catch { throw new Error("The server did not finish its reply. Try again."); }
  if (!response.ok) {
    const error = new Error(data.error || "Could not save that action.");
    error.status = response.status;
    throw error;
  }
  return data;
}

async function send(name, args = {}) {
  if (busy) return;
  const payload = { action: name, ...args };
  const fingerprint = JSON.stringify(payload);
  // Reuse the request ID when a reply is lost, so retrying cannot record another payment or day.
  if (!retryCommand || retryCommand.fingerprint !== fingerprint) {
    retryCommand = { fingerprint, data: { ...payload, id: run?.id || crypto.randomUUID(),
      revision: run?.revision || 0, command_id: crypto.randomUUID() } };
  }
  busy = true;
  $("#workspace").setAttribute("aria-busy", "true");
  const buttons = [...$("#workspace").querySelectorAll("button")];
  buttons.forEach(node => { node.disabled = true; });
  say("Saving…");
  try {
    run = await api("/api/run", retryCommand.data);
    retryCommand = null;
    history.replaceState(null, "", `/play?run=${encodeURIComponent(run.id)}`);
    remember();
    say("");
    render();
    $("#task-title")?.focus({ preventScroll: true });
    $("#task-title")?.scrollIntoView({ block: "nearest" });
  } catch (error) {
    if (error.status && error.status < 500) retryCommand = null;
    say(error.message, true);
    if (error.status === 409) $("#status").append(" ", button("reload", "Load latest job", () => load(run.id)));
    $("#status").focus({ preventScroll: true });
  } finally {
    busy = false;
    buttons.forEach(node => { node.disabled = false; });
    $("#workspace").setAttribute("aria-busy", "false");
  }
}

async function load(id) {
  say("Loading saved job…");
  try {
    run = await api(`/api/run?id=${encodeURIComponent(id)}`);
    retryCommand = null;
    remember();
    say("");
    render();
  } catch (error) {
    say(error.message, true);
    $("#workspace").replaceChildren(button("reload", "Try loading again", () => load(id)),
      el("a", { href: "/play", class: "btn quiet" }, "Create another job"));
  }
  $("#workspace").setAttribute("aria-busy", "false");
}

function task(role, title, ...children) {
  return el("div", { class: "journey-task" }, p(role, "role"),
    el("h2", { id: "task-title", tabindex: "-1" }, title), ...children);
}

function createJob() {
  const employer = input("employer", { maxlength: 40, required: true, autocomplete: "organization" });
  const title = input("title", { maxlength: 40, required: true });
  const salary = input("in_hand", { type: "number", min: 1000, max: 40000, required: true, inputmode: "numeric" });
  const place = el("select", { name: "place" }, el("option", { value: "bahraich" }, "Bahraich · near home"),
    el("option", { value: "ludhiana" }, "Ludhiana · away from home"));
  const trade = el("select", { name: "trade" }, [
    ["factory", "Factory"], ["electrical", "Electrical"], ["shop", "Shop"], ["dhaba", "Dhaba"],
  ].map(([value, title]) => el("option", { value }, title)));
  const leave = input("leave_days", { type: "number", min: 0, max: 60, value: 0, required: true });
  const room = input("room_free", { type: "checkbox" });
  const ad = el("textarea", { name: "text", rows: 3, maxlength: 300, placeholder: "Paste any promises, deductions or joining charges." });
  const form = el("form", { id: "create-job" },
    el("div", { class: "journey-fields" }, label("Business name", employer), label("Job title", title)),
    el("div", { class: "journey-fields" }, label("Monthly take-home pay · ₹", salary), label("Place", place)),
    fold("Other promises in the ad", label("Type of work", trade), label("Festival leave · days", leave),
      el("label", { class: "tick" }, room, "Room is free"), label("Job message", ad, "Optional. We also check this text for fees.")),
    el("button", { type: "submit", class: "go" }, "Save and check this job"));
  form.addEventListener("submit", event => {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(form));
    const pay = Number(fields.in_hand);
    send("post", { ...fields, in_hand: pay, leave_days: Number(fields.leave_days), room_free: room.checked,
      text: fields.text.trim() || `${fields.title}. ₹${pay} haath mein.`, consent_record: true });
  });
  const sample = button("sample", "Fill an example job", () => {
    employer.value = "Example Workshop";
    title.value = "Packing helper";
    salary.value = "12000";
    place.value = "bahraich";
    employer.focus();
  }, { class: "quiet" });
  const last = remembered();
  const resume = last ? el("div", { class: "journey-resume" }, "Saved here: ",
    el("a", { href: `/play?run=${encodeURIComponent(last.id)}` }, last.title)) : null;
  return el("div", {}, resume, el("div", { class: "journey-grid" },
    task("Employer", "What does the job promise?", form),
    el("aside", { class: "journey-aside journey-start-note" }, el("h2", {}, "Your answers decide."),
      el("ol", {}, el("li", {}, "Check the ad against the employer’s answers."),
        el("li", {}, "Agree the pay before work begins."), el("li", {}, "Compare the promise with payday.")),
      sample, p("Your job and answers are saved on this server. Use invented details.", "note"),
      el("a", { href: "/judwa" }, "Or explore the two-applicant example"))));
}

function checkTask(job) {
  const call = job.call;
  if (!call || call.done) {
    return task("Employer · check the promises", job.unclear.length ? "Some answers still need checking." : "Let’s hear it from the employer.",
      p(job.unclear.length ? "Pay, fees and leave need clear, confirmed answers before this job can move on." :
        "Type your own replies. The check compares them with the job you just saved."),
      action("start_call", call ? "Answer the questions again" : "Start the check", {}, { class: "go" }));
  }
  if (call.readback) {
    return task(`Employer · ${call.answered + 1} of ${call.total}`, "Did we get that right?",
      p(call.question), p(call.prompt.replace(/\. Press 1.*$/, "."), "readback"),
      el("div", { class: "row" }, action("call_key", "Yes, save this answer", { key: "1" }, { class: "go" }),
        action("call_key", "Change my answer", { key: "2" }, { class: "quiet" })));
  }
  const hints = {
    in_hand: "Type the monthly amount after deductions, such as 12000 haath mein.",
    cuts: "Name each deduction and amount, or say none.", pre_wage_payment: "Say yes or no. Include any joining, uniform or registration charge.",
    pay_day: "For example: on the 7th, by bank transfer.", hours: "For example: 8 hours, Sunday off.",
    festival_leave_days: "Enter the number of days, including 0 if there is no leave.",
    position_open: "Say yes or no.", room_charge: "Enter the full monthly amount, or 0 for free.", yearly_fare: "Say yes or no.",
  };
  const answer = input("reply", { required: true, maxlength: 300, autocomplete: "off", "aria-describedby": "reply-hint" });
  const form = el("form", {}, label("Employer’s answer", answer), p(hints[call.field] || "Type the employer’s answer.", "note"),
    el("button", { type: "submit", class: "go" }, "Check this answer"));
  form.querySelector(".note").id = "reply-hint";
  form.addEventListener("submit", event => { event.preventDefault(); send("call_text", { text: answer.value }); });
  return task(`Employer · ${call.answered + 1} of ${call.total}`, call.question, form,
    call.turns.at(-1)?.who === "employer" ? p("That answer was not clear enough. Try a direct amount or yes / no.", "minor") : null);
}

function stoppedTask(job) {
  const fee = job.fee || (job.call?.done && !run.actions.length && job.label === "Blocked");
  return task("Job check", fee ? "The worker is being asked to pay." : "The answers do not match the offer.",
    p(fee ? "This job is blocked. It cannot accept a worker or lock wages." :
      "This job cannot move forward on its current promises."),
    job.contradictions.length ? el("ul", { class: "journey-summary" }, job.contradictions.map(item => el("li", {}, item))) : null,
    run.actions.includes("match_listing") ? el("div", {},
      p("You can publish the pay and room terms the employer actually confirmed. The check will run again."),
      action("match_listing", "Use the confirmed terms", {}, { class: "go" }),
      action("start_call", "Answer again", {}, { class: "quiet" })) : null,
    el("a", { href: "/play", class: "btn quiet" }, "Try another job"));
}

function agreeTask(job) {
  if (run.actions.includes("interested")) return task("Worker · Ravi", "Would you take this job?",
    p("The confirmed answers match the offer. Review the pay before showing interest."),
    el("strong", { class: "money-number" }, rupees(job.promised_pay)), p("Take-home pay each month"),
    fold("Estimated costs after payday", cardTable(job.card), p(`${rupees(job.card.keep)} left after these example costs.`, "note")),
    el("div", { class: "row" }, action("interested", "I’m interested", {}, { class: "go" })));
  if (run.actions.includes("lock")) return task("Employer", "Set aside the first six days’ pay.",
    p("Ravi is interested. This reserve also includes ₹600 for travel. The agreed pay becomes fixed when you reserve it."),
    el("strong", { class: "money-number" }, rupees(job.block_needed)),
    p(`${rupees(run.money.daily)} a day × 6 days + ${rupees(job.fare)} for travel.`, "note"),
    action("lock", "Reserve this amount", {}, { class: "go" }), p("Simulated reserve. No bank account is charged.", "minor"));
  return task("Worker · Ravi", "The money is reserved. Your choice.",
    p(`${job.employer} has set aside ${rupees(job.block_needed)}. Accepting saves the agreed terms and shares your interest with this employer.`),
    action("accept", "Accept this job", {}, { class: "go" }));
}

function workTask(job) {
  if (run.actions.includes("fare")) return task("Employer · before travel", "The fare comes first.",
    p("Ravi cannot start this out-of-state job until the travel money is paid from the reserve."),
    el("strong", { class: "money-number" }, rupees(job.fare)),
    action("fare", "Pay the simulated fare", {}, { class: "go" }));
  const days = job.days.length;
  return task("Worker · Ravi", days ? `Day ${days} is recorded.` : "Record the first day of work.",
    p(days ? `${rupees(run.money.wages_paid)} has been paid from the reserve. The remaining wages are checked at payday.` :
      `Recording the day releases ${rupees(run.money.daily)} from the employer’s reserve.`),
    el("strong", { class: "money-number" }, rupees(run.money.wages_paid)), p("Wages paid so far · simulated"),
    el("div", { class: "row" }, run.actions.includes("work_day") ? action("work_day", `Record day ${days + 1}`, {}, { class: days ? "" : "go" }) : null,
      days ? button("payday", "Go to payday", () => { paydayOpen = true; render(); $("#task-title").focus(); }, { class: "go" }) : null),
    p(`Daily pay uses a ${run.money.days_per_month}-day month. The reserve pays wages for up to six days.`, "minor"));
}

function payTask(job) {
  if (job.employer_filed) payRole = "worker";
  if (job.worker_filed) payRole = "employer";
  const tabs = !job.employer_filed && !job.worker_filed ? el("div", { class: "journey-pay-tabs", "aria-label": "Answer as" },
    ["employer", "worker"].map(role => button(`role-${role}`, role === "employer" ? "Employer" : "Worker · Ravi", () => {
      payRole = role; render(); $("#task-title").focus();
    }, { "aria-pressed": String(role === payRole) }))) : null;
  const intro = p("Each side answers separately. The comparison happens once both answers are saved.");
  if (payRole === "worker") return task("Worker · Ravi", "Did you get the promised pay?", tabs, intro,
    p(`${rupees(job.promised_pay)} was promised, including ${rupees(run.money.wages_paid)} already paid for recorded days.`),
    el("div", { class: "choice-list" }, action("worker_pay", "Yes, I received it all", { answer: "full" }),
      action("worker_pay", "I received less", { answer: "less" }), action("worker_pay", "Nothing more has arrived", { answer: "not_yet" })));
  const amount = input("amount", { type: "number", min: 0, max: 200000, required: true, inputmode: "numeric" });
  const method = el("select", { name: "method" }, el("option", { value: "upi" }, "Simulated bank transfer"), el("option", { value: "cash" }, "Cash · employer’s word only"));
  const form = el("form", {}, label("Amount paid now · ₹", amount, `${rupees(run.money.remaining_salary)} remains after the daily payments.`),
    label("Payment method", method), el("button", { type: "submit", class: "go" }, "Record this payment"));
  form.addEventListener("submit", event => { event.preventDefault(); send("employer_pay", { amount: Number(amount.value), by_upi: method.value === "upi" }); });
  return task("Employer", "What did you pay at payday?", tabs, intro, form,
    p("Enter any amount to see how it compares with the agreed pay.", "minor"));
}

function resultTask(job) {
  const titles = { FULL: "The payment matches the promise.", SHORT: "The worker was paid less.", UNPAID: "The promised payment is missing.",
    DISPUTED: "The two accounts do not agree.", UNKNOWN: "The payment still needs evidence." };
  const details = run.money.by_upi ? p(`${rupees(run.money.wages_paid)} in daily wages + ${rupees(run.money.salary_paid)} at payday, against ${rupees(job.promised_pay)} promised.`) :
    p(`The employer reported ${rupees(run.money.employer_entry)} in cash. There is no bank record for that amount.`);
  const cause = run.actions.includes("cause") ? fold("Record why the promise broke", p("Save the reason and a follow-up question with this job."),
    action("cause", "An unexpected uniform deduction", { answer: 2, item: "uniform" }),
    action("cause", "The pay was lower than promised", { answer: 1 }),
    action("cause", "Keep the reason private", { answer: 7 })) : null;
  return task("Payday comparison", titles[job.pay_result] || "Both answers have been recorded.",
    run.money.shortfall ? el("div", {}, el("strong", { class: "money-number attention" }, rupees(run.money.shortfall)), p("Still missing from the payment record")) : null,
    details, p(job.label === "On hold" ? "The job is on hold for review. The saved pay promise stays unchanged." :
      "The job’s record now includes both answers and the payment comparison."),
    button("receipt", "Download the worker’s record", () => download(run.record.sheet.text, "pakka-worker-record.txt", "text/plain"), { class: "go" }),
    cause, run.record.questions.length ? el("div", {}, p("Follow-up question saved:", "note"),
      ...run.record.questions.map(question => el("blockquote", {}, question))) : null);
}

function summary(job) {
  const items = [[job.seal ? "Agreed monthly pay" : "Pay in the offer", rupees(job.promised_pay)], ["Days recorded", String(job.days.length)],
    ["Daily wages paid", rupees(run.money.wages_paid)], ["Still in reserve", rupees(run.money.reserved)]];
  return el("aside", { class: "journey-aside", "aria-label": "Saved job" }, el("h2", {}, job.title),
    p(`${job.employer} · ${job.place}`), tierMark(job.label),
    el("dl", {}, items.map(([name, value]) => el("div", {}, el("dt", {}, name), el("dd", {}, value)))),
    job.seal ? p(`Agreed terms · ${job.seal.code}`, "note") : null,
    p(`Saved on this server · ${new Date(run.saved_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`, "save-note"));
}

function download(content, name, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = el("a", { href: url, download: name });
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function record(job) {
  return el("details", { class: "journey-record fold" }, el("summary", {}, `Saved record · ${run.revision} actions`),
    el("div", {}, p("These entries come from the server. Reload this page to return to the same job.", "note"),
      el("ol", { class: "journey-history" }, [...run.record.events].reverse().map(event =>
        el("li", {}, `${event.who} ${event.what}`, el("small", {}, event.now)))),
      job.call ? fold("Employer’s exact answers", el("ol", { class: "turns" }, job.call.turns.filter(turn =>
        !turn.said.startsWith("I am an AI assistant calling")).map(turn => el("li", { class: turn.who },
          el("strong", {}, turn.who === "employer" ? "Employer: " : "Question: "), turn.said)))) : null,
      run.record.payments.length ? fold("Payments in this run", ...run.record.payments.map(payment =>
        moneyLine(payment.from, payment.amount, payment.to, `${payment.kind} · simulated`))) : null,
      el("div", { class: "row" }, button("download", "Download full record", () => download(JSON.stringify(run, null, 2), "pakka-job-record.json", "application/json")),
        button("reload", "Reload from server", () => load(run.id), { class: "quiet" })),
      fold("What is running here?", p("Python checks the listing and answers, applies the job rules, and calculates the payments. SQLite saves every accepted action. This page reads that saved state."),
        p("This prototype uses text rules, typed answers and a simulated payment partner. It does not call employers, move real money or provide separate signed-in accounts."))));
}

function render() {
  $("#new-job").hidden = !run;
  $("#intro").hidden = Boolean(run);
  if (!run) {
    $("#workspace").replaceChildren(createJob());
    $("#workspace").setAttribute("aria-busy", "false");
    return;
  }
  const job = run.job;
  let current;
  if (job.pay_result) current = resultTask(job);
  else if ((job.label === "Blocked" || job.label === "On hold") && (!job.call || job.call.done)) current = stoppedTask(job);
  else if (run.phase === "check") current = checkTask(job);
  else if (run.phase === "agree") current = agreeTask(job);
  else if (job.employer_filed || job.worker_filed || paydayOpen || !run.actions.includes("work_day") && job.working) current = payTask(job);
  else current = workTask(job);
  let phase = phases.indexOf(run.phase);
  if (run.phase === "pay" && !paydayOpen && !job.employer_filed && !job.worker_filed) phase = 2;
  const progress = el("ol", { class: "journey-progress", "aria-label": "Job progress" }, phaseNames.map((name, index) =>
    el("li", { class: index < phase ? "done" : "", "aria-current": index === phase ? "step" : undefined }, name)));
  $("#workspace").replaceChildren(progress, el("div", { class: "journey-grid" }, current, summary(job)), record(job));
}

$("#new-job").addEventListener("click", () => { location.href = "/play"; });
const savedId = new URLSearchParams(location.search).get("run");
if (savedId) load(savedId); else render();
