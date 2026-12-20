const TEXT = {
  hi: {
    title: "काम चुनिए", other: "English", jobs: "काम चुनिए", lead: "तनख़्वाह और अगला कदम देखने के लिए काम चुनिए।", none: "अभी कोई जाँचा हुआ काम नहीं है।",
    help: "मदद चाहिए या शिकायत करनी है?", monthly: "महीने में बचेंगे",
    code: "आपका कोड", codeNote: "PAKKA का हर सच्चा संदेश इसी कोड से शुरू होता है।",
    warned: "सावधान: इस मालिक की शिकायत आई है। पैसे न दें और जाने से पहले पूछें",
    Locked: "पक्की", Checked: "जाँची हुई", Unchecked: "बिना जाँच", "On hold": "रुकी हुई", Blocked: "बंद", Expired: "पुरानी",
    meaning: { Locked: "पहले हफ़्ते की तनख़्वाह लॉक है।", Checked: "जाँची हुई, पर पैसा लॉक नहीं।",
      Unchecked: "अभी पक्की नहीं। कोई पैसे माँगे तो नीचे बताइए।", "On hold": "जाँच चल रही है।", Blocked: "यह काम बंद है।", Expired: "यह काम पुराना हो गया।" },
    keeps: "हर महीने हाथ में बचेंगे", listen: "सुनिए", details: "हिसाब देखिए", interested: "मुझे यह काम चाहिए",
    waitLock: "मालिक के पैसे लॉक होने का इंतज़ार करें।", accept: "पर्ची मंज़ूर करें",
    waitFare: "किराया मिलने तक घर से न निकलें।", farePaid: "किराया मिल गया", present: "आज काम पर आया",
    noNet: "आज का निशान नहीं लग पाया", days: "आपके दिन", payQ: "क्या पूरी तनख़्वाह मिली?",
    pay: ["पूरी मिली", "कम मिली", "अभी नहीं मिली"], filed: "आपका जवाब दर्ज है। मालिक का हिसाब आने पर नतीजा दिखेगा।",
    result: { FULL: "पूरी तनख़्वाह मिली।", SHORT: "तनख़्वाह कम मिली।", UNPAID: "तनख़्वाह नहीं मिली।",
      DISPUTED: "आपका और मालिक का हिसाब अलग है। एक व्यक्ति देखेगा।", UNKNOWN: "सबूत पूरा नहीं है, इसलिए नतीजा पता नहीं।" },
    causeQ: "क्या हुआ? एक बटन दबाइए। आपका जवाब मालिक को नहीं बताया जाता।",
    causes: ["पैसे बताए से कम", "कटौती या कमरे का पैसा", "बहुत दूर या महँगा", "त्योहार या मौसम पर घर", "काम कुछ और निकला",
      "किसी ने पैसे लिए या बुरा बर्ताव", "निजी कारण"], item: "किस चीज़ की कटौती? (जैसे uniform)", thanks: "धन्यवाद। दर्ज हो गया।",
    unsafe: "मेरा फ़ोन या पहचान पत्र ले लिया गया", report: "इस मालिक ने पैसे माँगे", sheet: "सबूत की पर्ची",
    back: "त्योहार के बाद वापसी का सुझाव: दिन", send: "जाँचिए", paste: "मिला हुआ संदेश यहाँ लिखें",
    forward: "संदेश जाँचिए", fee: "इस संदेश में आपसे पैसे माँगे गए हैं। पैसे मत दीजिए। PAKKA का कोई काम पैसे नहीं माँगता।",
    noFee: "पैसे माँगने की बात नहीं मिली। इसका मतलब यह नहीं कि मालिक जाँचा हुआ है।",
    noVoice: "इस फ़ोन में बिना इंटरनेट वाली आवाज़ नहीं मिली।",
    lines: { "In hand": "हाथ में", "Overtime confirmed on call": "ओवरटाइम", Room: "कमरा", Food: "खाना",
      "Local travel": "आना-जाना", Phone: "फ़ोन", "Trips home, per month": "घर का किराया, महीने का" },
    leave: (days) => `त्योहार की छुट्टी: ${days} दिन`, notChecked: "तनख़्वाह अभी मालिक से पक्की नहीं हुई है।",
    chhath: "छठ पाँचवें हफ़्ते में है और छुट्टी कम है।", fare: "ऐसे काम में किराया पहले मिलता है।",
    deductions: "कानून के हिसाब से कटौती तनख़्वाह के आधे से ज़्यादा नहीं हो सकती।",
    seal: "पर्ची का कोड", sealNote: "यह वादा पैसे लॉक होते समय जमा हो गया। कोड बदल जाए तो वादा बदला है।",
    waitDay: (days) => `दिन ${days.join(", ")}: कोई व्यक्ति तय करेगा।`,
    receipt: "रसीद उतारिए", anchors: "छपे हुए निशान", verify: "बिना इंटरनेट जाँच: python3 receipt.py receipt.json anchors.txt",
  },
  en: {
    title: "Find work", other: "हिन्दी", jobs: "Choose a job", lead: "Choose a job to see what you keep and what happens next.", none: "No jobs to show right now.",
    help: "Get help or report a problem", monthly: "left / month",
    code: "Your code word", codeNote: "Every genuine PAKKA message starts with it.",
    warned: "Careful: this employer has been reported. Do not pay, and ask before you travel",
    Locked: "Locked", Checked: "Checked", Unchecked: "Unchecked", "On hold": "On hold", Blocked: "Blocked", Expired: "Expired",
    meaning: { Locked: "The first week's wages are locked.", Checked: "Checked, but no money is locked.",
      Unchecked: "Not confirmed yet. If anyone asks for money, report it below.", "On hold": "Someone is checking this.",
      Blocked: "This job is closed.", Expired: "This job has expired." },
    keeps: "Left each month after estimated costs", listen: "Listen", details: "Pay, costs and things to check", interested: "I want this job",
    waitLock: "Wait until the employer sets aside your wages.", accept: "Accept these job terms",
    waitFare: "Do not leave home until the fare is paid.", farePaid: "Fare received", present: "I came to work today",
    noNet: "I could not mark today", days: "Your days", payQ: "Did you get the full pay?",
    pay: ["Full", "Less", "Not yet"], filed: "Your answer is saved. The result shows when the employer has filed too.",
    result: { FULL: "You were paid in full.", SHORT: "The pay was short.", UNPAID: "The pay has not come.",
      DISPUTED: "Your account and the employer's differ. A person will look.", UNKNOWN: "There is not enough proof, so the result is unknown." },
    causeQ: "What happened? Press one key. The employer is not told your answer.",
    causes: ["Pay less than told", "A deduction or room charge", "Too far or too costly", "Going home for a festival or season",
      "The work was different", "Someone charged or mistreated me", "My own reasons"], item: "What was cut? (for example uniform)",
    thanks: "Thank you. It is recorded.", unsafe: "My phone or ID was taken", report: "This employer asked me for money",
    sheet: "Evidence sheet", back: "Suggested return after the festival: day", send: "Check",
    paste: "Paste the message you received", forward: "Check a message",
    fee: "This message asks you for money. Do not pay. No PAKKA job asks for money.",
    noFee: "No request for money was found. This does not mean the employer is checked.",
    noVoice: "This device has no offline voice.", lines: {},
    leave: (days) => `Festival leave: ${days} days`, notChecked: "The pay is not confirmed with the employer yet.",
    chhath: "Chhath falls in week 5 and the leave is too short.", fare: "For a job like this the fare is paid first.",
    deductions: "By law, deductions cannot exceed half the wage.",
    seal: "Your promise code", sealNote: "Keep this code. It records the terms you accepted.",
    waitDay: (days) => `Day ${days.join(", ")}: a person will decide.`,
    receipt: "Download receipt", anchors: "Published anchors", verify: "Check offline: python3 receipt.py receipt.json anchors.txt",
  },
};

