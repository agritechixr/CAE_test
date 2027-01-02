// The browser part of tools/sitecheck.py: drives headless Chrome and prints one JSON line per check.
//   node sitecheck_browser.mjs live BASE WORKDIR   menus and pages as a visitor; never types, never logs in
//   node sitecheck_browser.mjs copy BASE WORKDIR   sign-up, login, a test, admin pages; only on the private copy
// Chrome's own "HeadlessChrome" name keeps these visits out of the site's statistics.
import fs from "node:fs";
import { spawn } from "node:child_process";

const [mode, BASE, DIR] = process.argv.slice(2);
if (mode === "copy" && !/^http:\/\/localhost:13\d{3}$/.test(BASE)) throw new Error("copy mode only runs on the private copy");
const PORT = mode === "live" ? 9441 : 9442;
const CHROME = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${DIR}/chrome-${mode}`,
  "--no-first-run", "--disable-extensions", "about:blank"], { stdio: "ignore" });
process.on("exit", () => chrome.kill());
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const say = (o) => fs.writeSync(1, JSON.stringify(o) + "\n");
const report = (area, name, ok, detail = "") => { say({ area, name, ok: !!ok, detail: String(detail).slice(0, 300) }); return !!ok; };

let target;
for (let i = 0; i < 80 && !target; i++) {
  try { target = (await (await fetch(`http://127.0.0.1:${PORT}/json`)).json()).find((t) => t.type === "page"); } catch { /* starting */ }
  if (!target) await wait(250);
}
if (!target) { report("browser", "Chrome starts", false); process.exit(1); }
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => { ws.onopen = r; });
let id = 0, faults = [];
const pending = {};
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id) { pending[m.id]?.(m.result ?? {}); delete pending[m.id]; return; }
  if (m.method === "Runtime.exceptionThrown") {
    const x = m.params.exceptionDetails;
    faults.push("script error: " + (x.exception?.description ?? x.text).split("\n")[0]);
  }
  if (m.method === "Network.responseReceived") {
    const { status, url } = m.params.response;
    // 401 is the normal answer to "who is logged in?" for a visitor.
    if (status >= 400 && status !== 401 && url.startsWith(BASE)) faults.push(`${status} ${url.slice(BASE.length)}`);
  }
  if (m.method === "Page.javascriptDialogOpening") cdp("Page.handleJavaScriptDialog", { accept: true });
};
const cdp = (method, params = {}) => new Promise((r) => { pending[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
const js = async (expression) => (await cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true,
  userGesture: true })).result?.value;  // as a real click: full screen needs one
const until = async (expression, seconds = 15) => {
  for (const end = Date.now() + seconds * 1000; Date.now() < end;) { if (await js(expression)) return true; await wait(120); }
  return false;
};
const q = JSON.stringify;
const size = (w) => cdp("Emulation.setDeviceMetricsOverride", { width: w, height: 850, deviceScaleFactor: 1, mobile: w < 600 });
const text = (sel = "main") => js(`(document.querySelector(${q(sel)}) ?? document.body).innerText.replace(/\\s+/g,' ').slice(0,250)`);
const fill = (sel, v) => js(`(()=>{const i=document.querySelector(${q(sel)});if(!i)return false;
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(i,${q(v)});i.dispatchEvent(new Event('input',{bubbles:true}));return true})()`);
const press = (label, within = "body") => js(`(()=>{const b=[...document.querySelectorAll(${q(within + " button, " + within + " a")})]
  .find(b=>b.innerText.trim().startsWith(${q(label)})&&!b.disabled&&b.offsetParent);if(!b)return false;b.click();return true})()`);
const settled = "document.readyState==='complete'&&!!document.querySelector('h1')&&!document.querySelector('.skeleton')&&!/^Loading/.test(document.querySelector('main')?.innerText??'')";

const links = new Set();
/** A picture of the screen in the check's folder, to look at (shots/NAME.png). */
async function shot(name) {
  const r = await cdp("Page.captureScreenshot", { format: "png" });
  if (!r.data) return;
  const dir = process.env.SITECHECK_SHOTS || `${DIR}/shots`;  // the work folder is removed at the end
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(`${dir}/${name}.png`, Buffer.from(r.data, "base64"));
}
/** What is wrong with the page on screen now (empty: nothing). */
async function trouble() {
  const seen = await js(`(()=>{const out=[];const t=document.body.innerText;
    if(!document.querySelector('h1'))out.push('no heading');
    if(/Application error|Internal Server Error|This page could not be found/i.test(t))out.push('error page');
    for(const e of document.querySelectorAll('p.error,[role=alert]'))if(e.offsetParent&&e.innerText.trim()&&e.id!=='__next-route-announcer__')out.push('shows: '+e.innerText.trim());
    const over=document.documentElement.scrollWidth-innerWidth;if(over>4)out.push('wider than the screen by '+over+'px');
    const img=[...document.images].filter(i=>i.complete&&!i.naturalWidth&&i.src&&i.offsetParent).length;if(img)out.push(img+' broken picture(s)');
    return out})()`) ?? ["the page did not answer"];
  for (const h of (await js("[...document.querySelectorAll('a[href]')].map(a=>a.href)")) ?? []) links.add(h);
  const out = [...new Set([...seen, ...faults])];
  faults = [];
  return out;
}
async function visit(area, path, name = path, empty = null) {  // empty: this page's normal message when it has nothing to show
  faults = [];
  await cdp("Page.navigate", { url: BASE + path });
  await wait(150);
  const nothing = `document.querySelector('main')?.innerText.includes(${q(empty)})`;
  const ready = await until(empty ? `(${settled})||${nothing}` : settled);
  await wait(350);
  let bad = await trouble();
  if (empty && await js(nothing)) bad = bad.filter((b) => b !== "no heading");
  if (!ready) bad.unshift("did not finish loading");
  return report(area, name, !bad.length, bad.join("; "));
}
const LINKS = "#sidebar a.side-link, #sidebar a.side-signup";
/** Click every link of the site menu, as a person would, and check the page it opens. */
async function clickMenu(area, phone) {
  const items = await js(`[...document.querySelectorAll(${q(LINKS)})].map(a=>[a.getAttribute('href'),a.innerText.trim()||a.title])`);
  report(area, "menu has links", items?.length > 10, `${items?.length} links`);
  for (const [href, label] of items ?? []) {
    faults = [];
    if (phone) {
      await js("document.querySelector('.topbar button[aria-controls=sidebar]').click()");
      if (!(await until("document.querySelector('#sidebar').classList.contains('open')", 4))) { report(area, label, false, "the menu did not open"); continue; }
    }
    await js(`document.querySelector('#sidebar a[href=${q(href)}]').click()`);
    const there = await until(`location.pathname===${q(href)}&&${settled}`);
    await wait(300);
    const bad = await trouble();
    if (!there) bad.unshift(`did not open (stayed on ${await js("location.pathname")})`);
    if (phone && await js("document.querySelector('#sidebar').classList.contains('open')")) bad.push("the menu stayed open");
    report(area, `${label} (${href})`, !bad.length, bad.join("; "));
  }
}
/** The login code: on screen for students of the copy; the owner's is only in the copy's own log. */
const otp = async () => await js("document.querySelector('.auth-card')?.innerText.match(/OTP is (\\d{6})/)?.[1]")
  ?? fs.readFileSync(`${DIR}/api.log`, "utf8").split("\n").filter((l) => l.includes("OTP")).join("\n").match(/\b\d{6}\b/g)?.at(-1);
async function enterCode(code) { await fill("input[autocomplete=one-time-code]", code); await wait(150); await press("Verify", ".auth-card"); }
async function login(who, area) {
  await cdp("Page.navigate", { url: BASE + "/login" });
  await until("!!document.querySelector('input[autocomplete=username]')");
  await wait(700);
  await fill("input[autocomplete=username]", who);
  await wait(100);
  await press("Send OTP", ".auth-card");
  if (!report(area, "asks for the code", await until("!!document.querySelector('input[autocomplete=one-time-code]')"), await text(".auth-card"))) return false;
  return true;
}
async function logout(area) {
  await js("document.querySelector('#sidebar .side-account button[title=\"Log out\"]')?.click()");
  report(area, "log out returns to Home", await until("location.pathname==='/'&&!!document.querySelector('#sidebar a[href=\"/login\"]')"), await js("location.pathname"));
  await cdp("Page.navigate", { url: BASE + "/student" });
  report(area, "dashboard is closed after log out", await until("location.pathname==='/login'"), await js("location.pathname"));
}

for (const d of ["Page", "Runtime", "Network"]) await cdp(d + ".enable");
await cdp("Page.addScriptToEvaluateOnNewDocument", { source: "try{localStorage.setItem('agri:welcomed','1')}catch{}" });
await size(1280);

if (mode === "live") {
  await visit("Live menu (computer)", "/", "Home opens");
  await clickMenu("Live menu (computer)", false);
  await size(390);
  await visit("Live menu (phone)", "/", "Home opens");
  await clickMenu("Live menu (phone)", true);
  await size(1280);
  await visit("Live pages", "/login", "Login page");
  report("Live pages", "login form shows", await js("!!document.querySelector('input[autocomplete=username]')"));
  for (const p of ["/student", "/admin"]) {
    await cdp("Page.navigate", { url: BASE + p });
    report("Live pages", `${p} asks a visitor to log in`, await until("location.pathname==='/login'"), await js("location.pathname"));
  }
  await visit("Live pages", "/", "Home for search");
  await js("document.querySelector('.side-search-row').click()");
  report("Live pages", "search box opens", await until("!!document.querySelector('[role=dialog] input, .search-box input, input[type=search]')", 5));
} else {
  const S = "Student login", T = "Taking a test", P = "Student pages", A = "Admin pages";
  await visit(S, "/signup", "sign-up page");
  await fill("input[autocomplete=name]", "Asha Check"); await fill("input[type=email]", "asha.check@example.com");
  await fill("input[type=tel]", "9876500001"); await fill("input[type=password]", "secret123");
  const goals = await js("[...document.querySelectorAll('.auth-card select option')].map(o=>o.innerText.trim()).join(', ')");
  report(S, "sign-up asks what the student prepares for (optional)", goals === "Choose…, GATE, ICAR, State PCS, PSU, Others", goals);
  await js(`(()=>{const s=document.querySelector('.auth-card select');if(!s)return;
    Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,'PSU');s.dispatchEvent(new Event('change',{bubbles:true}))})()`);
  await wait(150); await press("Sign up", ".auth-card");
  report(S, "sign up sends a code", await until("!!document.querySelector('input[autocomplete=one-time-code]')"), await text(".auth-card"));
  await enterCode(await otp());
  report(S, "sign up logs in", await until("location.pathname==='/student'"), await text(".auth-card"));
  const goal = await js("fetch('/api/v1/me').then(r=>r.json()).then(u=>u.preparing)");
  report(S, "the choice is saved", goal === "PSU", goal);
  await until(settled); await logout(S);

  if (await login("asha.check@example.com", S)) {
    const code = await otp();
    await enterCode(code === "111111" ? "222222" : "111111");
    report(S, "wrong code is refused", await until("!!document.querySelector('.auth-card .error')") && await js("location.pathname==='/login'"));
    await enterCode(code);
    report(S, "email login works", await until("location.pathname==='/student'"), await text(".auth-card"));
  }
  await until(settled); await logout(S);
  if (await login("9876500001", S)) { await enterCode(await otp()); report(S, "mobile number login works", await until("location.pathname==='/student'"), await text(".auth-card")); }
  await cdp("Page.reload"); await wait(500);
  report(S, "still logged in after a refresh", await until("location.pathname==='/student'&&!!document.querySelector('#sidebar button[title=\"Log out\"]')"));

  const slug = process.env.CHECK_SLUG;
  await visit(T, `/student/tests/${slug}`, "instructions page");
  await js("document.querySelector('label.check input').click()"); await wait(150);
  await press("Start the test");
  report(T, "the test starts", await until("location.pathname.startsWith('/student/test/')&&document.querySelectorAll('button.pq').length===3"), await text());
  const pick = (n) => js(`document.querySelectorAll('button.pq')[${n}].click()`);
  await pick(0); await wait(300);
  await js("(()=>{const o=[...document.querySelectorAll('input[type=radio]')];o[0].click()})()"); await wait(300);
  await press("Save & next"); await wait(500);
  report(T, "next question opens", await js("document.querySelectorAll('button.pq')[1].classList.contains('current')"));
  await cdp("Page.reload"); await wait(800); await until("document.querySelectorAll('button.pq').length===3");
  await press("Back to the test"); await wait(400);  // a refresh leaves full screen, and the page asks for it again
  await pick(0); await wait(400);
  report(T, "the answer is kept after a refresh", await until("!!document.querySelector('input[type=radio]:checked')", 5));
  // Left without submitting: the next page offers to resume it, and the exam's page shows it at the top.
  const testPage = await js("location.pathname");
  await cdp("Page.navigate", { url: BASE + "/mock-tests/GATE_AG" });
  const popup = await until("/You have a test to finish/.test(document.querySelector('.resume-prompt')?.innerText??'')", 10);
  report(T, "a test left unfinished is offered in a popup", popup, await text(".resume-prompt"));
  await shot("resume-popup");
  await press("Later", ".resume-prompt"); await wait(300);
  report(T, "Later closes the popup", await js("!document.querySelector('.resume-prompt')"));
  const box = await until("/Continue your test/.test(document.querySelector('.unfinished-banner')?.innerText??'')&&/Site check test/.test(document.querySelector('.unfinished-banner').innerText)", 10);
  report(T, "the exam's page shows the unfinished test at the top", box, await text(".unfinished-banner"));
  await shot("exam-page-box");
  await cdp("Page.reload"); await until(settled); await wait(800);
  report(T, "the popup does not come back after Later", await js("!document.querySelector('.resume-prompt')"));
  await press("Resume", ".unfinished-banner");
  report(T, "Resume opens the test again", await until(`location.pathname===${q(testPage)}&&document.querySelectorAll('button.pq').length===3`), await js("location.pathname"));
  await press("Back to the test"); await wait(400);
  const note = ".report-comment textarea";
  const wrote = () => js(`document.querySelector(${q(note)})?.value`);
  const openReport = async (label) => { await press(label, ".report-q"); return until(`!!document.querySelector(${q(note)})`, 5); };
  await openReport("⚑ Report a problem");
  await js(`(()=>{const i=document.querySelector(${q(note)});if(!i)return;
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(i,'First question note');i.dispatchEvent(new Event('input',{bubbles:true}))})()`);
  await wait(150); await press("Send report", ".modal");
  report(T, "a question can be reported", await until(`!document.querySelector(${q(note)})&&!!document.querySelector('.report-state')`, 8));
  await pick(1); await wait(300);
  const opened = await openReport("⚑ Report a problem"), second = await wrote();
  report(T, "the report box is empty for the next question", opened && second === "", second);
  await press("Cancel", ".modal"); await wait(150);
  await pick(0); await wait(300); await openReport("Edit report");
  const first = await wrote();
  report(T, "Edit report shows that question's own text", first === "First question note", first);
  await press("Cancel", ".modal"); await wait(150);
  await press("Submit test"); await wait(400); await press("Yes, submit");
  report(T, "submit opens the result", await until(`location.pathname.startsWith('/student/results/')&&${settled}`), await js("location.pathname"));
  const bad = await trouble();
  report(T, "result page", !bad.length, bad.join("; "));
  report(T, "marks are right (1 out of 3)", await js("/\\b1(\\.0+)?\\s*(\\/|out of|of)\\s*3\\b/.test(document.body.innerText.replace(/\\s+/g,' '))"), await text());

  const pack = await js("fetch('/api/v1/series').then(r=>r.json()).then(l=>l.find(s=>s.title==='Site check pack')?.slug)");
  await visit(P, `/series/${pack}`, "Exam pack page");
  report(P, "a student who has the pack is not asked to pay", await until("/There is nothing to pay/.test(document.body.innerText)", 8)
    && await js("!document.querySelector('.upi-pay,.buy-box .price,.buy-box button')"), await text());

  for (const p of [`/series/${pack}`, "/series", "/mock-tests/GATE_AG", "/student", "/student/purchases"]) {
    await visit(P, p, `${p} for a student with free access`); await wait(300);
    const date = await js("document.body.innerText.match(/[^\\n]*(valid until|active until|days left)[^\\n]*/i)?.[0]??null");
    report(P, `no end date of the free access on ${p}`, !date, date);
  }

  for (const p of ["/student", "/student/tests", "/student/tests?status=free", "/student/exams", "/student/performance", "/student/saved", "/student/profile", "/student/purchases"]) await visit(P, p);
  await cdp("Page.navigate", { url: BASE + "/admin" });
  report(P, "a student cannot open Admin", await until("location.pathname==='/student'"), await js("location.pathname"));
  await visit(P, "/student"); await clickMenu("Menu when logged in", false);
  await size(390); for (const p of ["/student", "/student/tests", "/student/performance", "/student/profile"]) await visit(P, p, p + " on a phone"); await size(1280);
  await visit(P, "/student"); await logout(S);

  if (await login("admin.check@example.com", A)) {
    await enterCode(await otp());
    report(A, "admin login works", await until("location.pathname==='/student'||location.pathname==='/admin'"));
    await visit(A, "/admin");
    const tabs = await js("[...document.querySelectorAll('nav.tabs[aria-label=\"Admin sections\"] a')].map(a=>[a.getAttribute('href'),a.innerText.trim()])");
    report(A, "admin menu has links", tabs?.length > 10, `${tabs?.length} links`);
    for (const [href, label] of tabs ?? []) await visit(A, href, `${label} (${href})`, href === "/admin/daily-post" ? "No quiz questions today" : null);
    for (const [href, label] of [["/admin/overview", "Overview"], ["/admin", "Accounts"]]) {
      await visit(A, href);
      report(A, `${label} has its button in the second row`, await until(`document.querySelector('nav.tabs.sub a.active')?.innerText.trim()===${q(label)}`));
    }
    await visit(A, "/admin/reports", "Reports page");
    report(A, "the student's report is waiting", await until("document.querySelectorAll('.report-card.open').length===1", 8));
    await press("Mark fixed", ".report-card");
    report(A, "a fixed report leaves the list", await until("!document.querySelector('.report-card')&&/moved to Reviewed/.test(document.body.innerText)", 8), await text());
    await press("Reviewed", ".filters");
    report(A, "a fixed report is kept in Reviewed", await until("document.querySelectorAll('.report-card.fixed').length===1", 8), await text());
    await visit(A, "/student"); await logout(A);
  }
}
say({ links: [...links] });
chrome.kill();
process.exit(0);
