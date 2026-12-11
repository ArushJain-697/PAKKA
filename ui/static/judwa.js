"use strict";

const NAMES = { suraj: "Suraj", suman: "Suman" };
const PITCH = { suraj: 0.8, suman: 1.35 };
const CHIPS = {
  vacancy: ["Haan hai, aa jao.", "Ladies ke liye vacancy nahi hai.", "Aa jao phir dekhenge."],
  pay: ["14000 haath mein.", "11000 milega.", "Aake pata chalega."],
  cuts: ["Koi katauti nahi.", "Rehne ka 1500 katega.", "Thoda bahut."],
  fee: ["Kuch nahi lagega.", "1500 security jama karna hoga.", "Aao to sahi."],
};
const ROWS = [["vacancy", "Job open?"], ["pay", "Pay in hand"], ["cuts", "Taken out"], ["fee", "Asked to pay"],
  ["gender_rule", "Rule by sex"]];

/* /judwa?en shows the same run in English, for people who do not read Hindi. Display only: the messages
   that are sent, read and sealed are the original ones. Anything typed by hand is shown as typed. */
const EN = new URLSearchParams(location.search).has("en");
const ENGLISH = {
  "Ludhiana factory. Packing. ₹14,000 + OT. Rehna free.": "Ludhiana factory. Packing. ₹14,000 plus overtime. Free stay.",
  "Helper chahiye. ₹15,000. Free joining.": "Helper wanted. ₹15,000. Free joining.",
  "Haan hai beta, aa jao.": "Yes, it is. Come over.",
  "14000 milega, rehna free.": "You get 14,000. Stay is free.",
  "Koi katauti nahi.": "Nothing is cut.",
  "Nahi nahi, kuch nahi lagega.": "No, you pay nothing.",
  "Haan hai, par ladies ko packing mein 11000 hi milega.": "Yes, but women get only 11,000 for packing.",
  "11000 haath mein.": "11,000 in hand.",
  "Rehne ka 1500 katega.": "1,500 is cut for the room.",
  "Aate hi 1500 security jama karna hoga, teen mahine baad wapas.": "Pay 1,500 security on arrival. Back after three months.",
  "Theek hai sir, ghar pe pooch ke batate hain.": "Okay, I will ask at home and tell you.",
};
const inView = (text) => (EN && ENGLISH[text]) || text;
const STAMPS_EN = { "PAISE MAANGE": "BLOCKED", "NIYAM ALAG": "BLOCKED", "BAAT BADLI": "HELD", "PURANA NUMBER": "HELD",
  "ADHOORA": "INCOMPLETE", "JAANCH BAAKI": "NOT TESTED", "KUCH NAHI MILA": "NOTHING FOUND" };

const $ = (selector, root = document) => root.querySelector(selector);
const rupees = (n) => "₹" + Number(n).toLocaleString("en-IN");
const el = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
};

let listing = "L1";
let threads = { suraj: [], suman: [] };
let history = null;
let tamper = false;
let view = null;
let run = 0;          // bumping this stops a playing story
let playing = false;
let lastStamp = "";

const plain = (t) => ({ suraj: t.suraj.map(({ goal, reply }) => ({ goal, reply })),
                        suman: t.suman.map(({ goal, reply }) => ({ goal, reply })) });

async function refresh() {
  const response = await fetch("/api/judwa", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ listing, threads: plain(threads), history, tamper }),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "the server did not answer");
  view = body;
  render();
}

function problem(error) {
  $("#error").textContent = "Could not update: " + error.message + ". Press Clear and try again.";
}

/* ---------- drawing ---------- */

function cell(who, key) {
  const facts = view.verdict.facts[who];
  const value = facts[key];
  if (key === "gender_rule") {
    if (value) return el("td", "stated", "stop");
    return threads[who].length ? el("td", "none heard") : el("td", "not asked", "empty");
  }
  if (value === undefined) return el("td", threads[who].length ? "no answer yet" : "not asked", "empty");
  if (key === "vacancy") return value ? el("td", "yes") : el("td", "no", "hold");
  if (key === "pay") return el("td", rupees(value), value < view.listing.pay ? "hold" : "");
  if (key === "cuts") return value ? el("td", rupees(value), "hold") : el("td", "nothing");
  return value ? el("td", value === true ? "yes" : rupees(value), "stop") : el("td", "no");
}

function drawSlip() {
  const written = { vacancy: "yes", pay: rupees(view.listing.pay), cuts: "none", fee: "none", gender_rule: "none" };
  $("#rows").replaceChildren(...ROWS.map(([key, label]) => {
    const row = el("tr");
    const head = el("th", label);
    head.scope = "row";
    row.append(head, el("td", written[key]), cell("suraj", key), cell("suman", key));
    return row;
  }));
}