let lang = localStorage.getItem("lang") === "hi" ? "hi" : "en";
let data = null;
let selectedJob = null;
const T = () => TEXT[lang];

function speak(sentence) {
  // Only on-device voices, so nothing is sent to a speech service.
  const voice = window.speechSynthesis?.getVoices().find((v) => v.localService && v.lang.startsWith(lang));
  if (!voice) return say(T().noVoice, true);
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(sentence);
  utterance.voice = voice;
  speechSynthesis.speak(utterance);
}

// The server decides what to warn about; Hindi only translates the lines it knows.
const KNOWN = [[/^Pay not checked/, "notChecked"], [/falls in week/, "chhath"], [/^Inter-state/, "fare"], [/deductions/, "deductions"]];
function warnings(job) {
  return (job.card.warnings || []).map((line) => {
    if (lang === "en") return line;
    const hit = KNOWN.find(([pattern]) => pattern.test(line));
    return hit ? T()[hit[1]] : line;
  });
}

function keys(prefix, labels, onPick) {
  return el("div", { class: "keys" }, labels.map((label, i) =>
    button(`${prefix}-${i + 1}`, [el("b", {}, String(i + 1)), ` ${label}`], () => onPick(i + 1))));
}

function nextStep(job) {
  const id = job.id;
  if (!job.applied) {
    return [button(`want-${id}`, T().interested, () => act("interested", { listing: id }), { class: "go" })];
  }
  if (!job.accepted) {
    return job.locked
      ? [button(`accept-${id}`, T().accept, () => act("accept", { listing: id }), { class: "go" })]
      : [el("p", { class: "wait" }, T().waitLock)];
  }
  if (job.interstate && !job.fare_paid) return [el("p", { class: "wait" }, T().waitFare)];

  const out = [];
  if (job.fare_paid) out.push(el("p", {}, `${T().farePaid}: ${rupees(job.fare_paid)}`));
  if (job.pay_result !== "FULL") {
    out.push(el("div", { class: "row" },
      button(`present-${id}`, T().present, () => act("work_day", { listing: id, checked_in: true })),
      button(`nonet-${id}`, T().noNet, () => act("work_day", { listing: id, checked_in: false }), { class: "quiet" })));
  }
  if (job.ledger.length) {
    out.push(el("p", {}, `${T().days}: ${job.ledger.map((d) => `${d.day}${d.paid ? ` (${rupees(d.paid)})` : ""}`).join(", ")}`));
  }
  if (job.pay_result) out.push(el("p", { class: "result" }, T().result[job.pay_result]));
  else if (job.worker_filed) out.push(el("p", {}, T().filed));
  else if (job.working) {
    const answers = ["full", "less", "not_yet"];
    out.push(el("p", { class: "ask" }, T().payQ),
      keys(`pay-${id}`, T().pay, (n) => act("worker_pay", { listing: id, answer: answers[n - 1] })));
  }
  if (job.cause_done) out.push(el("p", {}, T().thanks));
  else if (["SHORT", "UNPAID", "DISPUTED"].includes(job.pay_result)) {
    const item = el("input", { type: "text", id: `item-${id}`, maxlength: "30", key: `item-${id}` });
    out.push(el("p", { class: "ask" }, T().causeQ), el("label", { for: `item-${id}` }, T().item), item,
      keys(`cause-${id}`, T().causes, (n) => act("cause", { listing: id, answer: n, item: item.value })));
  }
  if (job.return_plan) out.push(el("p", {}, `${T().back} ${job.return_plan.day}`));
  if (job.disputed_days.length) out.push(el("p", { class: "wait" }, T().waitDay(job.disputed_days)));
  if (job.ledger.length) {
    out.push(button(`sheet-${id}`, T().sheet, async (event) => {
      const box = event.currentTarget.nextElementSibling;
      const files = box.nextElementSibling;
      try {
        const sheet = await request("/api/sheet", { listing: id });
        box.textContent = sheet.text;
        box.hidden = false;
        const blob = new Blob([JSON.stringify(sheet.receipt, null, 2)], { type: "application/json" });
        files.replaceChildren(
          el("a", { href: URL.createObjectURL(blob), download: `pakka-receipt-${id}.json` }, T().receipt), " · ",
          el("a", { href: "/api/anchors", download: "anchors.txt" }, T().anchors),
          el("p", { class: "note" }, T().verify));
      } catch (error) {
        say(error.message, true);
      }
    }, { class: "quiet" }), el("pre", { hidden: true }), el("div", { class: "receipt" }));
  }
  return out;
}

