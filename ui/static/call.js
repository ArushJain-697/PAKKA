"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const names = {suraj: "Suraj", suman: "Suman"};
  const labels = {advance_payment: "Money before starting", documents_kept: "Original documents kept",
    changed_terms: "The offer changed", unequal_terms: "Different rules for this applicant", pressure: "Pressure to commit"};
  let ready = false, active = false, ending = false, call = null, earlier = null;
  let provider = "bolna", bolnaCall = null;
  let peer, channel, stream, tick, deadline, connectDeadline, reviewDeadline, requestController;
  let generation = 0, queue = Promise.resolve(), unsaved = false, transcript = [];
  let speechOrder = new Map();
  let responseActive = false, reviewSent = false, inputSpeaking = false, finishing = false, speechPending = new Set();
  const fragment = new URLSearchParams(location.hash.slice(1));
  const caseId = fragment.get("case");
  const workerInvite = fragment.get("worker_invite");
  const contextHash = () => caseId ? "&case=" + caseId : workerInvite ? "&worker_invite=" + workerInvite : "";
  let caseReady = !caseId && !workerInvite;
  const deskCode = () => { try { return sessionStorage.getItem("pakka-helper-code") || ""; } catch { return ""; } };
  if (caseId) {
    $("worker-record-link").href = "/help#id=" + encodeURIComponent(caseId);
    $("worker-record-link").hidden = false;
    $("worker-record-note").hidden = false;
  }
  if (fragment.has("invite")) {
    $("access-code").value = fragment.get("invite");
    history.replaceState(null, "", location.pathname);
  }

  function showError(message) { $("error").textContent = message; $("error").hidden = !message; }
  function screen(id) { for (const name of ["setup", "conversation", "result"]) $(name).hidden = name !== id; }
  async function api(path, body, signal, timeoutMs = 10000) {
    const controller = signal ? null : new AbortController();
    const timeout = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;
    try {
      const response = await fetch(path, {method: body ? "POST" : "GET",
        headers: body ? {"Content-Type": "application/json", ...(caseId ? {"X-Pakka-Desk-Code": deskCode()} : {})} : {},
        body: body ? JSON.stringify(body) : undefined, signal: signal || controller.signal});
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "The server could not complete that request.");
      return result;
    } catch (error) {
      if (error.name === "AbortError") throw new Error("The server took too long to respond. Please try again.");
      throw error;
    } finally { clearTimeout(timeout); }
  }
  async function setupStatus() {
    $("start").disabled = true;
    $("start").textContent = "Checking calling…";
    try {
      const status = await api("/api/voice/status");
      ready = status.ready;
      provider = status.provider;
      $("processors").textContent = status.processors;
      $("missing-settings").textContent = status.missing?.length ? `Missing settings: ${status.missing.join(", ")}` : "";
      if (provider === "openai") $("setup-instructions").textContent = "This host uses the optional OpenAI adapter. Add OPENAI_API_KEY to the server’s .env, then restart. Public demos also need PAKKA_CALL_CODE.";
      $("code-field").hidden = !status.requires_code;
      $("access-code").required = status.requires_code;
      $("setup-status").textContent = status.message;
      $("setup-status").hidden = ready;
      $("host-setup").hidden = ready;
      $("start").textContent = ready ? "Start the call" : "Calling isn’t connected";
      $("start").disabled = !ready || !caseReady;
    } catch (error) {
      ready = false;
      $("start").textContent = "Calling unavailable";
      $("host-setup").hidden = false;
      showError(error.message);
    }
  }
  function send(event) {
    if (channel?.readyState !== "open") throw new Error("The call connection has closed.");
    channel.send(JSON.stringify(event));
  }
  function release() {
    clearInterval(tick); clearTimeout(deadline); clearTimeout(connectDeadline); clearTimeout(reviewDeadline);
    requestController?.abort();
    stream?.getTracks().forEach(track => track.stop());
    if (channel) channel.onclose = null;
    if (peer) peer.onconnectionstatechange = null;
    channel?.close(); peer?.close();
    const stopping = bolnaCall; bolnaCall = null;
    stopping?.stop().catch(() => {});
    $("remote-audio").srcObject = null;
    $("play-audio").hidden = true;
    active = false;
  }
  function enqueue(operation) {
    queue = queue.then(operation).catch(error => {
      unsaved = true;
      $("saved-state").textContent = "· some words were not saved";
      showError(error.message + " The review may be incomplete.");
    });
    return queue;
  }
  function addSpeech(role, id, value) {
    if (!value?.trim() || transcript.some(turn => turn.id === id)) return;
    if (!speechOrder.has(id)) speechOrder.set(id, speechOrder.size);
    const turn = {id, role, text: value.trim(), order: speechOrder.get(id)};
    transcript.push(turn);
    transcript.sort((a,b) => a.order - b.order);
    renderTranscript();
    if (!ending) {
      $("speaker").textContent = role === "recruiter" ? "You, as recruiter" : "Pakka";
      $("spoken").textContent = turn.text;
    }
    enqueue(async () => {
      call = await api("/api/voice/event", {id: call.id, action: "transcript", item_id: id, role, text: turn.text, order: turn.order});
      if (!unsaved) $("saved-state").textContent = "· saved";
    });
  }
  function renderTranscript() {
    $("transcript-section").hidden = transcript.length === 0;
    $("transcript").replaceChildren(...transcript.map(turn => {
      const li = document.createElement("li"), who = document.createElement("strong"), words = document.createElement("p");
      who.textContent = turn.role === "recruiter" ? "You, as recruiter" : "Pakka";
      words.textContent = turn.text; li.append(who, words); return li;
    }));
  }
  function renderResult(saved) {
    call = saved;
    screen("result");
    $("result-person").textContent = `Call for ${names[call.applicant]} · saved roleplay`;
    $("result-title").textContent = call.outcome.title;
    $("result-message").textContent = call.outcome.message;
    $("result").dataset.status = call.outcome.status;
    const list = items => items.map(text => { const li = document.createElement("li"); li.textContent = text; return li; });
    $("next-steps").replaceChildren(...list(call.brief?.next_steps || []));
    $("unanswered").replaceChildren(...list(call.brief?.unanswered || []));
    $("unanswered-section").hidden = !call.brief?.unanswered?.length;
    $("retry-review").hidden = call.provider !== "bolna" || !!call.review || (call.review_attempts || 0) >= 3;
    $("again").className = $("retry-review").hidden ? "go big" : "quiet";
    $("record-source").textContent = call.transcript_source === "bolna"
      ? (call.transcript_final ? "Transcript fetched from Bolna by Pakka’s server." : "The final transcript has not arrived from Bolna yet.")
      : "Transcript relayed by this browser.";
    if (call.review) $("record-source").textContent += " Review saved in this call record.";
    $("findings").replaceChildren(...(call.review?.findings || []).map(finding => {
      const section = document.createElement("section"), heading = document.createElement("h2");
      const quote = document.createElement("blockquote"), detail = document.createElement("p");
      section.className = "finding"; heading.textContent = labels[finding.kind];
      quote.textContent = `“${finding.quote}”`; detail.textContent = finding.detail;
      section.append(heading);
      if (finding.earlier_quote) {
        const earlierLabel = document.createElement("p"), earlierQuote = document.createElement("blockquote"), currentLabel = document.createElement("p");
        earlierLabel.textContent = `For ${names[finding.earlier_applicant]}`;
        earlierQuote.textContent = `“${finding.earlier_quote}”`;
        currentLabel.textContent = `For ${names[call.applicant]}`;
        section.append(earlierLabel, earlierQuote, currentLabel);
      }
      section.append(quote, detail); return section;
    }));
    $("again").textContent = `Try ${call.applicant === "suraj" ? "Suman" : "Suraj"}`;
    $("result-title").focus();
    if (earlier && earlier.id !== call.id) {
      $("earlier-section").hidden = false;
      const title = document.createElement("p"), link = document.createElement("a");
      title.textContent = `${names[earlier.applicant]}: ${earlier.outcome.title}`;
      link.href = `/call#record=${earlier.id}`; link.textContent = "Open that call record";
      link.target = "_blank"; link.rel = "noopener";
      $("earlier").replaceChildren(title, link);
    }
  }
  async function finish(message = "") {
    if (finishing || (!active && !ending)) return;
    finishing = true;
    release();
    generation++;
    await queue;
    try {
      if (call?.id) {
        const saved = await api("/api/voice/event", {id: call.id, action: "end"});
        renderResult(saved);
      history.replaceState(null, "", `#record=${saved.id}${contextHash()}`);
      } else { screen("setup"); $("title").focus(); }
    } catch (error) {
      screen("setup"); message = error.message;
    }
    ending = false; finishing = false;
    $("start").disabled = !ready;
    if (message) showError(message);
  }
  async function requestReview() {
    if (!ending || finishing || reviewSent || responseActive || inputSpeaking || speechPending.size) return;
    reviewSent = true;
    await queue;
    try {
      if (unsaved) throw new Error("Some speech could not be saved. No complete review is available.");
      const prepared = await api("/api/voice/event", {id: call.id, action: "prepare_review"});
      send(prepared.event);
    } catch (error) { await finish(error.message); }
  }
  async function endAndReview() {
    if (ending) return;
    if (provider === "bolna") { await finishBolna(); return; }
    if (!call?.id || channel?.readyState !== "open") { await finish(); return; }
    ending = true;
    clearTimeout(deadline); clearInterval(tick);
    stream?.getTracks().forEach(track => { track.enabled = false; });
    $("mute").disabled = true; $("end").disabled = true;
    $("call-status").textContent = "Reviewing the conversation…";
    $("speaker").textContent = "Call ended";
    $("spoken").textContent = "Pakka is checking what was actually said.";
    $("remote-audio").muted = true;
    if (responseActive) send({type: "response.cancel"});
    reviewDeadline = setTimeout(() => finish("The review did not finish. The saved call remains incomplete."), 18000);
    // Let transcription of the last spoken turn arrive before requesting a review.
    setTimeout(() => requestReview(), 1200);
  }

  function connected() {
    clearTimeout(connectDeadline);
    $("call-status").textContent = "Connected"; $("spoken").textContent = "Pakka will speak first.";
    $("mute").disabled = false; $("end").textContent = "End & review";
    const started = Date.now();
    tick = setInterval(() => { const seconds = Math.floor((Date.now() - started) / 1000); $("timer").textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`; }, 1000);
    deadline = setTimeout(endAndReview, 150000);
  }

  async function startBolna(applicant, token) {
    if (!window.BolnaWebCall) throw new Error("The call library did not load. Refresh and try again.");
    requestController = new AbortController();
    connectDeadline = setTimeout(() => finish("The call did not connect in time. Please try again."), 45000);
    const voice = new window.BolnaWebCall({audioElement: $("remote-audio"), transcript: "final", getSession: async () => {
      const result = await api("/api/voice/start", {applicant, job: $("job").value, case_id: caseId, worker_invite: workerInvite,
        consent: $("consent").checked, code: $("access-code").value,
        previous: earlier && earlier.job === $("job").value.trim() && earlier.applicant !== applicant ? earlier.id : null}, requestController.signal);
      if (token !== generation || !active) {
        await api("/api/voice/event", {id: result.id, action: "end"});
        throw new Error("Call cancelled.");
      }
      call = {id: result.id, applicant, provider: "bolna"};
      history.replaceState(null, "", `#record=${result.id}${contextHash()}`);
      return result.session;
    }});
    bolnaCall = voice;
    voice.on("call-start", () => { if (token === generation && active && !ending) connected(); });
    voice.on("transcript", () => {
      if (token !== generation || ending) return;
      transcript = voice.getTranscript().map(turn => ({id: turn.id, role: turn.role === "user" ? "recruiter" : "pakka", text: turn.text}));
      renderTranscript();
      $("saved-state").textContent = "· live preview; final transcript arrives after the call";
      const latest = transcript.at(-1);
      if (latest) { $("speaker").textContent = latest.role === "recruiter" ? "You, as recruiter" : "Pakka"; $("spoken").textContent = latest.text; }
    });
    voice.on("call-end", () => { if (token === generation && active && !ending) finishBolna(); });
    voice.on("error", error => {
      if (token !== generation || !active || ending) return;
      if (error.code === "autoplay_blocked") { $("play-audio").hidden = false; return; }
      const message = error.code === "microphone_denied" ? "Microphone access was declined. Allow it in your browser settings, then try again."
        : error.code === "at_capacity" ? "All call slots are busy. Please try again shortly."
        : "The voice connection could not continue. You can retry the call or review any saved conversation.";
      if (call?.id) finishBolna(message); else finish(message);
    });
    $("remote-audio").muted = false;
    await voice.start();
  }

  async function finishBolna(message = "") {
    if (ending || finishing) return;
    if (!call?.id) { await finish(message); return; }
    ending = true;
    const token = generation, id = call.id;
    clearTimeout(deadline); clearInterval(tick); clearTimeout(connectDeadline);
    $("mute").disabled = true; $("end").disabled = true;
    $("call-status").textContent = "Getting the saved conversation…";
    $("speaker").textContent = "Call ended";
    $("spoken").textContent = "Pakka is waiting for the call record, then checking what was said.";
    screen("conversation");
    const stopped = bolnaCall; bolnaCall = null;
    try {
      await stopped?.stop();
      release();
      await api("/api/voice/event", {id, action: "end"});
      history.replaceState(null, "", `#record=${id}${contextHash()}`);
      for (let attempt = 0; attempt < 12; attempt++) {
        if (token !== generation) return;
        call = await api("/api/voice/review", {id}, null, 40000);
        if (call.review) break;
        $("call-status").textContent = call.review_state === "running" ? "Reviewing the conversation…" : "Waiting for the saved transcript…";
        if (attempt < 11) await new Promise(resolve => setTimeout(resolve, 2500));
      }
      if (!call.review) message ||= "The call record is still being prepared. Use ‘Finish the review’ in a moment; you do not need another call.";
    } catch (error) { message = error.message; }
    finally {
      release();
      if (token === generation) {
        try {
          call = await api("/api/voice/record?id=" + encodeURIComponent(id));
          transcript = call.transcript; renderTranscript();
          $("saved-state").textContent = call.transcript_final ? "· saved by Bolna" : "· waiting for the call record";
          renderResult(call);
        } catch (error) { screen("setup"); message = error.message; }
        ending = false; $("start").disabled = !ready;
        showError(message);
      }
    }
  }
  async function handle(event, token) {
    if (token !== generation) return;
    const itemId = event.item_id || event.item?.id;
    if (itemId && ["conversation.item.created", "conversation.item.added", "input_audio_buffer.committed"].includes(event.type) && !speechOrder.has(itemId)) speechOrder.set(itemId, speechOrder.size);
    if (event.type === "response.created") responseActive = true;
    if (event.type === "input_audio_buffer.committed") speechPending.add(event.item_id);
    if (event.type === "input_audio_buffer.speech_started") {
      inputSpeaking = true;
      if (!ending) $("call-status").textContent = "Listening to you";
    }
    if (event.type === "input_audio_buffer.speech_stopped") {
      inputSpeaking = false;
      if (ending) setTimeout(requestReview, 200);
    }
    if (event.type === "conversation.item.input_audio_transcription.completed") {
      speechPending.delete(event.item_id);
      addSpeech("recruiter", event.item_id, event.transcript);
      if (ending) await requestReview();
    }
    if (event.type === "conversation.item.input_audio_transcription.failed") {
      speechPending.delete(event.item_id);
      unsaved = true;
      showError("A spoken answer could not be transcribed. The review may be incomplete.");
    }
    if (event.type === "response.output_audio_transcript.done") addSpeech("pakka", event.item_id, event.transcript);
    if (event.type === "output_audio_buffer.started" && !ending) $("call-status").textContent = "Pakka is speaking";
    if (event.type === "output_audio_buffer.stopped" && !ending) $("call-status").textContent = "Your turn";
    if (event.type === "response.done") {
      responseActive = false;
      const tool = event.response?.output?.find(item => item.type === "function_call" && item.name === "save_call_review");
      if (tool && ending && reviewSent) {
        try {
          await queue;
          const review = JSON.parse(tool.arguments);
          call = await api("/api/voice/event", {id: call.id, action: "review", review});
          await finish();
        } catch (error) { await finish(error.message); }
      } else if (ending) { await requestReview(); }
      else if (event.response?.status === "failed") await finish("The voice response failed. Please check the connection and API quota.");
    }
    if (event.type === "error") {
      if (event.error?.code === "response_cancel_not_active") { responseActive = false; await requestReview(); }
      else await finish("The voice service reported a problem. The saved conversation remains available.");
    }
  }

  $("call-form").addEventListener("submit", async event => {
    event.preventDefault();
    if (!ready || active) return;
    showError("");
    if (!navigator.mediaDevices?.getUserMedia || !window.RTCPeerConnection) {
      showError("Calling needs a microphone-capable browser on HTTPS or localhost."); return;
    }
    const applicant = new FormData(event.target).get("applicant");
    const token = ++generation;
    active = true; ending = false; finishing = false; unsaved = false; reviewSent = false; responseActive = false; inputSpeaking = false;
    speechPending = new Set(); speechOrder = new Map(); transcript = []; queue = Promise.resolve(); call = null;
    renderTranscript();
    $("saved-state").textContent = "";
    $("start").disabled = true; $("mute").disabled = true; $("mute").setAttribute("aria-pressed", "false");
    $("mute").textContent = "Mute microphone"; $("end").disabled = false; $("end").textContent = "Cancel call";
    $("call-status").textContent = "Connecting…"; $("timer").textContent = "0:00";
    $("speaker").textContent = "Pakka"; $("spoken").textContent = "Allow your microphone when the browser asks.";
    $("call-for").textContent = `Asking for ${names[applicant]}. You play the recruiter.`;
    screen("conversation"); $("call-title").focus();
    try {
      if (provider === "bolna") { await startBolna(applicant, token); return; }
      const acquired = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true}, video: false});
      if (token !== generation || !active) { acquired.getTracks().forEach(track => track.stop()); return; }
      stream = acquired;
      peer = new RTCPeerConnection();
      const audio = $("remote-audio"); audio.muted = false;
      peer.ontrack = event => {
        audio.srcObject = event.streams[0];
        audio.play().catch(() => { $("play-audio").hidden = false; });
      };
      stream.getTracks().forEach(track => peer.addTrack(track, stream));
      channel = peer.createDataChannel("oai-events");
      channel.onmessage = event => { try { handle(JSON.parse(event.data), token).catch(error => finish(error.message)); } catch { finish("The voice service returned an unreadable message."); } };
      channel.onopen = () => {
        clearTimeout(connectDeadline);
        $("call-status").textContent = "Connected"; $("spoken").textContent = "Pakka will speak first.";
        $("mute").disabled = false; $("end").textContent = "End & review";
        const started = Date.now();
        tick = setInterval(() => { const seconds = Math.floor((Date.now() - started) / 1000); $("timer").textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`; }, 1000);
        deadline = setTimeout(endAndReview, 150000);
        send({type: "response.create"});
      };
      channel.onclose = () => { if (active) finish("The connection closed. Unanswered questions remain open."); };
      peer.onconnectionstatechange = () => { if (peer?.connectionState === "failed") finish("The call connection failed. Your saved words remain available."); };
      requestController = new AbortController();
      connectDeadline = setTimeout(() => finish("The call did not connect in time. Please try again."), 35000);
      const offer = await peer.createOffer();
      await peer.setLocalDescription(offer);
      const result = await api("/api/voice/start", {sdp: offer.sdp, applicant, job: $("job").value, case_id: caseId, worker_invite: workerInvite,
        consent: $("consent").checked, code: $("access-code").value,
        previous: earlier && earlier.job === $("job").value.trim() && earlier.applicant !== applicant ? earlier.id : null}, requestController.signal);
      if (token !== generation || !active) return;
      call = {id: result.id, applicant};
      await peer.setRemoteDescription({type: "answer", sdp: result.sdp});
    } catch (error) {
      if (token !== generation) return;
      const message = error.name === "NotAllowedError" ? "Microphone access was declined. Allow it in your browser settings, then try again."
        : error.name === "NotFoundError" ? "No microphone was found. Connect one and try again." : error.message;
      await finish(message);
    }
  });
  $("mute").addEventListener("click", () => {
    const muted = $("mute").getAttribute("aria-pressed") !== "true";
    stream?.getAudioTracks().forEach(track => { track.enabled = !muted; });
    bolnaCall?.setMuted(muted);
    $("mute").setAttribute("aria-pressed", String(muted));
    $("mute").textContent = muted ? "Unmute microphone" : "Mute microphone";
  });
  $("end").addEventListener("click", endAndReview);
  $("play-audio").addEventListener("click", async () => {
    try { await $("remote-audio").play(); $("play-audio").hidden = true; }
    catch { showError("The browser is blocking audio. Check this site's audio permission."); }
  });
  $("again").addEventListener("click", () => {
    generation++;
    earlier = call;
    document.querySelector(`input[name=applicant][value=${call.applicant === "suraj" ? "suman" : "suraj"}]`).checked = true;
    $("job").value = call.job; $("ad-preview").textContent = call.job;
    $("consent").checked = false;
    $("transcript-section").hidden = true;
    showError(""); screen("setup"); history.replaceState(null, "", location.pathname + (contextHash() ? "#" + contextHash().slice(1) : "")); $("title").focus();
  });
  $("job").addEventListener("input", () => { $("ad-preview").textContent = $("job").value || "Write your job ad below."; });
  $("job").addEventListener("invalid", () => { $("edit-ad").open = true; });
  $("download").addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify({...call,
      note: "Opt-in roleplay. AI interpretation of the recorded transcript; not a fraud verdict or independent employer verification."}, null, 2)], {type: "application/json"}));
    const link = document.createElement("a"); link.href = url; link.download = `pakka-call-${call.applicant}.json`; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  $("download-brief").addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([call.brief.text], {type: "text/plain;charset=utf-8"}));
    const link = document.createElement("a"); link.href = url; link.download = `pakka-brief-${call.applicant}.txt`; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  $("retry-review").addEventListener("click", () => { showError(""); finishBolna(); });
  $("share").addEventListener("click", async () => {
    if (location.hostname === "localhost" || location.hostname === "127.0.0.1") {
      $("share-status").textContent = "This is a local rehearsal. Judges need the hosted HTTPS address to open their own call."; return;
    }
    const invite = $("access-code").value;
    const url = `${location.origin}/call${invite ? "#invite=" + encodeURIComponent(invite) : ""}`;
    try { await navigator.clipboard.writeText(url); $("share-status").textContent = "Invitation copied. Each judge starts a separate call."; }
    catch { $("share-status").textContent = `Copy this invitation: ${url}`; }
  });
  $("recheck").addEventListener("click", () => { showError(""); setupStatus(); });
  window.addEventListener("beforeunload", event => { if (active || ending) { event.preventDefault(); event.returnValue = ""; } });
  window.addEventListener("pagehide", release);
  async function loadCase() {
    if (caseId || workerInvite) {
      try {
        const record = workerInvite ? await api("/api/support/invite?id=" + encodeURIComponent(workerInvite)) : await api("/api/support", {action: "read", id: caseId});
        $("job").value = record.job; $("job").readOnly = true; $("ad-preview").textContent = record.job;
        $("edit-ad").hidden = true; caseReady = true;
      } catch (error) { showError(error.message + " Open the helper desk to unlock this record."); }
    }
    setupStatus();
  }
  loadCase();
  async function openRecord() {
    const id = new URLSearchParams(location.hash.slice(1)).get("record");
    if (!id || active || ending) return;
    try {
      const saved = await api("/api/voice/record?id=" + encodeURIComponent(id));
      earlier = saved.previous ? await api("/api/voice/record?id=" + encodeURIComponent(saved.previous)) : null;
      $("earlier-section").hidden = !earlier;
      showError(""); transcript = saved.transcript; renderTranscript();
      $("saved-state").textContent = "· saved"; renderResult(saved);
    } catch (error) { showError(error.message); }
  }
  window.addEventListener("hashchange", openRecord);
  openRecord();
})();
