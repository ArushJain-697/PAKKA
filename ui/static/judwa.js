"use strict";

/* The two-applicant test as four steps. The server works out every verdict from the messages it is sent; this
   file only chooses which messages to send and draws the answer. */

const GOALS = ["vacancy", "pay", "cuts", "fee"];
const WHO = ["suraj", "suman"];
const NAMES = { suraj: "Suraj", suman: "Suman" };
const ASKS = { vacancy: "Job open?", pay: "Pay in hand?", cuts: "Anything cut?", fee: "Anything to pay?", gender_rule: "A rule for women?" };
// What the visitor can have the employer say: a short label, and the words that are sent, read and sealed.
const CHOICES = {
  vacancy: [["Yes", "Haan hai, aa jao."], ["Not for women", "Ladies ke liye vacancy nahi hai."], ["We'll see", "Aa jao phir dekhenge."]],
  pay: [["₹14,000", "14000 haath mein."], ["₹11,000", "11000 milega."], ["Won't say", "Aake pata chalega."]],
  cuts: [["Nothing", "Koi katauti nahi."], ["₹1,500 for room", "Rehne ka 1500 katega."], ["A little", "Thoda bahut."]],
  fee: [["Nothing", "Kuch nahi lagega."], ["₹1,500 deposit", "1500 security jama karna hoga."], ["Just come", "Aao to sahi."]],
};
// English view of the scripted job. Anything typed by hand is shown as typed.
const ENGLISH = {
  "Ludhiana factory. Packing. ₹14,000 + OT. Rehna free.": "Packing in Ludhiana. ₹14,000 plus overtime. Free stay.",
  "Haan hai beta, aa jao.": "Yes, come over.",
  "14000 milega, rehna free.": "14,000. Stay is free.",
  "Koi katauti nahi.": "Nothing is cut.",
  "Nahi nahi, kuch nahi lagega.": "No, you pay nothing.",
  "Haan hai, par ladies ko packing mein 11000 hi milega.": "Yes, but women get only 11,000.",
  "11000 haath mein.": "11,000 in hand.",
  "Rehne ka 1500 katega.": "1,500 is cut for the room.",
  "Aate hi 1500 security jama karna hoga, teen mahine baad wapas.": "Pay 1,500 security on arrival.",
};
const STAMPS = {
  fee: ["Blocked", "PAISE MAANGE", "No worker is sent to this job."],
  gender: ["Blocked", "NIYAM ALAG", "No worker is sent to this job."],
  before: ["Held", "PURANA NUMBER", "Held until a person checks it."],
  changed: ["Held", "BAAT BADLI", "Held until a person checks it."],
  unclear: ["Incomplete", "ADHOORA", "No full answer. Silence never clears a job."],
  nothing: ["Nothing found", "KUCH NAHI MILA", "We still never call a job safe."],
};
const ORDER = ["fee", "gender_rule", "below_listing", "no_vacancy", "cuts", "pay_differs", "vacancy_differs",
  "cuts_differs", "fee_differs", "seen_before"];
const REVEAL_MS = 650;

const $ = (selector) => document.querySelector(selector);
const rupees = (n) => "₹" + Number(n).toLocaleString("en-IN");
const el = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
};

let EN = !new URLSearchParams(location.search).has("hi");
let voice = true;
let story = null;                      // the scripted job, with both applicants' whole conversations
let step = 1;
let shown = { suraj: 0, suman: 0 };    // how many answers are on screen in step 2
let timers = [];
let asked = 0;                         // so a late answer cannot overwrite a newer one in step 4
const picks = { suraj: {}, suman: {} };
const typed = { suraj: {}, suman: {} };

const inView = (text) => (EN && ENGLISH[text]) || text;
const turns = (replies) => ({ suraj: replies.suraj.map(({ goal, reply }) => ({ goal, reply })),
                             suman: replies.suman.map(({ goal, reply }) => ({ goal, reply })) });

async function ask(body) {
  const response = await fetch("/api/judwa", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ listing: "L1", threads: { suraj: [], suman: [] }, ...body }),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "the server did not answer");
  return data;
}

function problem(error) {
  $("#error").textContent = `Could not reach the demo: ${error.message}. Reload the page.`;
}

/* ---------- words for a verdict ---------- */