function jobView(job) {
  const spoken = [job.employer, job.title, T()[job.label], T().meaning[job.label],
    `${T().keeps} ${job.card.keep} ₹`, T().leave(job.leave_days), ...warnings(job)].join("। ");
  return parchi(
    el("h3", { id: "selected-job-title", tabindex: "-1" }, job.employer),
    el("p", { class: "note" }, job.place),
    el("p", {}, `${job.title} `, tierMark(job.label, T()[job.label])),
    el("p", { class: "keep" }, rupees(job.card.keep)),
    el("p", { class: "note" }, T().keeps),
    el("p", {}, T().meaning[job.label]),
    job.seal ? el("p", { class: "seal" }, `${T().seal}: `, el("strong", {}, job.seal.code), el("small", {}, ` ${T().sealNote}`)) : null,
    ...nextStep(job),
    el("div", { class: "foot" },
      button(`listen-${job.id}`, T().listen, () => speak(spoken)),
      el("details", { key: `sum-${job.id}`, open: openSums.has(job.id) },
        el("summary", { onclick: () => openSums.has(job.id) ? openSums.delete(job.id) : openSums.add(job.id) }, T().details),
        el("p", {}, T().leave(job.leave_days)),
        cardTable(job.card, (name) => T().lines[name] || name),
        warnings(job).length ? el("ul", { class: "warns" }, warnings(job).map((w) => el("li", {}, w))) : null)),
    job.applied ? el("details", { class: "job-help" }, el("summary", {}, T().help),
      el("div", { class: "row" },
        job.label !== "Blocked" ? button(`report-${job.id}`, T().report, () => act("report", { listing: job.id }), { class: "danger" }) : null,
        job.accepted ? button(`unsafe-${job.id}`, T().unsafe, () => act("documents_taken", { listing: job.id }), { class: "danger" }) : null)) : null,
  );
}
const openSums = new Set();

