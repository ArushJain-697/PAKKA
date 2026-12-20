const $ = (selector) => document.querySelector(selector);
const rupees = (n) => `${n < 0 ? "-" : ""}₹${Math.abs(n).toLocaleString("en-IN")}`;

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
const tierMark = (label) => el("span", label, `tier ${label.replace(" ", "-")}`);

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  };
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("The demo is unavailable. Check your connection and try again.");
  }
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function cardView(card) {
  const box = el("div");
  box.append(el("p", `Keeps ${rupees(card.keep)} a month`, "keep"));
  const table = el("table");
  for (const [name, value] of card.lines) {
    if (!value) continue;
    const row = el("tr");
    const head = el("th", name);
    head.scope = "row";
    row.append(head, el("td", rupees(value)));
    table.append(row);
  }
  box.append(table);
  for (const warning of card.warnings) box.append(el("p", warning, "error"));
  return box;
}

function splitView(rows) {
  $("#split").replaceChildren(...rows.map((row) => {
    const item = el("article");
    item.append(el("h3", row.name), el("blockquote", row.text));
    item.append(el("p", `Identity check: ${row.identity_pass ? "passes (registered)" : "fails (no registration)"}`));
    const money = el("p", "Money check: ");
    money.append(tierMark(row.pakka));
    item.append(money, el("p", row.amount ? `Asks the worker for ${rupees(row.amount)}: "${row.why}"` : row.why));
    return item;
  }));
}

const ADVANCE = {
  block: "Set aside Ravi's first week", day1: "Pay Ravi for day one", payday: "Check Sunil's payday",
  cause: "Ask Sunil what happened", next_call: "See the next employer's question", revoke: "See what happens if the pay is withdrawn",
};
let upNext = null;
let busy = false;

// These amounts describe the seeded walkthrough in pakka/demo/scenario.py.
const MOMENTS = {
  start: ["Ravi is ready to take the job.", "Demo Electricals must set aside six days of pay before he starts.", "₹2,100", "6 workdays × ₹350 a day", "Waiting for the employer"],
  block: ["Ravi's first week is set aside.", "The money stays in the employer's account until a payment is due.", "₹2,100", "Reserved for Ravi's wages", "Pay set aside"],
  day1: ["A day's work. A day's pay.", "Ravi's first wage comes from the money already set aside.", "", "", "Payment sent"],
  payday: ["Sunil's pay comes up short.", "At another factory, his bank record and his answer show the same problem.", "₹1,000", "₹12,000 promised · ₹11,000 received", "Job put on hold"],
  cause: ["A uniform charge explains the gap.", "Sunil reports a deduction. The short payment backs up his answer.", "Uniform charge", "His answer is kept from the employer.", "Reason recorded"],
  next_call: ["The next worker gets a better question.", "The next factory is asked about the charge before someone takes the job.", "", "", "Added to the next check"],
  revoke: ["The money goes. The job is blocked.", "Demo Electricals withdraws the remaining pay. Applicants are warned; Ravi keeps what was already paid.", "Job blocked", "Money already paid stays with the worker.", "Applicants warned"],
};

function boardView(state) {
  const completed = Object.keys(ADVANCE).filter((name) => state.done.includes(name));
  const last = completed.at(-1) || "start";
  const [title, caption, amount, label, status] = MOMENTS[last];
  upNext = Object.keys(ADVANCE).find((name) => !state.done.includes(name)) || null;
  for (const item of document.querySelectorAll("[data-at]")) {
    item.classList.toggle("done", state.done.includes(item.dataset.at));
    if (item.dataset.at === (last === "start" ? "block" : last)) item.setAttribute("aria-current", "step");
    else item.removeAttribute("aria-current");
  }
  $("#said").textContent = title;
  $("#stage-caption").textContent = caption;
  $("#stage-progress").textContent = completed.length ? `${completed.length} of 6 steps complete` : "Before the first day";
  const display = el("div", undefined, `pay-moment${["payday", "revoke"].includes(last) ? " attention" : ""}`);
  if (last === "day1") {
    const flow = state.flows.at(-1);
    display.append(el("p", rupees(flow.amount), "money-number"), el("p", `${flow.from} → ${flow.to}`, "money-label"));
    display.append(el("p", "Simulated transfer. Bank arrival is not demonstrated here.", "note"));
  } else if (last === "next_call") {
    display.append(el("p", state.questions.at(-1), "learned-question"));
  } else {
    display.append(el("p", amount, "money-number"), el("p", label, "money-label"));
  }
  display.append(el("p", status, "payment-state"));
  $("#board").replaceChildren(display);

  const jobs = el("ul", undefined, "jobs");
  for (const [name, tier] of Object.entries(state.tiers)) {
    const item = el("li");
    item.append(el("span", name), tierMark(tier));
    // "No finished jobs yet" under every name is noise; a real record is news.
    if (!state.records[name].startsWith("No finished jobs")) item.append(el("small", state.records[name]));
    jobs.append(item);
  }
  const money = state.flows.map((flow) => {
    const row = el("div", undefined, "flow");
    row.append(el("span", flow.from), el("strong", `${rupees(flow.amount)} →`), el("span", flow.to), el("small", flow.note));
    return row;
  });
  $("#story-record").replaceChildren(jobs, ...(money.length ? money : [el("p", "No money has moved to Ravi yet.", "empty")]),
    el("p", `${state.ledger.rows} saved entries. ${state.ledger.intact ? "The record matches its saved history." : "The record has changed."}`, "note"));

  const button = $("#advance");
  button.disabled = !upNext;
  button.hidden = !upNext;
  if (upNext) button.textContent = ADVANCE[upNext];
  $("#onward").hidden = Boolean(upNext);
  $("#reset").hidden = !completed.length;
  $("#next-label").textContent = last === "day1" ? "Next, meet Sunil at another factory." : "";
}

