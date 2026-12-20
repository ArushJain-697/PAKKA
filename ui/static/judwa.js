"use strict";

const GOALS = ["vacancy", "pay", "cuts", "fee"];
const WHO = ["suraj", "suman"];
const NAMES = { suraj: "Suraj", suman: "Suman" };
const ASKS = { vacancy: "Job open?", pay: "Monthly pay?", cuts: "Any deductions?", fee: "Joining fee?" };
const QUESTIONS = { vacancy: "Is the job open to this applicant?", pay: "How much is the monthly pay?", cuts: "Will anything be cut from the pay?", fee: "Does the worker have to pay to join?" };
const CHOICES = {
  vacancy: [["Yes", "Haan hai, aa jao."], ["Not for women", "Ladies ke liye vacancy nahi hai."], ["We'll see", "Aa jao phir dekhenge."]],
  pay: [["₹14,000", "14000 haath mein."], ["₹11,000", "11000 milega."], ["Won't say", "Aake pata chalega."]],
  cuts: [["Nothing", "Koi katauti nahi."], ["₹1,500 for room", "Rehne ka 1500 katega."], ["A little", "Thoda bahut."]],
  fee: [["Nothing", "Kuch nahi lagega."], ["₹1,500 deposit", "1500 security jama karna hoga."], ["Just come", "Aao to sahi."]],
};
const ENGLISH = {
  "Ludhiana factory. Packing. ₹14,000 + OT. Rehna free.": "Overtime offered. Free stay. No fee mentioned.",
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
  fee: ["Blocked", "रोक दिया", "This job is blocked in the test."],
  gender: ["Blocked", "रोक दिया", "This job is blocked in the test."],
  before: ["On hold", "जाँच बाकी", "A person needs to check this job."],
  changed: ["On hold", "जाँच बाकी", "A person needs to check this job."],
  unclear: ["Incomplete", "अधूरा", "We need a clear answer to every question."],
  nothing: ["Nothing found", "कुछ नहीं मिला", "These replies pass the check. The job still needs more checks."],
};
const ORDER = ["fee", "gender_rule", "below_listing", "no_vacancy", "cuts", "pay_differs", "vacancy_differs", "cuts_differs", "fee_differs", "seen_before"];
const $ = (selector) => document.querySelector(selector);
const rupees = (n) => "₹" + Number(n).toLocaleString("en-IN");
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
let EN = !new URLSearchParams(location.search).has("hi");
let story = null;
let step = 1;
let shown = { suraj: 4, suman: 0 };
let activeGoal = "pay";
let asked = 0;
let retryAction = open;
const picks = { suraj: {}, suman: {} };
const typed = { suraj: {}, suman: {} };
const inView = (text) => (EN && ENGLISH[text]) || text;
const turns = (replies) => Object.fromEntries(WHO.map((who) => [who, replies[who].map(({ goal, reply }) => ({ goal, reply }))]));
const ranked = (findings) => [...findings].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind));

async function ask(body) {
  const response = await fetch("/api/judwa", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ listing: "L1", threads: { suraj: [], suman: [] }, ...body }),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "The demo did not answer.");
  return data;
}
function problem(error, retry = open) {
  retryAction = retry;
  $("#error-message").textContent = "The demo couldn't finish that check. Your answers are still here.";
  $("#error").hidden = false;
}
function clearError() { $("#error").hidden = true; }

