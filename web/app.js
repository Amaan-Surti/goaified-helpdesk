// The page only records, plays and shows. Every check happens on the server.

const $ = (id) => document.getElementById(id);
const QUIET_MS = 1600;        // stop recording after this much silence
const LONGEST_MS = 25000;
const LOUD = 0.02;            // sound level that counts as speech

let busy = false;
let recorder = null;
const player = new Audio();

function make(tag, className, ...content) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  el.append(...content);      // strings go in as text, so an answer can never become HTML
  return el;
}

function add(el) {
  $("talk").append(el);
  $("talk").scrollTop = $("talk").scrollHeight;
  return el;
}

/** Turn [1] into a source mark and [phone hidden] into a black label. */
function withMarks(text) {
  return text.split(/(\[\d+\]|\[[\w ]+ hidden\])/).filter(Boolean).map((part) => {
    if (/^\[\d+\]$/.test(part)) return make("mark", "", part.slice(1, -1));
    if (/ hidden\]$/.test(part)) return make("span", "redacted", part.slice(1, -1));
    return part;
  });
}

function setBusy(on, status = "") {
  busy = on;
  for (const el of [$("text"), $("send"), $("person"), ...$("tries").children]) el.disabled = on;
  $("mic").disabled = on && !recorder;
  $("status").textContent = status;
}

async function call(path, options) {
  let res;
  try {
    res = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the server. Check that it is still running.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Something went wrong. Please try again.");
  return data;
}

const asJson = (body) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

// ---------- showing an answer ----------

function showSteps(reply) {
  const steps = [];
  if (reply.heard) steps.push(["Speech turned into text", `"${reply.heard}"`]);
  const how = reply.checked_by === "pattern" ? "Caught by a fixed pattern, before any AI model saw it." : "Judged by a separate, small model call.";
  const why = { injection: "Blocked: prompt injection", off_topic: "Refused: not about HR or IT", too_long: "Refused: too long", unclear: "Refused: could not be checked" };
  if (reply.blocked) steps.push([why[reply.blocked], how, "stop"]);
  else {
    steps.push(["Question check passed", "No injection found, and it is about HR or IT."]);
    for (const t of reply.tools) {
      const place = t.name === "search_policies" ? "Policy search (pgvector)" : "MCP tool, as the signed-in person";
      steps.push([place, make("code", "", `${t.name}(${Object.entries(t.input).map(([k, v]) => `${k}: ${JSON.stringify(v)}`).join(", ")})`)]);
      if (t.refused) steps.push(["Refused by the database", "The signed-in person may not see that record.", "stop"]);
    }
    steps.push([reply.rewritten ? "Answer check: sent back once" : "Answer check passed",
                "Figures and sources compared with what the tools returned. Personal details hidden."]);
  }
  $("steps").replaceChildren(...steps.map(([title, detail, kind]) => make("li", kind || "", make("strong", "", title), make("span", "", detail))));
  $("nosteps").hidden = true;
}

function play(audio) {
  player.src = `data:audio/wav;base64,${audio}`;
  player.play().catch(() => { $("status").textContent = "The browser blocked the sound. Press Play again on the answer."; });
}

function showReply(reply) {
  const el = make("div", `msg bot${reply.blocked ? " blocked" : ""}`, ...withMarks(reply.answer));
  if (reply.sources.length) {
    const box = make("details", "", make("summary", "", reply.sources.length === 1 ? "1 source" : `${reply.sources.length} sources`));
    for (const s of reply.sources) box.append(make("p", "", make("mark", "", String(s.number)), ` ${s.document}, "${s.section}": ${s.text}`));
    el.append(box);
  }
  if (reply.audio) {
    const again = make("button", "again", "Play again");
    again.type = "button";
    again.onclick = () => play(reply.audio);
    el.append(make("div", "", again));
    play(reply.audio);
  }
  add(el);
  showSteps(reply);
}

// ---------- asking ----------

async function ask(text) {
  if (busy) return;
  player.pause();
  add(make("div", "msg me", text));
  await waitFor(call("/api/ask", asJson({ text })));
}

async function waitFor(request, onReply = () => {}) {
  setBusy(true);
  const wait = add(make("div", "msg bot wait", "Looking it up…"));
  try {
    const reply = await request;
    wait.remove();
    onReply(reply);
    showReply(reply);
    setBusy(false);
  } catch (e) {
    wait.remove();
    setBusy(false, e.message);
  }
  $("text").focus();
}

function sendRecording(blob) {
  const body = new FormData();
  body.append("audio", blob, "question.webm");
  waitFor(call("/api/voice", { method: "POST", body }),
          (reply) => add(make("div", "msg me", make("small", "", "Spoken"), reply.heard)));
}

// ---------- the microphone ----------

async function record() {
  player.pause();
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    $("status").textContent = "The microphone is not available. Allow it in the address bar, or type your question.";
    return;
  }
  const chunks = [];
  recorder = new MediaRecorder(stream);
  const sound = new AudioContext();
  const meter = sound.createAnalyser();
  sound.createMediaStreamSource(stream).connect(meter);
  const wave = new Float32Array(meter.fftSize);
  const began = Date.now();
  let spoke = false, lastLoud = began;

  const watch = setInterval(() => {
    meter.getFloatTimeDomainData(wave);
    const level = Math.sqrt(wave.reduce((sum, x) => sum + x * x, 0) / wave.length);
    $("mic").style.setProperty("--loud", Math.min(1, level * 8));
    if (level > LOUD) { spoke = true; lastLoud = Date.now(); }
    if ((spoke && Date.now() - lastLoud > QUIET_MS) || Date.now() - began > LONGEST_MS) stop();
  }, 80);

  recorder.ondataavailable = (e) => chunks.push(e.data);
  recorder.onstop = () => {
    clearInterval(watch);
    stream.getTracks().forEach((t) => t.stop());
    sound.close();
    const type = recorder.mimeType;
    recorder = null;
    $("mic").classList.remove("on");
    $("mic").setAttribute("aria-label", "Speak your question");
    sendRecording(new Blob(chunks, { type }));
  };
  recorder.start();
  $("mic").classList.add("on");
  $("mic").setAttribute("aria-label", "Stop and send");
  setBusy(true, "Listening. Stop talking, or press the button again, to send.");
}

function stop() {
  if (recorder && recorder.state === "recording") recorder.stop();
}

// ---------- the page ----------

async function signIn(id) {
  player.pause();
  try {
    const person = await call("/api/signin", asJson({ employee_id: id }));
    $("talk").replaceChildren();
    $("steps").replaceChildren();
    $("nosteps").hidden = false;
    add(make("div", "msg bot", `Hello ${person.name.split(" ")[0]}. Ask me about company policies, your leave, your equipment or your tickets. You can type, or press the microphone and speak.`));
    $("status").textContent = "";
  } catch (e) {
    $("status").textContent = e.message;
  }
}

$("mic").onclick = () => (recorder ? stop() : busy || record());
$("form").onsubmit = (e) => {
  e.preventDefault();
  const text = $("text").value.trim();
  if (!text || busy) return;
  $("text").value = "";
  ask(text);
};
$("tries").onclick = (e) => { if (e.target.tagName === "BUTTON") ask(e.target.textContent); };
$("person").onchange = () => signIn($("person").value);

call("/api/people").then((people) => {
  $("person").append(...people.map((p) => {
    const option = make("option", "", `${p.name}, ${p.role} (${p.id})`);
    option.value = p.id;
    return option;
  }));
  signIn(people[0].id);
}).catch((e) => { $("status").textContent = e.message; });