function fail(target, error) {
  target.replaceChildren(el("p", error.message, "error"));
}

async function submit(form, target, path, body) {
  const button = form.querySelector("button");
  button.disabled = true;
  target.replaceChildren(el("p", "Checking.", "empty"));
  try {
    return await api(path, body);
  } catch (error) {
    fail(target, error);
    return null;
  } finally {
    button.disabled = false;
  }
}

$("#call-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const fields = event.target.elements;
  const target = $("#call-result");
  const result = await submit(event.target, target, "/api/call", {
    in_hand: Number(fields.in_hand.value), room_charge: Number(fields.room_charge.value),
    leave_days: Number(fields.leave_days.value), fee: fields.fee.checked, confirmed: fields.confirmed.checked,
  });
  if (!result) return;
  const first = el("p", "After the call: ");
  first.append(tierMark(result.tier));
  target.replaceChildren(first);
  for (const item of result.contradictions) target.append(el("p", `Contradiction: ${item}`));
  if (result.unclear.length) target.append(el("p", "A critical answer was not confirmed, so it stays unclear."));
  if (result.contradictions.length) {
    const after = el("p", "If the listing is edited to match the call: ");
    after.append(tierMark(result.after_edit));
    target.append(after);
  }
  const said = el("details");
  const lines = el("ol");
  lines.append(...result.transcript.map((turn) => el("li", `${turn.who === "agent" ? "PAKKA" : "Supervisor"}: ${turn.said}`)));
  said.append(el("summary", "Read the call transcript"), lines);
  target.append(said, el("h3", "What the worker keeps"), cardView(result.card));
});

$("#forward-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const target = $("#forward-result");
  const result = await submit(event.target, target, "/api/check", { text: event.target.elements.text.value });
  if (!result) return;
  const message = result.fee
    ? `This asks you for money${result.amount ? ` (${rupees(result.amount)})` : ""}. Do not pay. No PAKKA job asks for money at any step.`
    : "The rules found no request for money. This does not mean the employer is safe: they are not checked.";
  target.replaceChildren(el("p", message, result.fee ? "error" : ""));
});

async function step(path, body) {
  if (busy) return;
  busy = true;
  $("#advance").disabled = true;
  $("#reset").disabled = true;
  $("#board").setAttribute("aria-busy", "true");
  $("#status").textContent = "";
  $("#status").className = "";
  try {
    boardView(await api(path, body));
    $("#said").focus({ preventScroll: true });
  } catch (error) {
    $("#status").textContent = error.message;
    $("#status").className = "error";
    $("#status").scrollIntoView();
  } finally {
    busy = false;
    $("#advance").disabled = !upNext;
    $("#reset").disabled = false;
    $("#board").removeAttribute("aria-busy");
  }
}
$("#advance").addEventListener("click", () => { if (upNext) step("/api/story", { step: upNext }); });
$("#reset").addEventListener("click", () => step("/api/reset", {}));

function loadStory() { return api("/api/start").then((data) => {
  splitView(data.split);
  $("#home-card").replaceChildren(cardView(data.home));
  boardView(data.story);
  $("#status").textContent = "";
}).catch((error) => {
  $("#status").textContent = error.message;
  $("#status").className = "error";
  const retry = el("button", "Try loading again");
  retry.type = "button";
  retry.addEventListener("click", loadStory);
  $("#status").append(" ", retry);
}); }
loadStory();