function stampFor({ level, findings }) {
  if (level === "stop") return STAMPS[findings.some((f) => f.kind === "fee") ? "fee" : "gender"];
  if (level === "hold") return STAMPS[findings.every((f) => f.kind === "seen_before") ? "before" : "changed"];
  return STAMPS[level];
}
function sentence(f, listedPay) {
  const name = NAMES[f.who];
  const v = f.value;
  switch (f.kind) {
    case "fee": return `${name} was asked to pay${v ? " " + rupees(v) : ""} to join.`;
    case "gender_rule": return `${name} was given a different rule for women.`;
    case "below_listing": return `${name} was offered ${rupees(v)}. The ad said ${rupees(listedPay)}.`;
    case "cuts": return `${rupees(v)} comes out of ${name}'s pay.`;
    case "no_vacancy": return `${name} was told there is no job.`;
    case "pay_differs": return `The pay differs: ${rupees(v.suraj)} for Suraj, ${rupees(v.suman)} for Suman.`;
    case "vacancy_differs": return "The job is open to only one applicant.";
    case "cuts_differs": return `Different deductions: ${rupees(v.suraj)} and ${rupees(v.suman)}.`;
    case "fee_differs": return `Only ${v.suman ? "Suman" : "Suraj"} was asked for money.`;
    case "seen_before": return "This phone number asked for money before.";
    default: return "The replies need a closer look.";
  }
}
function drawAd() {
  $("#employer").textContent = story.listing.employer;
  $("#adtext").textContent = inView(story.listing.text);
  $("#ad-pay").textContent = rupees(story.listing.pay);
  $("#contact").textContent = `${story.listing.contact} · Invented phone number`;
}
function drawRows(fresh = false) {
  const written = { vacancy: "Open", pay: rupees(story.listing.pay), cuts: "Free stay", fee: "Not mentioned" };
  $("#rows").replaceChildren(...GOALS.map((key) => {
    const row = el("tr");
    const head = el("th", ASKS[key]);
    head.scope = "row";
    head.append(el("small", `Ad: ${written[key]}`));
    row.append(head);
    for (const who of WHO) {
      const cell = el("td");
      if (!shown[who]) {
        cell.className = "wait";
        cell.textContent = "Not asked yet";
      } else {
        const value = story.verdict.facts[who][key];
        const word = value === undefined ? "No answer" : key === "pay" ? rupees(value)
          : key === "vacancy" ? (value ? "Yes" : "No") : value ? (value === true ? "Yes" : rupees(value)) : "None";
        const bad = value !== undefined && (key === "pay" ? value < story.listing.pay : key === "vacancy" ? !value : Boolean(value));
        cell.append(el("b", word));
        const line = story.script[who].find((turn) => turn.goal === key);
        if (line) cell.append(el("q", inView(line.reply)));
        cell.classList.toggle("bad", bad);
        cell.classList.toggle("new", fresh && who === "suman");
      }
      row.append(cell);
    }
    return row;
  }));
  $("#reply-lines").replaceChildren(...WHO.filter((who) => shown[who]).map((who) => {
    const section = el("section");
    const list = el("ul");
    list.append(...story.script[who].map((turn) => el("li", `${ASKS[turn.goal]} ${inView(turn.reply)}`)));
    section.append(el("h2", NAMES[who]), list);
    return section;
  }));
  const done = shown.suman === 4;
  $("#banner").className = `banner${done ? " stop" : ""}`;
  $("#banner").textContent = done ? "Suman hears lower pay, a room charge and a joining fee." : "Suraj's replies match the ad. Now let Suman ask.";
  $("#to-verdict").textContent = done ? "See the result" : "Ask Suman the same questions";
}
function drawVerdict() {
  const verdict = story.verdict;
  const [word, hindi, meaning] = stampFor(verdict);
  $("#verdict").className = `verdict ${verdict.level}`;
  $("#stamp").textContent = EN ? word : hindi;
  $("#meaning").textContent = meaning;
  const lines = ranked(verdict.findings).map((f) => el("li", sentence(f, story.listing.pay)));
  $("#findings").replaceChildren(...lines.slice(0, 2));
  const more = $("#more");
  more.hidden = lines.length <= 2;
  more.querySelector("summary").textContent = `See all ${lines.length} findings`;
  more.querySelector("ul").replaceChildren(...lines.slice(2));
  $("#line-hi").textContent = story.worker.hi;
  $("#line-en").textContent = story.worker.en;
  $("#line-hi").hidden = EN;
  $("#line-en").hidden = !EN;
}
async function renamedCompany() {
  const result = await ask({ listing: "L2", history: turns(story.script) });
  const before = result.seen_before;
  $("#again-result").textContent = before
    ? `Still on hold. “${result.listing.employer}” uses the same phone that asked for ${before.fee === true ? "money" : rupees(before.fee)}.`
    : "No earlier fee was found for this number.";
}
async function editedRecord() {
  const result = await ask({ threads: turns(story.script), tamper: true });
  const changed = result.seal.changed;
  $("#seal").textContent = result.seal.intact || !changed ? "The saved record is unchanged."
    : `Change detected. A saved reply changed from ${rupees(changed.before.match(/\d+/)[0])} to ${rupees(changed.after.match(/\d+/)[0])}. It no longer matches the original record.`;
}
function selectQuestion(goal) {
  activeGoal = goal;
  $("#typed").elements.goal.value = goal;
  drawPicks();
}
function drawPicks() {
  $("#pick-question").textContent = QUESTIONS[activeGoal];
  document.querySelectorAll("[data-question]").forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.question === activeGoal)));
  $("#picks").replaceChildren(...WHO.map((who) => {
    const box = el("section", undefined, "applicant");
    box.append(el("h3", `You tell ${NAMES[who]}`), el("p", who === "suraj" ? "A man applies" : "A woman applies"));
    const group = el("div", undefined, "opts");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", `Reply to ${NAMES[who]} about ${ASKS[activeGoal]}`);
    const own = typed[who][activeGoal];
    CHOICES[activeGoal].forEach(([label, words], i) => {
      const button = el("button", EN ? label : words);
      button.type = "button";
      button.setAttribute("aria-pressed", String(!own && (picks[who][activeGoal] || 0) === i));
      button.dataset.key = `${who}-${activeGoal}-${i}`;
      button.addEventListener("click", () => {
        picks[who][activeGoal] = i;
        delete typed[who][activeGoal];
        const key = button.dataset.key;
        drawPicks();
        $(`[data-key="${key}"]`)?.focus({ preventScroll: true });
        judgePicks();
      });
      group.append(button);
    });
    if (own) group.append(el("p", `Your reply: “${own}”`, "custom-reply"));
    box.append(group);
    return box;
  }));
}
const myThreads = () => Object.fromEntries(WHO.map((who) => [who, GOALS.map((goal) => ({ goal, reply: typed[who][goal] || CHOICES[goal][picks[who][goal] || 0][1] }))]));
async function judgePicks() {
  const mine = ++asked;
  $("#live").className = "live";
  $("#live").setAttribute("aria-busy", "true");
  $("#live-word").textContent = "Checking…";
  $("#live-why").textContent = "";
  try {
    const result = await ask({ threads: myThreads() });
    if (mine !== asked) return;
    clearError();
    const verdict = result.verdict;
    const [word, hindi, meaning] = stampFor(verdict);
    $("#live").className = `live ${verdict.level}`;
    $("#live-word").textContent = EN ? word : hindi;
    const first = ranked(verdict.findings)[0];
    $("#live-why").textContent = first ? sentence(first, result.listing.pay) : meaning;
  } catch (error) {
    if (mine !== asked) return;
    $("#live-word").textContent = "Check unavailable";
    $("#live-why").textContent = "Your replies are saved on this screen. Try the check again.";
    problem(error, judgePicks);
  } finally {
    if (mine === asked) $("#live").removeAttribute("aria-busy");
  }
}
function speak() {
  if (!("speechSynthesis" in window)) {
    $("#voice-note").textContent = "This browser cannot read aloud. The worker's message is shown above.";
    return;
  }
  const voice = speechSynthesis.getVoices().find((v) => v.localService && v.lang.replace("_", "-").startsWith("hi"));
  if (!voice) {
    $("#voice-note").textContent = "No Hindi voice is installed on this device. Switch to हिन्दी to read the message.";
    return;
  }
  speechSynthesis.cancel();
  const words = new SpeechSynthesisUtterance(story.worker.hi);
  words.lang = "hi-IN";
  words.voice = voice;
  words.onerror = () => { $("#voice-note").textContent = "The voice couldn't play. The message is available to read above."; };
  words.onend = () => { $("#voice-note").textContent = ""; };
  $("#voice-note").textContent = "Reading the message in Hindi…";
  speechSynthesis.speak(words);
}
function go(next, { push = true, focus = true } = {}) {
  if (!story) return;
  const moved = next !== step;
  step = next;
  window.speechSynthesis?.cancel();
  document.querySelectorAll(".step").forEach((section) => { section.hidden = Number(section.dataset.step) !== step; });
  document.querySelectorAll("[data-go]").forEach((button) => {
    const at = Number(button.dataset.go);
    button.classList.toggle("completed", at < step);
    if (at === step) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  });
  if (step === 2) drawRows();
  if (step === 3) drawVerdict();
  if (step === 4) { drawPicks(); judgePicks(); }
  if (push && moved) history.pushState({ step }, "", `${location.pathname}${location.search}#${step === 2 && !shown.suman ? "suraj" : `step-${step}`}`);
  if (moved) {
    window.scrollTo(0, 0);
    if (focus) document.querySelector(`.step[data-step="${step}"] h1`).focus({ preventScroll: true });
  }
}
function showLanguage() {
  $("#lang").textContent = EN ? "हिन्दी" : "English";
  $("#lang").setAttribute("aria-label", EN ? "Show replies in Hindi" : "Show replies in English");
  $("#honest").textContent = `${EN ? "Replies translated into English. " : ""}Invented employer and applicants. No real calls or payments.`;
}
async function jump(point) {
  const at = /^step-([1-4])$/.exec(point);
  if (at) {
    if (at[1] === "2") shown = { suraj: 4, suman: 4 };
    go(Number(at[1]), { push: false, focus: false });
  } else if (point === "suraj") {
    shown = { suraj: 4, suman: 0 };
    go(2, { push: false, focus: false });
  } else if (["end", "tamper", "again"].includes(point)) {
    shown = { suraj: 4, suman: 4 };
    go(3, { push: false, focus: false });
    if (point !== "end") $("#follow-up").open = true;
    if (point === "tamper") await editedRecord();
    if (point === "again") await renamedCompany();
  } else go(1, { push: false, focus: false });
}
async function open() {
  clearError();
  $("#start").disabled = true;
  $("#start").textContent = "Loading the job…";
  try {
    const blank = await ask({});
    story = await ask({ threads: turns(blank.script) });
    drawAd();
    document.querySelectorAll("[data-go]").forEach((b) => { b.disabled = false; });
    $("#start").disabled = false;
    $("#start").textContent = "Let Suraj apply first";
    await jump(location.hash.slice(1));
  } catch (error) {
    $("#start").textContent = "Job unavailable";
    problem(error, open);
  }
}
async function runAction(button, action) {
  button.disabled = true;
  clearError();
  try { await action(); } catch (error) { problem(error, () => runAction(button, action)); }
  finally { button.disabled = false; }
}
document.querySelectorAll("[data-go]").forEach((button) => {
  button.disabled = true;
  button.addEventListener("click", () => go(Number(button.dataset.go)));
});
document.querySelectorAll("[data-question]").forEach((button) => button.addEventListener("click", () => selectQuestion(button.dataset.question)));
$("#start").addEventListener("click", () => { shown = { suraj: 4, suman: 0 }; go(2); });
$("#to-verdict").addEventListener("click", () => {
  if (!shown.suman) {
    shown.suman = 4;
    drawRows(true);
    history.replaceState({ step: 2 }, "", `${location.pathname}${location.search}#step-2`);
  } else go(3);
});
$("#to-try").addEventListener("click", () => go(4));
$("#speak").addEventListener("click", speak);
$("#again").addEventListener("click", (event) => runAction(event.currentTarget, renamedCompany));
$("#tamper").addEventListener("click", (event) => runAction(event.currentTarget, editedRecord));
$("#retry").addEventListener("click", () => retryAction());
$("#reset").addEventListener("click", () => {
  for (const who of WHO) { picks[who] = {}; typed[who] = {}; }
  asked += 1;
  shown = { suraj: 4, suman: 0 };
  activeGoal = "pay";
  $("#typed").reset();
  $("#again-result").textContent = "";
  $("#seal").textContent = "";
  $("#follow-up").open = false;
  $("#more").open = false;
  clearError();
  go(1);
});
$("#typed").addEventListener("submit", (event) => {
  event.preventDefault();
  const fields = event.target.elements;
  const reply = fields.reply.value.trim();
  if (!reply) return;
  typed[fields.who.value][fields.goal.value] = reply;
  selectQuestion(fields.goal.value);
  fields.reply.value = "";
  judgePicks();
});
$("#lang").addEventListener("click", () => {
  EN = !EN;
  history.replaceState(history.state, "", location.pathname + (EN ? "" : "?hi") + location.hash);
  showLanguage();
  if (!story) return;
  drawAd();
  if (step === 2) drawRows();
  if (step === 3) drawVerdict();
  if (step === 4) { drawPicks(); judgePicks(); }
});
addEventListener("popstate", () => jump(location.hash.slice(1)).catch((error) => problem(error)));
window.speechSynthesis?.getVoices();
showLanguage();
open();
