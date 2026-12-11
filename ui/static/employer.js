let selected = "ludhiana";
let latest = null;

function pick(id) {
  selected = id;
  keepFocus(() => render(latest));
  // On a phone the job opens below the list, so bring it into view.
  if (matchMedia("(max-width: 860px)").matches) $("#job-h").scrollIntoView({ block: "start" });
}

function callView(job) {
  const id = job.id;
  const call = job.call;
  const out = [el("h4", {}, "Check call")];
  if (job.fee) return [el("p", { class: "error" }, "This listing asks the worker for money. It is blocked and will not be called.")];
  if (!call) {
    return [...out, el("p", {}, "The agent asks what a worker would hesitate to ask. You type the answers."),
      button("start", "Take the call", () => act("start_call", { listing: id }), { class: "go" })];
  }
  out.push(el("ol", { class: "turns" }, call.turns.map((turn) =>
    el("li", { class: turn.who }, el("b", {}, turn.who === "agent" ? "PAKKA: " : "You: "), turn.said))));
  if (call.done) {
    out.push(el("p", {}, "The call is finished."),
      button("again", "Call again", () => act("start_call", { listing: id }), { class: "quiet" }));
    return out;
  }
  out.push(el("p", { class: "ask", id: "prompt" }, call.prompt));
  if (call.readback || (call.keypad && call.kind === "yesno")) {
    out.push(el("div", { class: "keys" },
      button("key1", [el("b", {}, "1"), call.readback ? " Right" : " Yes"], () => act("call_key", { listing: id, key: "1" })),
      button("key2", [el("b", {}, "2"), call.readback ? " Say again" : " No"], () => act("call_key", { listing: id, key: "2" }))));
  } else if (!call.keypad) {
    const input = el("input", { type: "text", name: "answer", maxlength: "300", id: "answer", key: "answer",
      autocomplete: "off", "aria-describedby": "prompt", required: true });
    const form = el("form", {}, el("label", { for: "answer" }, "Your answer, in Hindi or Hinglish"), input,
      el("button", { type: "submit" }, "Answer"));
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      await act("call_text", { listing: id, text: input.value });
      $("#answer")?.focus();
    });
    out.push(form);
  } else {
    out.push(el("p", {}, "A keypad cannot answer this one, so it stays unknown."));
  }
  out.push(el("div", { class: "row" },
    button("skip", "Skip this question", () => act("call_skip", { listing: id }), { class: "quiet" }),
    call.keypad ? null : button("keypad", "Switch to keypad only", () => act("call_keypad", { listing: id }), { class: "quiet" })));
  return out;
}

function afterCall(job) {
  const id = job.id;
  const out = [];
  if (job.contradictions.length) {
    out.push(el("h4", {}, "Your listing and your call disagree"),
      el("ul", {}, job.contradictions.map((c) => el("li", {}, c))),
      button("match", "Change the listing to match the call", () => act("match_listing", { listing: id })));
  }
  if (job.call?.done && job.unclear.length) {
    out.push(el("p", { class: "warn" }, `Not confirmed, so the job stays unchecked: ${job.unclear.join(", ").replaceAll("_", " ")}.`));
  }
  return out;
}

