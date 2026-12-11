const $ = (selector) => document.querySelector(selector);
const rupees = (n) => `${n < 0 ? "-" : ""}₹${Math.abs(n).toLocaleString("en-IN")}`;

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "onclick") node.addEventListener("click", value);
    else if (key === "key") node.dataset.key = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

const tierMark = (label, text = label) => el("span", { class: `tier ${label.replace(" ", "-")}` }, text);
const button = (key, text, onclick, props = {}) => el("button", { type: "button", key, onclick, ...props }, text);

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  };
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the server. Start it with: python3 ui/server.py");
  }
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function say(message, isError = false) {
  const status = $("#status");
  status.textContent = message;
  status.className = isError ? "error" : "";
}

// Rebuilding the screen must not drop a keyboard user back to the top.
function keepFocus(render) {
  const key = document.activeElement?.dataset.key;
  render();
  if (!key) return;
  const again = document.querySelector(`[data-key="${CSS.escape(key)}"]:not(:disabled)`);
  if (again) again.focus();
  else {
    const heading = $("#title");
    heading.tabIndex = -1;
    heading.focus();
  }
}

let refresh = async () => {};

async function act(action, args = {}) {
  try {
    await request("/api/do", { action, ...args });
    say("");
  } catch (error) {
    say(error.message, true);
  }
  await refresh();
  if ($("#status").className === "error") $("#status").scrollIntoView({ block: "nearest" });
}

function screen(view, render) {
  $("#status").tabIndex = -1;
  refresh = async () => {
    try {
      const data = await request(`/api/view/${view}`);
      keepFocus(() => render(data));
      if ($("#status").textContent === "Loading." || $("#status").textContent === "लोड हो रहा है।") say("");
    } catch (error) {
      say(error.message, true);
    }
  };
  return refresh();
}

function parchi(...children) {
  return el("article", { class: "parchi" }, ...children);
}

function cardTable(card, names = (name) => name) {
  return el("table", {}, el("tbody", {}, card.lines.filter(([, value]) => value).map(([name, value]) =>
    el("tr", {}, el("th", { scope: "row" }, names(name)), el("td", {}, rupees(value))))));
}

function moneyLine(from, amount, to, note) {
  return el("div", { class: "flow" }, el("span", {}, from), el("strong", {}, `${rupees(amount)} →`),
    el("span", {}, to), note ? el("small", {}, note) : null);
}
