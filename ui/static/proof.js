function table(caption, head, rows) {
  return el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": caption },
    el("table", { class: "wide" }, el("caption", {}, caption),
      el("thead", {}, el("tr", {}, head.map((h) => el("th", { scope: "col" }, h)))),
      el("tbody", {}, rows.map(([first, ...rest]) => el("tr", {}, el("th", { scope: "row" }, first),
        rest.map((cell) => el("td", {}, String(cell))))))));
}

const percent = (x) => `${Math.round(x * 100)}%`;
const range = (x) => `${percent(x.mean)} (${percent(x.min)} to ${percent(x.max)})`;

function render({ metrics }) {
  if (!metrics) {
    $("#proof").replaceChildren(el("p", { class: "empty" }, "No metrics.json yet. Run: python3 -m pakka.eval.metrics"));
    return;
  }
  const dev = metrics.dev_G;
  const names = { rules: "Fee rules", rules_plus_second_voter_holds: "Rules and second check", B1_keyword_filter: "Keyword filter (baseline)" };
  const ghost = metrics.M14_M15_ghost_simulated;
  const spread = metrics.M13_exposure_simulated;
  $("#proof").replaceChildren(
    el("h2", {}, "Texts nobody read while fixing the rules"),
    el("p", { class: "warn" }, metrics.labels.held_out),
    el("ul", {}, Object.entries(metrics.held_out).map(([set, value]) => el("li", {}, typeof value === "string"
      ? `Set ${set}: ${value}`
      : `Set ${set}: ${value.rules.scams_let_through} of ${value.rules.n_scam} scams let through and ` +
        `${value.rules.honest_blocked} of ${value.rules.n_honest} honest texts blocked. ` +
        `The keyword baseline: ${value.B1.scams_let_through} and ${value.B1.honest_blocked}.`))),
    el("h2", {}, "Development text, not proof"),
    el("p", { class: "warn" }, "We wrote both the sentences and the rules, so a perfect score here shows nothing about real scams."),
    table("Fee gate on generated sentences", ["Method", "Scams", "Let through", "Honest", "Wrongly blocked"],
      Object.entries(dev).map(([k, v]) => [names[k], v.n_scam, v.scams_let_through, v.n_honest, v.honest_blocked])),
    el("p", {}, `Time for one check: ${metrics.M4_gate_latency_ms.p50} ms median, ${metrics.M4_gate_latency_ms.p95} ms at the 95th percentile, on this machine.`),
    el("h2", {}, "Simulated markets"),
    el("p", { class: "warn" }, metrics.labels.simulated),
    table("Ghost jobs caught from employer behaviour, mean and range over 20 markets",
      ["By", "Ghosts caught", "Honest flagged", "New honest flagged", "Established honest flagged"],
      Object.entries(ghost).map(([day, v]) => [day.replace("_", " "), range(v.ghost_recall), range(v.false_flag_overall),
        range(v.false_flag_new), range(v.false_flag_established)])),
    table("How evenly jobs reach workers", ["Ranking", "Unevenness (Gini)", "Most applicants on one job", "Workers with an option"],
      [["Plain ranking", spread.plain_ranking], ["Fair allocation", spread.fair_allocation]].map(([n, v]) =>
        [n, v.job_exposure_gini, v.max_applicants_on_one_job, v.workers_with_an_option])));
}

screen("proof", render);
