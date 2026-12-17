"use strict";
// All data from the server is written with textContent / createElement,
// never innerHTML, so odd app names cannot inject markup.

const CAT_COLORS = {
  Coding: "#7bd88f", Study: "#6cc6ff", Entertainment: "#ff6a2b",
  Social: "#ff5fa2", AI: "#ffd23f", Other: "#8c8273",
};
const state = { date: null, data: null, lastRoast: "", view: "day" };

const $ = (id) => document.getElementById(id);
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }

function fmtDur(sec) {
  const s = Math.round(sec);
  if (s < 60) return s + "s";
  const m = Math.floor(s / 60);
  if (m < 60) return m + "m";
  return Math.floor(m / 60) + "h " + String(m % 60).padStart(2, "0") + "m";
}
function hourLabel(h) { return ((h % 12) || 12) + " " + (h < 12 ? "AM" : "PM"); }

async function getJSON(url) {
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error("request failed");
  return r.json();
}
async function postJSON(url, body) {
  const r = await fetch(url, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error("request failed");
  return r.json();
}

// ---------- rendering ----------
function dayName(d) {
  const t = new Date(d.date + "T00:00:00");
  const nice = t.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
  if (d.is_today) return "Today, " + nice;
  const y = new Date(); y.setHours(0, 0, 0, 0); y.setDate(y.getDate() - 1);
  return t.getTime() === y.getTime() ? "Yesterday, " + nice : nice;
}

function renderBig(sec) {
  const box = $("total");
  clear(box);
  const s = Math.round(sec), m = Math.floor(s / 60);
  if (m < 60) { box.append(String(m), el("small", "", "m")); return; }
  box.append(String(Math.floor(m / 60)), el("small", "", "h"),
             String(m % 60).padStart(2, "0"), el("small", "", "m"));
}

function renderGauge(c) {
  $("score").textContent = c.score + "%";
  $("stage").textContent = c.stage;
  $("gauge").setAttribute("aria-valuenow", String(c.score));
  $("gauge").setAttribute("aria-valuetext", c.score + "%, " + c.stage);
  $("gauge-mask").style.width = (100 - c.score) + "%";
  $("gauge-pin").style.left = "calc(" + c.score + "% - 2px)";
  [...$("stages").children].forEach((li) => li.classList.toggle("on", li.textContent === c.stage));
}

function renderCallouts(listEl, items) {
  clear(listEl);
  items.forEach((c, i) => {
    const li = el("li");
    li.append(el("span", "n", String(i + 1)), el("span", "", c.text),
              el("span", "when", c.label ? " (" + c.label + ")" : ""));
    listEl.append(li);
  });
}

function renderHours(d) {
  const box = $("hours");
  clear(box);
  const max = Math.max(60, ...d.hours.map((h) => h.total));
  const pins = {};
  d.hour_captions.forEach((c, i) => { pins[c.hour] = i + 1; });
  d.hours.forEach((h, i) => {
    const col = el("div", "hcol");
    const mins = Math.round(h.total / 60);
    col.setAttribute("role", "img");
    col.setAttribute("aria-label", hourLabel(i) + ": " + mins + " minutes");
    col.title = hourLabel(i) + ": " + mins + "m";
    const bar = el("div", "hbar");
    bar.style.height = (h.total / max * 100) + "%";
    d.categories.forEach((cat) => {
      const v = h.cats[cat] || 0;
      if (v <= 0) return;
      const seg = el("div", "hseg");
      seg.style.height = (v / h.total * 100) + "%";
      seg.style.background = CAT_COLORS[cat];
      bar.append(seg);
    });
    col.append(bar);
    if (pins[i]) col.append(el("span", "pin", String(pins[i])));
    box.append(col);
  });
  const axis = $("hour-axis");
  clear(axis);
  for (let h = 0; h < 24; h++) {
    axis.append(el("span", "", h % 6 === 0 ? ["12a", "6a", "12p", "6p"][h / 6] : ""));
  }
  const legend = $("legend");
  clear(legend);
  d.categories.forEach((cat) => {
    const li = el("li");
    const dot = el("span", "dot");
    dot.style.background = CAT_COLORS[cat];
    li.append(dot, cat + " " + fmtDur(d.category_seconds[cat] || 0));
    legend.append(li);
  });
  renderCallouts($("hour-callouts"), d.hour_captions);
}

const SVGNS = "http://www.w3.org/2000/svg";
function svg(tag, attrs, text) {
  const e = document.createElementNS(SVGNS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  return e;
}

function renderLine(d) {
  const box = $("line");
  clear(box);
  const W = 640, H = 230, L = 34, R = 12, T = 26, B = 24;
  const x = (h) => L + (h + 0.5) / 24 * (W - L - R);
  const y = (s) => T + (100 - s) / 100 * (H - T - B);
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Cooked level through the day" });
  [[25, "Locked in"], [50, "Toasted"], [75, "Cooked"]].forEach(([v, name]) => {
    root.append(svg("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "#3a322b", "stroke-dasharray": "4 4" }));
    root.append(svg("text", { x: L + 4, y: y(v) - 3 }, name + " " + v + "%"));
  });
  [0, 6, 12, 18, 23].forEach((h) => {
    root.append(svg("text", { x: x(h), y: H - 6, "text-anchor": "middle" }, hourLabel(h).replace(" ", "").toLowerCase()));
  });
  if (d.line.length < 2) {
    root.append(svg("text", { x: W / 2, y: H / 2, "text-anchor": "middle" }, "Not enough hours of data yet"));
    box.append(root);
    renderCallouts($("line-callouts"), []);
    return;
  }
  const pts = d.line.map((p) => x(p.hour) + "," + y(p.score)).join(" ");
  root.append(svg("polyline", { points: pts, fill: "none", stroke: "#ff6a2b", "stroke-width": 4,
    "stroke-linejoin": "round", "stroke-linecap": "round" }));
  d.line.forEach((p) => {
    const c = svg("circle", { cx: x(p.hour), cy: y(p.score), r: 4, class: "pt" });
    c.append(svg("title", {}, hourLabel(p.hour) + ": " + p.score + "%"));
    root.append(c);
  });
  d.line_captions.forEach((c, i) => {
    const p = d.line.find((q) => q.hour === c.hour);
    if (!p) return;
    const px = Math.min(Math.max(x(c.hour), L + 12), W - R - 12);
    const py = Math.max(y(p.score) - 16, 12);
    root.append(svg("circle", { cx: px, cy: py, r: 10, class: "pinbg" }));
    root.append(svg("text", { x: px, y: py + 4, class: "pinn" }, String(i + 1)));
  });
  box.append(root);
  renderCallouts($("line-callouts"), d.line_captions);
}

function renderApps(d) {
  const list = $("apps");
  clear(list);
  const top = Math.max(1, ...d.apps.map((a) => a.seconds));
  d.apps.slice(0, 12).forEach((a) => {
    const li = el("li", "app-row");
    const name = el("span", "app-name", a.name);
    name.append(el("span", "app-cat", a.category));
    const bar = el("div", "app-bar");
    const fill = el("span");
    fill.style.width = (a.seconds / top * 100) + "%";
    fill.style.background = CAT_COLORS[a.category];
    bar.append(fill);
    li.append(name, el("span", "app-time", fmtDur(a.seconds)), bar, el("span", "app-roast", a.roast));
    list.append(li);
  });
  if (d.apps.length > 12) list.append(el("li", "more", "+ " + (d.apps.length - 12) + " more apps"));
}

function renderWeek(d) {
  const box = $("week");
  clear(box);
  const max = Math.max(60, ...d.week.map((w) => w.seconds));
  const cap = d.week_captions || {};
  const notes = $("week-callouts");
  clear(notes);
  d.week.forEach((w) => {
    const b = el("button", "wday");
    b.type = "button";
    if (w.date === d.date) b.classList.add("sel");
    const isBest = cap.best && cap.best.date === w.date;
    const isWorst = cap.worst && cap.worst.date === w.date;
    if (isBest) b.classList.add("best");
    if (isWorst) b.classList.add("worst");
    b.setAttribute("aria-label", w.label + ", " + (w.tracked ? fmtDur(w.seconds) + ", cooked " + w.score + "%" : "not tracked") +
      (isBest ? ", best day" : "") + (isWorst ? ", worst day" : ""));
    const bar = el("div", "bar");
    bar.style.height = (w.seconds / max * 100 * 0.6) + "%";
    b.append(el("span", "tag", isBest ? "BEST" : isWorst ? "WORST" : "\u00a0"),
             el("span", w.tracked ? "t" : "t nt", w.tracked ? fmtDur(w.seconds) : "not tracked"), bar, el("span", "d", w.label));
    b.addEventListener("click", () => load(w.date));
    box.append(b);
  });
  [["best", "Best day"], ["worst", "Worst day"]].forEach(([k, label]) => {
    if (!cap[k]) return;
    const w = d.week.find((x) => x.date === cap[k].date);
    const li = el("li");
    li.append(el("span", "", label + " (" + w.label + "): " + cap[k].text));
    notes.append(li);
  });
  // compare with the average of the other days that have data
  const others = d.week.filter((w) => w.date !== d.date && w.seconds >= 60);
  const cmp = $("week-compare");
  const me = d.week.find((w) => w.date === d.date);
  if (!others.length || !me || me.seconds < 60) { cmp.textContent = ""; return; }
  const avg = others.reduce((a, w) => a + w.seconds, 0) / others.length;
  const diff = Math.round((me.seconds - avg) / avg * 100);
  cmp.textContent = Math.abs(diff) < 3
    ? "About the same as your average of the other days this week (" + fmtDur(avg) + ")."
    : Math.abs(diff) + "% " + (diff > 0 ? "more" : "less") + " than your average of the other days this week (" + fmtDur(avg) + ").";
}

function renderStrength(d) {
  const box = $("strength");
  if (box.querySelector("input")) {
    box.querySelectorAll("input").forEach((i) => { i.checked = i.value === d.settings.strength; });
    return;
  }
  Object.entries(d.strengths).forEach(([key, label]) => {
    const l = el("label");
    const i = el("input");
    i.type = "radio"; i.name = "strength"; i.value = key;
    i.checked = key === d.settings.strength;
    i.addEventListener("change", async () => {
      await postJSON("/api/settings", { strength: key });
      await load(state.date);
      newRoast(false);
    });
    l.append(i, el("span", "", label));
    box.append(l);
  });
}

function render(d) {
  state.data = d;
  document.body.dataset.mode = d.mode;
  $("demo-banner").hidden = d.mode !== "demo";
  document.title = (d.mode === "demo" ? "DEMO - " : "") + "Cooked - how cooked are you?";
  $("day-label").textContent = dayName(d);
  $("prev").disabled = !d.prev_date;
  $("next").disabled = !d.next_date;
  $("popups").checked = d.settings.popups;
  $("empty").hidden = d.has_data;
  $("content").hidden = !d.has_data;
  if (!d.has_data) {
    $("empty-title").textContent = d.is_today ? "Nothing is cooking yet" : "Not tracked";
    $("empty-text").textContent = d.is_today
      ? "Keep Cooked running and come back after a few minutes of laptop time. The oven needs to heat up."
      : "Not tracked: Cooked was not running on this day. Use the arrows or History to find a day with data.";
    return;
  }
  renderBig(d.total);
  $("daily-title").textContent = d.title;
  renderGauge(d.cooked);
  renderStrength(d);
  renderHours(d);
  renderLine(d);
  renderApps(d);
  $("switches").textContent = String(d.switches);
  $("longest").textContent = fmtDur(d.longest.seconds);
  $("longest-app").textContent = d.longest.app ? "in " + d.longest.app : "";
  renderWeek(d);
}

// load(null) asks for "today" as the server sees it, so a tab left open
// across midnight rolls over to the new day by itself.
async function load(date) {
  const d = await getJSON("/api/day" + (date ? "?date=" + date : ""));
  const changedDay = state.date !== d.date;
  state.date = d.date;
  state.view = "day";
  showView();
  render(d);
  if (changedDay && d.has_data) newRoast(false);
  return d;
}

async function newRoast(again) {
  if (!state.data || !state.data.has_data) return;
  const q = "?date=" + state.date + (again && state.lastRoast ? "&last=" + encodeURIComponent(state.lastRoast) : "");
  const r = await getJSON("/api/roast" + q);
  state.lastRoast = r.id;
  $("roast").textContent = r.text;
}

// ---------- receipt (drawn on a canvas, no libraries) ----------
function fitText(ctx, text, maxW) {
  if (ctx.measureText(text).width <= maxW) return text;
  while (text.length > 1 && ctx.measureText(text + "...").width > maxW) text = text.slice(0, -1);
  return text + "...";
}

function drawReceipt(d) {
  const MAXROWS = 10;
  const rows = d.apps.slice(0, MAXROWS).map((a) => [a.name, a.seconds]);
  if (d.apps.length > MAXROWS) {
    const rest = d.apps.slice(MAXROWS);
    rows.push([rest.length + " other items", rest.reduce((s, a) => s + a.seconds, 0)]);
  }
  const W = 380, pad = 24, line = 24;
  const H = 360 + rows.length * line + (d.mode === "demo" ? 30 : 0);
  const scale = 2;
  const cv = document.createElement("canvas");
  cv.width = W * scale; cv.height = H * scale;
  const ctx = cv.getContext("2d");
  ctx.scale(scale, scale);
  ctx.fillStyle = "#12100e"; ctx.fillRect(0, 0, W, H);
  // paper with zig-zag top and bottom edges
  ctx.fillStyle = "#fffbef";
  ctx.beginPath();
  ctx.moveTo(10, 10);
  for (let x = 10; x < W - 10; x += 10) ctx.lineTo(x + 5, x / 10 % 2 ? 4 : 10), ctx.lineTo(x + 10, 10);
  ctx.lineTo(W - 10, H - 10);
  for (let x = W - 10; x > 10; x -= 10) ctx.lineTo(x - 5, H - 4), ctx.lineTo(x - 10, H - 10);
  ctx.closePath();
  ctx.fill();

  const mono = '"Courier New", Consolas, monospace';
  ctx.fillStyle = "#111"; ctx.textBaseline = "alphabetic";
  let y = 46;
  const center = (t, size, bold) => {
    ctx.font = (bold ? "bold " : "") + size + "px " + mono; ctx.textAlign = "center";
    ctx.fillText(fitText(ctx, t, W - pad * 2 - 20), W / 2, y);
  };
  const dashed = () => { ctx.fillStyle = "#555"; ctx.font = "14px " + mono; ctx.textAlign = "center";
    ctx.fillText("- ".repeat(22).trim(), W / 2, y); ctx.fillStyle = "#111"; y += line; };
  const row = (l, r, bold) => {
    ctx.font = (bold ? "bold " : "") + "15px " + mono;
    ctx.textAlign = "right"; ctx.fillText(r, W - pad - 10, y);
    const room = W - pad * 2 - 20 - ctx.measureText(r).width - 12;
    ctx.textAlign = "left"; ctx.fillText(fitText(ctx, l, room), pad + 10, y);
    y += line;
  };
  center("COOKED KITCHEN", 22, true); y += 24;
  center("YOUR DAY, ITEMISED", 15, true); y += 20;
  if (d.mode === "demo") { center("*** DEMO DATA ***", 14, true); y += 20; }
  center(new Date(d.date + "T00:00:00").toDateString(), 13); y += 14;
  dashed();
  rows.forEach(([n, s]) => row(n, fmtDur(s)));
  dashed();
  row("APP SWITCHES", String(d.switches));
  row("LONGEST FOCUS", fmtDur(d.longest.seconds));
  row("COOKED LEVEL", d.cooked.score + "%");
  row("STAGE", d.cooked.stage);
  row("ORDER", d.title);
  dashed();
  ctx.font = "bold 22px " + mono; ctx.textAlign = "left";
  ctx.fillText("TOTAL", pad + 10, y + 6);
  ctx.textAlign = "right"; ctx.fillText(fmtDur(d.total), W - pad - 10, y + 6);
  y += 40;
  dashed();
  center("NO REFUNDS", 20, true); y += 28;
  // fake barcode derived from the total so it differs per day
  let seed = d.total + 7;
  let bx = pad + 20;
  while (bx < W - pad - 20) {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    const w = 1 + (seed % 3);
    ctx.fillRect(bx, y - 8, w, 30);
    bx += w + 1 + ((seed >> 4) % 3);
  }
  y += 44;
  center("THANK YOU, COME BURN AGAIN", 12);
  return cv;
}

function downloadReceipt() {
  if (!state.data) return;
  drawReceipt(state.data).toBlob((blob) => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "cooked-receipt-" + state.data.date + ".png";
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }, "image/png");
}

// ---------- history ----------
const STAGE_CLASS = { "Locked in": "s0", "Lightly toasted": "s1", "Cooked": "s2", "Burnt": "s3" };

function showView() {
  const hist = state.view === "history";
  $("history").hidden = !hist;
  $("daynav").hidden = hist;
  $("view-toggle").setAttribute("aria-pressed", String(hist));
  $("view-toggle").textContent = hist ? "Back to day" : "History";
  if (hist) { $("content").hidden = true; $("empty").hidden = true; }
}

async function loadHistory() {
  const h = await getJSON("/api/history");
  state.view = "history";
  showView();
  $("demo-banner").hidden = h.mode !== "demo";
  const parts = [h.tracked_days + (h.tracked_days === 1 ? " day" : " days") + " tracked"];
  if (h.average_seconds !== null) parts.push("daily average " + fmtDur(h.average_seconds));
  if (h.streak !== null) parts.push("current streak " + h.streak + " days");
  $("hist-summary").textContent = h.days.length ? parts.join(" \u00b7 ") : "No days recorded yet.";
  const list = $("hist-list");
  clear(list);
  h.days.forEach((d) => {
    const li = el("li");
    const b = el("button");
    b.type = "button";
    const t = new Date(d.date + "T00:00:00");
    b.append(el("span", "h-date", t.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric", year: "numeric" })));
    if (d.tracked) {
      b.append(el("span", "h-total", fmtDur(d.total)));
      b.append(el("span", "chip " + (STAGE_CLASS[d.stage] || ""), d.score + "% " + d.stage));
      b.append(el("span", "h-meta", "Top app: " + d.top_app + " \u00b7 " + d.title));
    } else {
      b.append(el("span", "nt", "not tracked"));
      b.disabled = false;
    }
    b.addEventListener("click", () => load(d.date));
    li.append(b);
    list.append(li);
  });
}

// ---------- wiring ----------
$("view-toggle").addEventListener("click", () => {
  if (state.view === "history") load(state.date); else loadHistory();
});
$("prev").addEventListener("click", () => state.data && state.data.prev_date && load(state.data.prev_date));
$("next").addEventListener("click", () => state.data && state.data.next_date && load(state.data.next_date));
$("again").addEventListener("click", () => newRoast(true));
$("receipt").addEventListener("click", downloadReceipt);
$("popups").addEventListener("change", async (e) => {
  try { await postJSON("/api/settings", { popups: e.target.checked }); }
  catch (err) { e.target.checked = !e.target.checked; }
});
const quit = $("quit");
quit.addEventListener("click", async () => {
  if (!confirm("Stop Cooked? Tracking will stop until you start it again.")) return;
  try { await postJSON("/api/quit", {}); } catch (e) { /* server is going away */ }
  document.body.textContent = "Cooked has stopped. You can close this tab.";
});

// Open straight on History with  http://127.0.0.1:8765/#history
load().then((d) => {
  if (d.mode === "real") quit.hidden = false;
  if (location.hash === "#history") return loadHistory();
}).catch(() => {
  $("empty").hidden = false; $("content").hidden = true;
  $("empty-title").textContent = "Cannot reach Cooked";
  $("empty-text").textContent = "Is it still running? Start it with python cooked.py";
});
// Auto refresh: numbers only, the current roast stays put.
function refreshIfLive() {
  if (document.hidden || state.view !== "day" || !state.data || !state.data.is_today) return;
  load(null).catch(() => {});   // null = "today", so it also rolls over at midnight
}
setInterval(refreshIfLive, 15000);
// Coming back to the tab: show fresh data right away.
document.addEventListener("visibilitychange", refreshIfLive);
window.addEventListener("focus", refreshIfLive);
window.addEventListener("pageshow", refreshIfLive);