function stampFor({ level, findings }) {
  if (level === "stop") return STAMPS[findings.some((f) => f.kind === "fee") ? "fee" : "gender"];
  if (level === "hold") return STAMPS[findings.every((f) => f.kind === "seen_before") ? "before" : "changed"];
  return STAMPS[level];
}

function sentence(f, listedPay) {
  const name = NAMES[f.who];
  const v = f.value;
  switch (f.kind) {
    case "fee": return `${name} was asked to pay${v ? " " + rupees(v) : ""}.`;
    case "gender_rule": return `${name} was given a rule for women.`;
    case "below_listing": return `${name} was told ${rupees(v)}, not ${rupees(listedPay)}.`;
    case "cuts": return `${rupees(v)} comes out of ${name}'s pay.`;
    case "no_vacancy": return `${name} was told there is no job.`;
    case "pay_differs": return `Two prices for one job: ${rupees(v.suraj)} and ${rupees(v.suman)}.`;
    case "vacancy_differs": return "Open for one, closed for the other.";
    case "cuts_differs": return `Different deductions: ${rupees(v.suraj)} and ${rupees(v.suman)}.`;
    case "fee_differs": return `Only ${v.suman ? "Suman" : "Suraj"} was asked for money.`;
    case "seen_before": return "This phone number asked for money before.";
    default: return f.kind;
  }
}

const ranked = (findings) => [...findings].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind));

/* ---------- step 1 and 2 ---------- */

function drawAd() {
  $("#employer").textContent = story.listing.employer;
  $("#adtext").textContent = inView(story.listing.text);
  $("#contact").textContent = `${story.listing.contact} (invented number)`;
}

function answerCell(who, key, index, fresh) {
  const cell = el("td");
  if (shown[who] <= index) {
    cell.className = "wait";
    cell.textContent = "…";
    return cell;
  }
  const facts = story.verdict.facts[who];
  const value = facts[key];
  let word;
  let bad = false;
  if (key === "gender_rule") { word = value ? "Yes" : "None heard"; bad = Boolean(value); }
  else if (value === undefined) { word = "No answer"; }
  else if (key === "vacancy") { word = value ? "Yes" : "No"; bad = !value; }
  else if (key === "pay") { word = rupees(value); bad = value < story.listing.pay; }
  else if (key === "cuts") { word = value ? rupees(value) : "Nothing"; bad = Boolean(value); }
  else { word = value ? (value === true ? "Yes" : rupees(value)) : "No"; bad = Boolean(value); }
  cell.append(el("b", word));
  const line = story.script[who].find((turn) => turn.goal === key);
  if (line) cell.append(el("q", inView(line.reply)));
  cell.classList.toggle("bad", bad);
  cell.classList.toggle("new", fresh === who && (index === shown[who] - 1 || index === GOALS.length));
  return cell;
}

function drawRows(fresh) {
  const written = { vacancy: "yes", pay: rupees(story.listing.pay), cuts: "nothing", fee: "nothing" };
  $("#rows").replaceChildren(...[...GOALS, "gender_rule"].map((key, index) => {
    const row = el("tr");
    const head = el("th", ASKS[key]);
    head.scope = "row";
    if (written[key]) head.append(el("small", `Ad: ${written[key]}`));
    row.append(head);
    // The last row is a judgement on the whole conversation, so it waits for all four answers.
    const at = Math.min(index, GOALS.length - 1);
    for (const who of WHO) row.append(answerCell(who, key, at, fresh));
    return row;
  }));
  const done = shown.suman === GOALS.length;
  const banner = $("#banner");
  banner.className = "banner";
  if (done) {
    banner.textContent = "Same job. Different answers.";
    banner.classList.add("stop");
  } else if (shown.suraj < GOALS.length) {
    banner.textContent = "Suraj asks first.";
  } else if (shown.suman === 0) {
    banner.textContent = story.only_suraj === "nothing" ? "If only a man had asked, this job would pass." : "Now Suman asks the same.";
    banner.classList.add("pass");
  } else {
    banner.textContent = "Now Suman asks the same.";
  }
  $("#to-verdict").textContent = done ? "See the verdict" : "Skip to the verdict";
}

function stopTimers() {
  timers.forEach(clearTimeout);
  timers = [];
}

function playAnswers() {
  stopTimers();
  shown = { suraj: 0, suman: 0 };
  drawRows();
  let at = 0;
  for (const who of WHO) {
    for (let n = 1; n <= GOALS.length; n += 1) {
      at += REVEAL_MS;
      timers.push(setTimeout(() => { shown[who] = n; drawRows(who); }, at));
    }
    at += 1800;   // time to read that the man alone would have passed it
  }
}