function jobChoice(job) {
  return button(`choose-${job.id}`, [
    el("span", { class: "job-name" }, job.title),
    el("span", { class: "job-place" }, `${job.employer} · ${job.place}`),
    el("span", { class: "job-pay" }, rupees(job.card.keep), " ", el("small", {}, T().monthly)),
    tierMark(job.label, T()[job.label]),
  ], () => {
    selectedJob = job.id;
    keepFocus(() => render(data));
    if (matchMedia("(max-width: 650px)").matches) {
      $("#selected-job-title")?.scrollIntoView({ block: "start" });
      $("#selected-job-title")?.focus({ preventScroll: true });
    }
  }, { "aria-pressed": String(selectedJob === job.id) });
}

function render(view) {
  data = view;
  document.documentElement.lang = lang;
  $("#title").textContent = T().title;
  $("#lead").textContent = T().lead;
  $("#lang").textContent = T().other;
  $("#jobs-h").textContent = T().jobs;
  $("#forward-h").textContent = T().forward;
  $("#forward-label").textContent = T().paste;
  $("#forward-send").textContent = T().send;
  $("#codeword").replaceChildren(el("p", { class: "code" }, `${T().code}: `, el("strong", {}, view.code_word),
    el("small", {}, ` ${T().codeNote}`)));
  $("#warned").replaceChildren(...view.warned.map((name) => el("p", { class: "error" }, `${T().warned}: ${name}`)));
  if (!view.jobs.some((job) => job.id === selectedJob)) {
    selectedJob = (view.jobs.find((job) => job.applied) || view.jobs.find((job) => job.checked) || view.jobs[0])?.id;
  }
  $("#job-list").replaceChildren(...view.jobs.map(jobChoice));
  const selected = view.jobs.find((job) => job.id === selectedJob);
  $("#jobs").replaceChildren(selected ? jobView(selected) : el("p", { class: "empty" }, T().none));
}

$("#lang").addEventListener("click", () => {
  lang = lang === "hi" ? "en" : "hi";
  localStorage.setItem("lang", lang);
  $("#forward-result").replaceChildren();
  say("");
  if (data) render(data);
});

$("#forward").addEventListener("submit", async (event) => {
  event.preventDefault();
  const box = $("#forward-result");
  const submit = event.target.querySelector("button");
  submit.disabled = true;
  box.textContent = lang === "hi" ? "जाँच रहे हैं…" : "Checking the message…";
  try {
    const result = await request("/api/screen", { text: event.target.elements.text.value });
    // replaceChildren prints a null as the word "null", so the absent lines are dropped first.
    box.replaceChildren(...[el("p", { class: result.fee ? "error" : "" },
      result.fee ? `${T().fee}${result.amount ? ` (${rupees(result.amount)})` : ""}` : T().noFee),
      result.known_payee ? el("p", { class: "error" }, result.known_payee) : null,
      result.warning ? el("p", { class: "warn" }, result.warning) : null].filter(Boolean));
  } catch (error) {
    box.replaceChildren(el("p", { class: "error" }, error.message));
  } finally {
    submit.disabled = false;
  }
});

window.speechSynthesis?.getVoices();
screen("worker", render);