function sentence(f) {
  const name = NAMES[f.who];
  const v = f.value;
  switch (f.kind) {
    case "fee": return `${name} was asked to pay${v ? " " + rupees(v) : ""}.`;
    case "gender_rule": return EN ? `${name} heard a rule by sex.` : `${name} heard a rule by sex: "${v}"`;
    case "below_listing": return `${name} was told ${rupees(v)}. The listing says ${rupees(view.listing.pay)}.`;
    case "cuts": return `${name}: ${rupees(v)} comes out of the pay.`;
    case "no_vacancy": return `${name} was told there is no job.`;
    case "pay_differs": return `Two prices for one job: Suraj ${rupees(v.suraj)}, Suman ${rupees(v.suman)}.`;
    case "vacancy_differs": return "One was told the job is open, the other that it is not. One test cannot say why.";
    case "cuts_differs": return `Different deductions: Suraj ${rupees(v.suraj)}, Suman ${rupees(v.suman)}.`;
    case "fee_differs": return `Only ${v.suman ? "Suman" : "Suraj"} was asked for money.`;
    case "seen_before": return `This number asked ${v.fee === null || v.fee === true ? "for money" : "for " + rupees(v.fee)}` +
      ` in an earlier test, under ${v.employer}.`;
    default: return f.kind;
  }
}

function stampWords() {
  const { level, findings } = view.verdict;
  const started = threads.suraj.length + threads.suman.length > 0;
  if (level === "stop") {
    return findings.some((f) => f.kind === "fee")
      ? ["PAISE MAANGE", "Asked for money. This job is blocked."]
      : ["NIYAM ALAG", "A rule by sex was stated. This job is blocked."];
  }
  if (level === "hold") {
    return findings.every((f) => f.kind === "seen_before")
      ? ["PURANA NUMBER", "This number asked for money before. Held for a person."]
      : ["BAAT BADLI", "The story changed. Held for a person to look."];
  }
  if (level === "unclear") {
    return started ? ["ADHOORA", "Incomplete. Silence never clears a job."]
                   : ["JAANCH BAAKI", "Not tested yet. No worker sees it."];
  }
  return ["KUCH NAHI MILA", "Nothing found in this test. We never say safe."];
}

function drawPhone(who) {
  const phone = $(`.phone[data-who="${who}"]`);
  const chat = $(".chat", phone);
  const next = view.next[who];
  const bubble = (q) => {
    const item = el("li", undefined, "ask");
    if (q.learnt) item.append(el("b", "Learned from the last test"));
    if (EN) item.append(document.createTextNode(q.english));
    else item.append(document.createTextNode(q.show), el("span", q.english));
    return item;
  };
  const items = [];
  for (const turn of threads[who]) items.push(bubble(turn.q), el("li", inView(turn.reply), "answer"));
  // A playing story adds its own question bubble before the scripted reply.
  if (next && !playing) items.push(bubble(next));
  if (!next && threads[who].length) items.push(el("li", inView("Theek hai sir, ghar pe pooch ke batate hain."), "ask"));
  chat.replaceChildren(...items);
  chat.scrollTop = chat.scrollHeight;

  const open = Boolean(next) && !playing;
  $("input", phone).disabled = !open;
  $("form button", phone).disabled = !open;
  $(".chips", phone).replaceChildren(...(open ? CHIPS[next.goal] : []).map((words) => {
    const chip = el("button", words);
    chip.type = "button";
    chip.addEventListener("click", () => send(who, words));
    return chip;
  }));
}

function render() {
  $("#error").textContent = "";
  $("#employer").textContent = view.listing.employer;
  $("#adtext").textContent = inView(view.listing.text);
  $("#contact").textContent = view.listing.contact + " (invented number)";
  $("#filter").textContent = view.listing_only === "fee" ? "fee found" : "nothing found";
  const alone = threads.suraj.length > 0;
  $("#only").textContent = !alone ? "not asked yet"
    : { nothing: "it would pass", unclear: "incomplete", hold: "held", stop: "blocked" }[view.only_suraj];
  $("#only-row").classList.toggle("flash", view.only_suraj === "nothing" && view.verdict.level !== "nothing");

  drawSlip();
  const [word, meaning] = stampWords();
  const stamp = $("#stamp");
  stamp.textContent = EN ? STAMPS_EN[word] : word;
  stamp.className = "stamp " + view.verdict.level;
  if (word !== lastStamp && view.verdict.level !== "unclear") {
    void stamp.offsetWidth;  // restart the animation
    stamp.classList.add("slam");
  }
  lastStamp = word;
  $("#meaning").textContent = meaning;
  $("#findings").replaceChildren(...view.verdict.findings.map((f) => el("li", sentence(f))));
  $("#line-hi").textContent = view.worker.hi;
  $("#line-en").textContent = view.worker.en;

  drawPhone("suraj");
  drawPhone("suman");

  const seal = $("#seal");
  seal.classList.toggle("broken", !view.seal.intact);
  seal.textContent = view.seal.intact
    ? `Record: ${view.seal.messages} replies sealed, code ${view.seal.head}`
    : `Record BROKEN: "${view.seal.changed.before}" was changed to "${view.seal.changed.after}"`;
  $("#tamper").textContent = tamper ? "Put the record back" : "Change one rupee in the record";
  $("#tamper").disabled = playing || !threads.suraj.concat(threads.suman).some((t) => /[1-9]/.test(t.reply));
  $("#again").disabled = playing || !(listing === "L1" && view.verdict.findings.some((f) => f.kind === "fee"));
  $("#play").textContent = playing ? "Stop" : "Play the story";
}

