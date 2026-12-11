function render(view) {
  $("#held").replaceChildren(...(view.held.length ? view.held.map((h) => parchi(
    el("h3", {}, `${h.employer}: ${h.title}`),
    el("blockquote", {}, h.text),
    el("ul", {}, h.why.map((w) => el("li", {}, w))),
    el("div", { class: "row" },
      button(`uphold-${h.id}`, "Uphold: block it", () => act("review", { listing: h.id, upheld: true }), { class: "danger" }),
      button(`clear-${h.id}`, "Clear: nothing wrong found", () => act("review", { listing: h.id, upheld: false }), { class: "quiet" }))))
    : [el("p", { class: "empty" }, "Nothing is on hold. A job lands here when someone says the worker must pay, or a worker reports it.")]));
  $("#disputes").replaceChildren(...(view.disputes.length ? view.disputes.map((d) => parchi(
    el("h3", {}, `${d.employer}: ${d.title}`),
    el("p", {}, `The employer disputed day ${d.day}. Decide whether the worker is paid for it.`),
    el("div", { class: "row" },
      button(`pay-${d.listing}-${d.day}`, "Pay the day", () => act("resolve_day", { listing: d.listing, day: d.day, pay: true })),
      button(`refuse-${d.listing}-${d.day}`, "Do not pay", () => act("resolve_day", { listing: d.listing, day: d.day, pay: false }),
        { class: "quiet" }))))
    : [el("p", { class: "empty" }, "No disputed days.")]));
  $("#queue").replaceChildren(view.queue.length ? el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": "Queued calls and messages" },
    el("table", { class: "wide" },
      el("thead", {}, el("tr", {}, ["What", "To", "About"].map((h) => el("th", { scope: "col" }, h)))),
      el("tbody", {}, view.queue.map((q) => el("tr", {}, el("th", { scope: "row" }, q.kind), el("td", {}, q.to),
        el("td", {}, `${q.employer}${q.note ? `, ${q.note.replaceAll("_", " ")}` : ""}`))))))
    : el("p", { class: "empty" }, "Nothing is queued."));
}

$("#restart").addEventListener("click", async () => {
  try {
    await request("/api/restart", {});
    say("Demo data reset.");
  } catch (error) {
    say(error.message, true);
  }
  await refresh();
});

screen("desk", render);