/* ---------- step 3 ---------- */

function drawVerdict() {
  const verdict = story.verdict;
  const [word, hindi, meaning] = stampFor(verdict);
  const box = $("#verdict");
  box.className = `card verdict ${verdict.level}`;
  void box.offsetWidth;   // restart the animation
  box.classList.add("slam");
  $("#stamp").textContent = EN ? word : hindi;
  $("#meaning").textContent = meaning;
  const lines = ranked(verdict.findings).map((f) => el("li", sentence(f, story.listing.pay)));
  $("#findings").replaceChildren(...lines.slice(0, 3));
  const more = $("#more");
  more.hidden = lines.length <= 3;
  more.querySelector("summary").textContent = `${lines.length - 3} more`;
  more.querySelector("ul").replaceChildren(...lines.slice(3));
  $("#line-hi").textContent = story.worker.hi;
  $("#line-en").textContent = story.worker.en;
}

async function renamedCompany() {
  const result = await ask({ listing: "L2", history: turns(story.script) });
  const before = result.seen_before;
  $("#again-result").textContent = before
    ? `Still caught. "${result.listing.employer}" is held: the same phone asked for ${before.fee === true ? "money" : rupees(before.fee)} before.`
    : "Not caught.";
}

async function editedRecord() {
  const result = await ask({ threads: turns(story.script), tamper: true });
  const changed = result.seal.changed;
  $("#seal").textContent = result.seal.intact || !changed
    ? "The record is unchanged."
    : `Caught. ${rupees(changed.before.match(/\d+/)[0])} was changed to ${rupees(changed.after.match(/\d+/)[0])}, and the seal broke.`;
}

/* ---------- step 4 ---------- */

function drawPicks() {
  $("#picks").replaceChildren(...GOALS.map((goal) => {
    const row = el("tr");
    const head = el("th", ASKS[goal]);
    head.scope = "row";
    row.append(head);
    for (const who of WHO) {
      const cell = el("td");
      cell.dataset.who = `You tell ${NAMES[who]}`;
      const group = el("div", undefined, "opts");
      group.setAttribute("role", "group");
      group.setAttribute("aria-label", `${ASKS[goal]} Your answer to ${NAMES[who]}`);
      const own = typed[who][goal];
      const options = CHOICES[goal].map(([label, words], i) => [EN ? label : words, !own && (picks[who][goal] || 0) === i, () => {
        picks[who][goal] = i;
        delete typed[who][goal];
      }]);
      if (own) options.push([`"${own}"`, true, () => {}]);
      options.forEach(([label, on, choose], i) => {
        const button = el("button", label);
        button.type = "button";
        button.setAttribute("aria-pressed", String(on));
        button.dataset.key = `${who}-${goal}-${i}`;
        button.addEventListener("click", () => {
          choose();
          drawPicks();
          $(`[data-key="${who}-${goal}-${i}"]`)?.focus();
          judgePicks().catch(problem);
        });
        group.append(button);
      });
      cell.append(group);
      row.append(cell);
    }
    return row;
  }));
}

const myThreads = () => Object.fromEntries(WHO.map((who) => [who, GOALS.map((goal) =>
  ({ goal, reply: typed[who][goal] || CHOICES[goal][picks[who][goal] || 0][1] }))]));

async function judgePicks() {
  const mine = ++asked;
  const result = await ask({ threads: myThreads() });
  if (mine !== asked) return;
  const verdict = result.verdict;
  const [word, hindi, meaning] = stampFor(verdict);
  $("#live").className = `live ${verdict.level}`;
  $("#live-word").textContent = EN ? word : hindi;
  const first = ranked(verdict.findings)[0];
  $("#live-why").textContent = first ? `${sentence(first, result.listing.pay)} ${meaning}` : meaning;
}

/* ---------- voice, language, moving between steps ---------- */

