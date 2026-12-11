let paused = false;

function render(view) {
  const paid = view.flows.reduce((sum, f) => sum + f.amount, 0);
  const count = (tier) => view.listings.filter((l) => l.tier === tier).length;
  $("#totals").replaceChildren(...[[rupees(paid), "paid to workers", "good"], [count("Locked"), "jobs with pay locked"],
    [count("On hold"), "jobs on hold"], [count("Blocked"), "jobs blocked"]].map(([figure, label, tone]) =>
    el("li", { class: tone }, el("b", {}, String(figure)), label)));
  $("#flows").replaceChildren(...(view.flows.length
    ? view.flows.map((f) => moneyLine(f.from, f.amount, f.to, { fare: "Fare, paid before travel", salary: "Payday, by UPI" }[f.kind] || "Day wage"))
    : [el("p", { class: "empty" }, "No money has moved yet. Lock wages on the employer screen to start.")]));
  $("#stopped").replaceChildren(...view.blocked.map((b) => el("p", { class: "stopped" },
    `Stopped: ${b.employer} asked the worker for ${b.amount ? rupees(b.amount) : "money"}. No line is ever drawn that way.`)));
  // An empty record is said once for the whole list, not repeated under every employer.
  const finished = (l) => !l.record.startsWith("No finished");
  $("#tiers").replaceChildren(el("ul", { class: "list" }, view.listings.map((l) =>
    el("li", {}, tierMark(l.tier), ` ${l.employer}: ${l.title}`, finished(l) ? el("small", { class: "record" }, l.record) : null))),
    ...(view.listings.some(finished) ? [] : [el("p", { class: "note" }, "An employer's payment record appears here after a job finishes.")]));
  const learned = Object.entries(view.questions).flatMap(([trade, qs]) => qs.map((q) => el("blockquote", {}, `${trade}: ${q}`)));
  $("#learned").replaceChildren(...(learned.length ? learned : [el("p", { class: "empty" }, "None yet. A broken promise adds one. ",
    el("a", { href: "/stage" }, "See an example on Locked pay."))]));
  $("#events").replaceChildren(el("ol", {}, view.events.map((e) =>
    el("li", {}, el("b", {}, e.who), ` ${e.what} → `, tierMark(e.now)))));
  $("#ledger").replaceChildren(
    el("p", {}, "Every promise and payment is sealed. Anyone can check a receipt offline."),
    el("p", {}, `${view.ledger.rows} entries. Chain ${view.ledger.intact ? "intact" : "broken"}. ` +
      `Published anchors: ${{ OK: "match", UNANCHORED: "none yet", BROKEN: "DO NOT MATCH" }[view.ledger.anchored] || view.ledger.anchored}.`),
    el("p", {}, el("a", { href: "/api/anchors", download: "anchors.txt" }, "Download the published anchors")),
    el("p", { class: "hash" }, view.ledger.head));
}

$("#pause").addEventListener("click", () => {
  paused = !paused;
  $("#pause").setAttribute("aria-pressed", String(paused));
  $("#pause").textContent = paused ? "Resume updates" : "Pause updates";
});

screen("board", render);
setInterval(() => { if (!paused && !document.hidden) refresh(); }, 3000);