function moneyView(job) {
  const id = job.id;
  const out = [el("h4", {}, "Money")];
  if (job.label === "Checked" && job.applied && !job.locked) {
    out.push(el("p", {}, `Locks ${job.block_days} days' wages in your own account. A lock is permission to pay, not payment.`),
      button("lock", `Approve ${rupees(job.block_needed)} in my UPI app (simulated)`, () => act("lock", { listing: id }), { class: "go" }));
  } else if (job.label === "Checked" && !job.applied) {
    out.push(el("p", {}, "No worker has shown interest yet."));
  }
  if (job.locked) {
    if (job.seal) out.push(el("p", {}, "Promise sealed. Parchi code: ", el("strong", {}, job.seal.code),
      el("small", {}, " Pay, room and leave are now fixed for this lock.")));
    out.push(el("p", {}, job.accepted ? "Wages are locked." : "Wages are locked. Waiting for the worker to accept the parchi."),
      button("revoke", "Cancel the lock", () => act("revoke", { listing: id }), { class: "danger" }));
  }
  if (job.label === "Locked" && job.accepted && !job.fare_paid && job.interstate) {
    out.push(button("fare", `Pay the ${rupees(job.fare)} fare now`, () => act("fare", { listing: id })));
  }
  if (job.accepted && (!job.interstate || job.fare_paid) && job.pay_result !== "FULL") {
    out.push(el("div", { class: "row" },
      button("confirm", "Confirm a day worked", () => act("work_day", { listing: id, checked_in: true })),
      button("dispute", "Dispute a day", () => act("work_day", { listing: id, checked_in: false, disputed: true }), { class: "quiet" })));
  }
  if (job.working && !job.pay_result) {
    if (job.employer_filed) {
      out.push(el("p", {}, "Your pay entry is saved. The result shows when the worker has answered too."));
    } else {
      const amount = el("input", { type: "number", min: "0", max: "200000", id: "amount", key: "amount",
        value: job.promised_pay, required: true });
      const upi = el("input", { type: "checkbox", checked: true, key: "upi" });
      const form = el("form", {}, el("label", { for: "amount" }, "Payday: how much did you pay?"), amount,
        el("label", { class: "tick" }, upi, " Paid by UPI, so there is a bank record"),
        el("button", { type: "submit" }, "File the pay"));
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        act("employer_pay", { listing: id, amount: Number(amount.value), by_upi: upi.checked });
      });
      out.push(el("p", { class: "note" }, "You cannot see the worker's answer until you have filed yours."), form);
    }
  }
  if (job.pay_result) out.push(el("p", { class: "result" }, `Payday result: ${job.pay_result.toLowerCase()}.`));
  return out.length > 1 ? out : [];
}

function render(view) {
  latest = view;
  if (!view.jobs.some((j) => j.id === selected)) selected = view.jobs[0]?.id;
  $("#list").replaceChildren(el("ul", { class: "list" }, view.jobs.map((job) =>
    el("li", {}, button(`pick-${job.id}`, [el("span", {}, `${job.employer}: ${job.title}`), tierMark(job.label)],
      () => pick(job.id), { class: "choice", "aria-pressed": job.id === selected ? "true" : "false" })))));
  const job = view.jobs.find((j) => j.id === selected);
  $("#job").replaceChildren(!job ? el("p", { class: "empty" }, "No listings yet. Post one below.") : parchi(
    el("h3", {}, `${job.employer}, ${job.place}`),
    el("blockquote", {}, job.text),
    el("p", {}, tierMark(job.label), ` ${job.record}`),
    ...callView(job), ...afterCall(job), ...moneyView(job)));
  // The latest line of the call is the one being answered.
  const turns = $("#job .turns");
  if (turns) turns.scrollTop = turns.scrollHeight;
  if (!$("#trade").options.length) {
    $("#trade").replaceChildren(...view.trades.map((t) => el("option", { value: t }, t)));
    $("#place").replaceChildren(...Object.entries(view.places).map(([value, name]) => el("option", { value }, name)));
  }
}

$("#post").addEventListener("submit", async (event) => {
  event.preventDefault();
  const f = event.target.elements;
  const submit = event.target.querySelector("button");
  submit.disabled = true;
  try {
    await request("/api/do", { action: "post", employer: f.employer.value, title: f.title.value, trade: f.trade.value,
      place: f.place.value, in_hand: Number(f.in_hand.value), leave_days: Number(f.leave_days.value),
      room_free: f.room_free.checked, text: f.text.value, consent_record: f.consent_record.checked });
    event.target.reset();
    $("#post-result").replaceChildren(el("p", {}, "Posted. It is screened and listed above."));
    await refresh();
  } catch (error) {
    $("#post-result").replaceChildren(el("p", { class: "error" }, error.message));
  } finally {
    submit.disabled = false;
  }
});

screen("employer", render);
