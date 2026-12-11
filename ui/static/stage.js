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
    throw new Error("Cannot reach the demo server. Start it and try again.");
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
  block: "Lock a week's pay", day1: "Pay the first day", payday: "Run another payday",
  cause: "Ask why it was short", next_call: "Call the next factory", revoke: "Pull the locked money",
};
let upNext = null;

function boardView(state) {
  upNext = Object.keys(ADVANCE).find((name) => !state.done.includes(name)) || null;
  for (const item of document.querySelectorAll("[data-at]")) {
    item.classList.toggle("done", state.done.includes(item.dataset.at));
    if (item.dataset.at === upNext) item.setAttribute("aria-current", "step");
    else item.removeAttribute("aria-current");
  }
  $("#said").textContent = state.events.at(-1) || "Ravi has applied to Demo Electricals. The other factory locked pay for another worker a month ago.";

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
  $("#board").replaceChildren(jobs, ...(money.length ? money : [el("p", "No money has moved to Ravi yet.", "empty")]),
    el("p", `Sealed record: ${state.ledger.rows} entries, chain ${state.ledger.intact ? "intact" : "broken"}.`, "note"));

  const button = $("#advance");
  button.disabled = !upNext;
  button.hidden = !upNext;
  if (upNext) button.textContent = ADVANCE[upNext];
  // When the story is over, the way forward is the dark button.
  $("#onward").classList.toggle("go", !upNext);
  $("#onward").classList.toggle("big", !upNext);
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
  target.append(said, el("h3", "Sach Card for the Ludhiana job"), cardView(result.card));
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
  $("#status").textContent = "";
  try {
    boardView(await api(path, body));
  } catch (error) {
    $("#status").textContent = error.message;
    $("#status").className = "error";
    $("#status").scrollIntoView();
  }
}
$("#advance").addEventListener("click", () => { if (upNext) step("/api/story", { step: upNext }); });
$("#reset").addEventListener("click", () => step("/api/reset", {}));

api("/api/start").then((data) => {
  splitView(data.split);
  $("#home-card").replaceChildren(cardView(data.home));
  boardView(data.story);
  $("#status").textContent = "";
}).catch((error) => {
  $("#status").textContent = error.message;
  $("#status").className = "error";
});