function speak(text) {
  if (!("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const words = new SpeechSynthesisUtterance(text);
  words.lang = "hi-IN";
  const hindi = speechSynthesis.getVoices().find((v) => v.lang.replace("_", "-") === "hi-IN");
  if (hindi) words.voice = hindi;
  speechSynthesis.speak(words);
}

function go(next, { push = true, quiet = false } = {}) {
  if (!story) return;
  const moved = next !== step;
  step = next;
  stopTimers();
  if ("speechSynthesis" in window) speechSynthesis.cancel();
  document.querySelectorAll(".step").forEach((section) => { section.hidden = Number(section.dataset.step) !== step; });
  document.querySelectorAll("[data-go]").forEach((button) => {
    if (Number(button.dataset.go) === step) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  });
  if (step === 2) {
    if (shown.suman === GOALS.length || quiet) drawRows();
    else playAnswers();
  }
  if (step === 3) {
    drawVerdict();
    if (voice && !quiet) speak(story.worker.hi);
  }
  if (step === 4) {
    drawPicks();
    judgePicks().catch(problem);
  }
  if (push && moved) window.history.pushState({ step }, "", `${location.pathname}${location.search}#step-${step}`);
  if (moved) {
    window.scrollTo(0, 0);
    document.querySelector(`.step[data-step="${step}"] h1`).focus({ preventScroll: true });
  }
}

function showLanguage() {
  $("#lang").textContent = EN ? "हिन्दी" : "English";
  $("#honest").textContent = `${EN ? "English view of a Hindi script. " : ""}The employer, both applicants and all rupees are simulated. Typed chat, no phone calls yet.`;
}

document.querySelectorAll("[data-go]").forEach((button) => button.addEventListener("click", () => go(Number(button.dataset.go))));
$("#start").addEventListener("click", () => { shown = { suraj: 0, suman: 0 }; go(2); });
$("#to-verdict").addEventListener("click", () => { shown = { suraj: 4, suman: 4 }; go(3); });
$("#to-try").addEventListener("click", () => go(4));
$("#speak").addEventListener("click", () => speak(story.worker.hi));
$("#again").addEventListener("click", () => renamedCompany().catch(problem));
$("#tamper").addEventListener("click", () => editedRecord().catch(problem));
$("#reset").addEventListener("click", () => {
  for (const who of WHO) { picks[who] = {}; typed[who] = {}; }
  shown = { suraj: 0, suman: 0 };
  $("#again-result").textContent = "";
  $("#seal").textContent = "";
  go(1);
});
$("#typed").addEventListener("submit", (event) => {
  event.preventDefault();
  const form = event.target.elements;
  const reply = form.reply.value.trim();
  if (!reply) return;
  typed[form.who.value][form.goal.value] = reply;
  form.reply.value = "";
  drawPicks();
  judgePicks().catch(problem);
});
$("#sound").addEventListener("click", () => {
  voice = !voice;
  $("#sound").setAttribute("aria-pressed", String(voice));
  $("#sound").textContent = voice ? "Voice on" : "Voice off";
  if (!voice && "speechSynthesis" in window) speechSynthesis.cancel();
});
$("#lang").addEventListener("click", () => {
  EN = !EN;
  window.history.replaceState(window.history.state, "", location.pathname + (EN ? "" : "?hi") + location.hash);
  showLanguage();
  if (!story) return;
  drawAd();
  if (step === 2) drawRows();
  if (step === 3) drawVerdict();
  if (step === 4) { drawPicks(); judgePicks().catch(problem); }
});
addEventListener("popstate", (event) => {
  if (event.state?.step) go(event.state.step, { push: false, quiet: true });
  else if (location.hash) jump(location.hash.slice(1)).catch(problem);
  else go(1, { push: false, quiet: true });
});

/* Jump points with no voice, for screenshots and for a live demo that stalls: /play#suraj, #end, #tamper, #again.
   #step-N is what the address bar holds, so a reload stays on the same step. */
async function jump(point) {
  const at = /^step-([1-4])$/.exec(point);
  if (at) {
    if (at[1] === "2") shown = { suraj: 4, suman: 4 };
    go(Number(at[1]), { push: false, quiet: true });
    return;
  }
  if (point === "suraj") {
    shown = { suraj: 4, suman: 0 };
    go(2, { push: false, quiet: true });
    return;
  }
  if (!["end", "tamper", "again"].includes(point)) return;
  shown = { suraj: 4, suman: 4 };
  go(3, { push: false, quiet: true });
  if (point === "tamper") await editedRecord();
  if (point === "again") await renamedCompany();
}

async function open() {
  showLanguage();
  const blank = await ask({});
  story = await ask({ threads: turns(blank.script) });
  drawAd();
  await jump(location.hash.slice(1));
}

open().catch(problem);