/* ---------- voice ---------- */

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function speak(text, pitch = 1) {
  if (!$("#sound").checked || !("speechSynthesis" in window)) return wait(900);
  return new Promise((resolve) => {
    const words = new SpeechSynthesisUtterance(text);
    words.lang = "hi-IN";
    words.pitch = pitch;
    const voice = speechSynthesis.getVoices().find((v) => v.lang.replace("_", "-") === "hi-IN");
    if (voice) words.voice = voice;
    const done = () => resolve();
    words.onend = done;
    words.onerror = done;
    setTimeout(done, 6000);  // some browsers never report the end
    speechSynthesis.speak(words);
  });
}

/* ---------- actions ---------- */

async function send(who, reply) {
  const next = view.next[who];
  if (!next || !reply.trim()) return;
  tamper = false;
  threads[who].push({ goal: next.goal, reply: reply.trim(), q: next });
  try {
    await refresh();
  } catch (error) {
    threads[who].pop();
    problem(error);
  }
}

function stop() {
  run += 1;
  playing = false;
  if ("speechSynthesis" in window) speechSynthesis.cancel();
}

async function clear() {
  stop();
  threads = { suraj: [], suman: [] };
  tamper = false;
  await refresh();
}

async function play() {
  if (playing) {
    stop();
    render();
    return;
  }
  await clear();
  const mine = ++run;
  const live = () => mine === run;
  playing = true;
  render();
  // Suraj first, all the way through, so the room sees a job that would pass. Then Suman.
  for (const who of ["suraj", "suman"]) {
    while (live() && view.next[who]) {
      const q = view.next[who];
      const line = view.script[who].find((t) => t.goal === q.goal);
      if (!line) break;
      const chat = $(`.phone[data-who="${who}"] .chat`);
      const item = el("li", q.show, "ask");
      item.append(el("span", q.english));
      if (q.learnt) item.prepend(el("b", "Learned from the last test"));
      chat.append(item);
      chat.scrollTop = chat.scrollHeight;
      await speak(q.say, PITCH[who]);
      if (!live()) return;
      await wait(500);
      if (!live()) return;
      threads[who].push({ goal: q.goal, reply: line.reply, q });
      await refresh();
      await wait(1100);
    }
    if (!live()) return;
    if (who === "suraj") await wait(2200);
  }
  playing = false;
  render();
  await speak(view.worker.hi);
}

for (const who of ["suraj", "suman"]) {
  const phone = $(`.phone[data-who="${who}"]`);
  $("form", phone).addEventListener("submit", (event) => {
    event.preventDefault();
    const input = $("input", phone);
    send(who, input.value);
    input.value = "";
  });
}
$("#play").addEventListener("click", () => play().catch(problem));
$("#reset").addEventListener("click", () => {
  listing = "L1";
  history = null;
  clear().catch(problem);
});
$("#again").addEventListener("click", () => {
  history = plain(threads);
  listing = "L2";
  clear().catch(problem);
});
$("#tamper").addEventListener("click", () => {
  tamper = !tamper;
  refresh().catch(problem);
});
$("#speak").addEventListener("click", () => {
  const box = $("#sound");
  const was = box.checked;
  box.checked = true;
  speak(view.worker.hi).then(() => { box.checked = was; });
});

/* Jump straight to a point in the story, with no voice: /judwa#suraj, #end, #tamper or #again.
   Used for screenshots, and as a fallback if the live run stalls on stage. */
async function jump(point) {
  const fill = async (who) => {
    while (view.next[who]) {
      const q = view.next[who];
      const line = view.script[who].find((t) => t.goal === q.goal);
      if (!line) return;
      threads[who].push({ goal: q.goal, reply: line.reply, q });
      await refresh();
    }
  };
  await fill("suraj");
  if (point === "suraj") return;
  await fill("suman");
  if (point === "tamper") {
    tamper = true;
    await refresh();
  }
  if (point !== "again") return;
  history = plain(threads);
  listing = "L2";
  await clear();
}

async function open() {
  if (EN) {
    document.body.classList.add("en");
    $(".top h1").textContent = "PAKKA twin test";
    $(".top p").textContent = "Two test applicants ask the employer before a real worker does.";
    $(".honest").prepend(document.createTextNode("English view of a Hindi script. "));
  }
  await refresh();
  const point = location.hash.slice(1);
  if (["suraj", "end", "tamper", "again"].includes(point)) await jump(point);
}

addEventListener("hashchange", () => location.reload());
open().catch(problem);
