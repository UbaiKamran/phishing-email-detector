"use strict";
const $ = id => document.getElementById(id);
const LIMIT = 20000;
function el(tag, text = "", cls = "") {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
async function predict(email) {
  const r = await fetch("/predict", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(email)});
  if (!r.ok) throw new Error("predict " + r.status);
  return r.json();
}
function stamp(node, text, cls) {
  node.hidden = true;
  node.textContent = text;
  node.className = "ink " + cls;
  void node.offsetWidth;                         // restart the animation
  node.hidden = false;
}

/* ---------- sections and theme ---------- */
const VIEWS = ["check", "quiz", "model"];
function route() {
  const view = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "check";
  VIEWS.forEach(v => { $("view-" + v).hidden = v !== view; });
  document.querySelectorAll("nav a").forEach(a =>
    a.hash === "#" + view ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  if (view === "quiz" && !quiz) startQuiz();
}
function theme(dark) {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  $("theme").textContent = dark ? "Light mode" : "Dark mode";
}
$("theme").onclick = () => theme(document.documentElement.dataset.theme !== "dark");

/* ---------- check an email ---------- */
// the model sees placeholders instead of links, numbers and so on; name them in plain words
const TOKENS = {urltoken: "a link", emailtoken: "an email address", numtoken: "a number", moneytoken: "a money sign", exclaimtoken: "an exclamation mark"};
const plain = term => TOKENS[term] || term.replace(/\w+token/g, t => TOKENS[t] ? `(${TOKENS[t].replace(/^an? /, "")})` : t);
const ANSWERS = {
  phishing: ["Phishing", "This looks like phishing", "Don't click, reply or open attachments. If it might be real, contact the sender in a way you already trust."],
  legitimate: ["Looks OK", "This looks legitimate", "Nothing suspicious was found. Still be careful if it asks for money, passwords or something unexpected."],
  careful: ["Careful", "Check before you trust it", "The wording alone doesn't look like phishing, but something else does. See the warning below."],
  unsure: ["Not sure", "Hard to tell", "The wording is too close to call. Ask the sender another way before you click or reply."],
  unknown: ["Not sure", "Not enough to judge", "The model knows none of these words. Paste more of the message, in English."]
};
let extras = {reply_to: "", attachments: []};    // only an .eml file provides these
const past = [];

// strength runs from 0.5 (on the line) to 1; turn it into -1 legitimate ... 0 ... +1 phishing
const lean = d => d.label === "unknown" ? 0 : (d.strength - .5) * 2 * (d.label === "phishing" ? 1 : -1);
function verdictOf(d) {
  const close = Math.abs(lean(d)) < .34;
  if (d.label === "phishing" && !close) return "phishing";
  if (d.checks.some(c => c.level === "warn")) return "careful";
  if (d.label === "unknown") return "unknown";
  return close ? "unsure" : "legitimate";
}
const tone = v => v === "phishing" || v === "legitimate" ? v : "careful";

// words are coloured by the model; a link is marked only when the link check warned about it
function highlight(text, clues, checks) {
  const risky = checks.filter(c => c.about === "link" && c.level === "warn").map(c => c.title);
  const esc = w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const list = clues.filter(c => !/token/.test(c.term)).sort((a, b) => b.term.length - a.term.length);
  const parts = ["((?:https?://|www\\.)[^\\s\\]>]+)", ...list.map(c => "(" + c.term.split(" ").map(esc).join("\\W+") + ")")];
  const out = [];
  let at = 0;
  for (const m of text.matchAll(new RegExp("(?<![\\p{L}\\p{N}])(?:" + parts.join("|") + ")(?![\\p{L}\\p{N}])", "giu"))) {
    const which = m.slice(1).findIndex(g => g !== undefined);
    const cls = which ? (list[which - 1].push > 0 ? "bad" : "good") : risky.some(h => m[0].toLowerCase().includes(h)) ? "bad" : "";
    out.push(text.slice(at, m.index), cls ? el("mark", m[0], cls) : m[0]);
    at = m.index + m[0].length;
  }
  return [...out, text.slice(at)];
}
function clueRows(clues) {
  const head = el("div", "", "clue cols");
  head.append(el("span"), el("div", "Legitimate"), el("div", "Phishing"));
  const max = Math.max(...clues.map(c => Math.abs(c.push)));
  return [head, ...clues.map(c => {
    const bad = c.push > 0, row = el("div", "", "clue"), left = el("div"), right = el("div"), bar = el("i", "", bad ? "bad" : "good");
    bar.style.width = Math.abs(c.push) / max * 100 + "%";
    (bad ? right : left).append(bar);
    row.title = `"${plain(c.term)}" pushed towards ${bad ? "phishing" : "legitimate"} (${Math.abs(c.push).toFixed(2)})`;
    row.append(el("span", plain(c.term)), left, right, el("b", bad ? "towards phishing" : "towards legitimate", "sr"));
    return row;
  })];
}
const GROUPS = {sender: "Sender", link: "Links", attachment: "Attachments"};
const LEVELS = {warn: "Warning", note: "Note", clear: "No issue"};
function checkRows(checks) {
  return Object.entries(GROUPS).flatMap(([about, title]) => {
    const rows = checks.filter(c => c.about === about);
    return rows.length ? [el("h3", title), ...rows.map(c => {
      const row = el("div", "", "finding-row");
      row.append(el("span", LEVELS[c.level], "tag " + c.level), el("b", c.title), el("p", c.detail));
      return row;
    })] : [];
  });
}
function readForm() {
  return {sender: $("sender").value.trim(), subject: $("subject").value.trim(), body: $("body").value.trim(), ...extras};
}
function fillForm(email) {
  $("sender").value = email.sender || "";
  $("subject").value = email.subject || "";
  $("body").value = email.body || "";
  extras = {reply_to: email.reply_to || "", attachments: email.attachments || []};
  const n = extras.attachments.length;
  $("extras").textContent = n ? "Attachments: " + extras.attachments.join(", ") : "";
  $("extras").hidden = !n;
}
function writing() {                             // back to an unchecked letter
  $("body").hidden = $("check").hidden = false;
  $("reading").hidden = $("edit").hidden = $("ink").hidden = $("slip-full").hidden = true;
  $("slip-empty").hidden = false;
  $("slip").className = "slip";
  $("problem").textContent = "";
}
function show(email, d) {
  const verdict = verdictOf(d), [ink, title, advice] = ANSWERS[verdict];
  fillForm(email);
  $("problem").textContent = "";
  $("body").hidden = $("check").hidden = $("slip-empty").hidden = true;
  $("reading").hidden = $("edit").hidden = $("slip-full").hidden = false;
  $("reading").replaceChildren(...highlight(email.body, d.clues, d.checks));
  $("slip").className = "slip " + verdict;
  $("verdict").textContent = title;
  $("advice").textContent = advice;
  $("wording").hidden = d.label === "unknown";
  if (d.clues.length) $("clues").replaceChildren(...clueRows(d.clues));
  $("needle").style.left = Math.min(98, Math.max(2, 50 + lean(d) * 50)) + "%";
  $("scale").setAttribute("aria-label", "The wording leans " + (Math.abs(lean(d)) < .34 ? "neither way clearly" : "towards " + d.label));
  $("checks").replaceChildren(...checkRows(d.checks));
  $("copy").textContent = "Copy report";
  stamp($("ink"), ink, tone(verdict));
  $("verdict").focus({preventScroll: true});
  if (innerWidth <= 880) $("slip").scrollIntoView({block: "start"});
}
function problem(text) { $("problem").textContent = text; }
function listPast() {
  $("past").hidden = !past.length;
  $("past-list").replaceChildren(...past.map(p => {
    const v = verdictOf(p.d), b = el("button"), li = el("li");
    b.type = "button";
    b.append(el("b", ANSWERS[v][0], v + "-t"), el("span", p.email.subject || p.email.body.slice(0, 90)));
    b.onclick = () => show(p.email, p.d);
    li.append(b);
    return li;
  }));
}
$("form").onsubmit = async e => {
  e.preventDefault();
  if ($("check").hidden || $("check").disabled) return;   // Enter pressed on a letter that is already checked
  const email = readForm();
  problem("");
  if (!email.subject && !email.body) { problem("Paste a message first."); return $("body").focus(); }
  if (email.body.length > LIMIT) return problem("This message is too long. Keep only the main part (up to 20,000 characters).");
  $("check").disabled = true;
  $("check").textContent = "Checking…";
  try {
    const d = await predict(email);
    past.unshift({email, d});
    past.length = Math.min(past.length, 8);
    listPast();
    show(email, d);
  } catch { problem("Could not check the email. Make sure the server is running, then try again."); }
  $("check").disabled = false;
  $("check").textContent = "Check email";
};
["sender", "subject"].forEach(id => { $(id).oninput = () => { if ($("check").hidden) writing(); }; });
$("body").oninput = () => problem("");
$("edit").onclick = () => { writing(); $("body").focus(); };
$("clear").onclick = () => { fillForm({}); writing(); $("sender").focus(); };
$("samples").append(...SAMPLES.map(s => {
  const b = el("button", s.name);
  b.type = "button";
  b.onclick = () => { fillForm(s); writing(); $("form").requestSubmit(); };
  return b;
}));
async function openFile(file) {
  if (!file) return;
  if (file.size > 1e7) return problem("That file is over 10 MB. Paste the message instead.");
  try {
    const r = await fetch("/read-eml", {method: "POST", body: file}), email = await r.json();
    if (!r.ok) return problem(email.detail);
    fillForm(email);
    writing();
    if (!email.subject && !email.body) return problem("This email has no text to check.");
    $("form").requestSubmit();
  } catch { problem("Could not open the file. Make sure the server is running, then try again."); }
}
$("open").onclick = () => $("file").click();
$("file").onchange = () => { openFile($("file").files[0]); $("file").value = ""; };
$("form").ondragover = e => { if (e.dataTransfer.types.includes("Files")) { e.preventDefault(); $("form").classList.add("drop"); } };
$("form").ondragleave = e => { if (!$("form").contains(e.relatedTarget)) $("form").classList.remove("drop"); };
$("form").ondrop = e => {
  $("form").classList.remove("drop");
  if (e.dataTransfer.files.length) { e.preventDefault(); openFile(e.dataTransfer.files[0]); }
};
$("copy").onclick = async () => {
  const lines = ["Phishing Email Security System", "Subject: " + ($("subject").value || "(none)"), "Result: " + $("verdict").textContent, $("advice").textContent];
  document.querySelectorAll("#checks .finding-row").forEach(r => lines.push([...r.children].map((c, i) => c.textContent + (i < 2 ? ": " : "")).join("")));
  lines.push("This tool can be wrong. Check with the sender if you are unsure.");
  try { await navigator.clipboard.writeText(lines.join("\n")); $("copy").textContent = "Copied"; }
  catch { $("copy").textContent = "Copying is blocked by the browser"; }
};

/* ---------- spot the phish ---------- */
let quiz = null;
function startQuiz() {
  const cards = [...QUIZ];
  for (let i = cards.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [cards[i], cards[j]] = [cards[j], cards[i]]; }
  quiz = {cards, at: 0, you: 0, model: 0, judged: 0};
  dealCard();
}
function scores() { $("you").textContent = quiz.you; $("them").textContent = quiz.model; }
function dealCard() {
  const c = quiz.cards[quiz.at];
  $("progress").textContent = `Email ${quiz.at + 1} of ${quiz.cards.length}`;
  $("q-sender").textContent = c.sender;
  $("q-subject").textContent = c.subject;
  $("q-body").textContent = c.body;
  $("card").hidden = $("guess").hidden = false;
  $("q-ink").hidden = $("reveal").hidden = true;
  scores();
}
document.querySelectorAll("[data-guess]").forEach(b => b.onclick = async () => {
  const c = quiz.cards[quiz.at], truth = c.phish ? "phishing" : "legitimate", right = b.dataset.guess === truth;
  document.querySelectorAll("[data-guess]").forEach(x => { x.disabled = true; });
  let model = null;
  try { model = (await predict({sender: c.sender, subject: c.subject, body: c.body})).label; } catch { /* shown below */ }
  document.querySelectorAll("[data-guess]").forEach(x => { x.disabled = false; });
  quiz.you += right;
  if (model) { quiz.judged++; quiz.model += model === truth; }
  scores();
  stamp($("q-ink"), truth, truth);
  $("guess").hidden = true;
  $("reveal").hidden = false;
  $("q-result").textContent = right ? "You got it" : `No, this one is ${truth}`;
  $("q-tell").textContent = c.tell;
  $("q-model").textContent = model ? `The model said ${model}. ${model === truth ? "It was right." : "It was wrong."}` : "The model could not be reached for this one.";
  $("next").textContent = quiz.at + 1 < quiz.cards.length ? "Next email" : "See the score";
  $("q-result").focus({preventScroll: true});
  $("reveal").scrollIntoView({block: "nearest"});
});
$("next").onclick = () => {
  if (quiz.at >= quiz.cards.length) return startQuiz();
  quiz.at++;
  if (quiz.at < quiz.cards.length) { dealCard(); return $("card").scrollIntoView({block: "nearest"}); }
  const n = quiz.cards.length;
  $("card").hidden = true;
  $("progress").textContent = "Finished";
  $("q-result").textContent = quiz.you > quiz.model ? "You beat the model" : quiz.you === quiz.model ? "You tied with the model" : "The model won this time";
  $("q-tell").textContent = `You got ${quiz.you} of ${n}. The model got ${quiz.model} of ${quiz.judged}.`;
  $("q-model").textContent = "It reads only the wording. You can also ask what the sender wants and whether the address fits.";
  $("next").textContent = "Play again";
  $("q-result").focus({preventScroll: true});
};

theme(matchMedia("(prefers-color-scheme: dark)").matches);
window.onhashchange = route;
route();
