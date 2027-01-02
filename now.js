// How the factory does now. Counts once a minute with count.py and draws what that wrote.
//   e2d now.js              live
//   e2d now.js FILE         one file of numbers
//   ground                  on a dark ground, for pictures
//   floor                   as a screen of the Phactory Floor: Backspace leads back to it
//   typing                  the engine shows the Floor's row of keys, and wants to know when letters are typed into a field
//   strip=WxH points=FILE   the pace alone, as a strip for the top of the Floor, and where its points are. strip.py calls it
//   data=FOLDER demo        with made-up numbers, whose clock stands still
const INK = "#f1eaff", DIM = "#8f8aa3", CARD = "#a870ff12", EDGE = "#a870ff26", GRID = "#ffffff12";
const RED = "#ff5e87", PURPLE = "#a870ff", AMBER = "#ffb454", GREEN = "#2ee6a0", GREY = "#8f8aa3", BLUE = "#00b0ff";
const LILAC = "#bbb5cc";
const COLOUR = { "On target": GREEN, "Nearly": AMBER, "Behind": RED, "Stopped": RED, "Resting": BLUE, "Unknown": GREY, "Counting": GREY };
const strip = args.find(a => a.startsWith("strip="))?.slice(6).split("x").map(Number);
const kept = args.find(a => a.endsWith(".json")), data = args.find(a => a.startsWith("data="))?.slice(5) ?? here + "/data", source = kept ?? data + "/now.json";
// So many stand side by side from each width on, in pixels. The whole screen and the strip keep to these bands, and nothing has a width of its own.
const BANDS = [[1500, { charts: 2, gauges: 3, panels: 2, lists: 3 }], [1000, { charts: 2, gauges: 3, panels: 2, lists: 2 }], [800, { charts: 2, gauges: 3, panels: 1, lists: 1 }], [0, { charts: 1, gauges: 1, panels: 1, lists: 1 }]];
const band = w => BANDS.find(b => w >= b[0])[1];
const made = args.includes("demo"), floor = args.includes("floor");
stage.foot = " ";  // no words of the engine there. On the Floor it shows the row of keys that all its screens share
stage.background = args.includes("ground") ? "#0d0718" : "#0d071800";

const fade = (c, a) => c.slice(0, 7) + Math.round(a * 255).toString(16).padStart(2, "0");
const grade = (x2, y2, a, b) => ({ type: "linear", x1: 0, y1: 0, x2, y2, stops: [[0, a], [1, b]] });
// toLocaleString is slow, and the charts ask it for hundreds of numbers at each key.
const num = v => Number.isInteger(v) ? String(v).replace(/\B(?=(\d{3})+$)/g, ",") : v.toLocaleString("en-US"), two = v => String(v).padStart(2, "0");
const clock = s => { const t = new Date(s * 1000); return two(t.getHours()) + ":" + two(t.getMinutes()); };
// Through every point, and never above or below its neighbours, so it shows no value that was not there.
function curve(pts) {
  const n = pts.length, s = [], m = [];
  for (let i = 0; i < n - 1; i++) s.push((pts[i + 1][1] - pts[i][1]) / (pts[i + 1][0] - pts[i][0]));
  for (let i = 0; i < n; i++) m.push(i == 0 ? s[0] : i == n - 1 ? s[n - 2] : s[i - 1] * s[i] <= 0 ? 0 : (2 * s[i - 1] * s[i]) / (s[i - 1] + s[i]));
  let d = "M" + pts[0];
  for (let i = 0; i < n - 1; i++) { const h = (pts[i + 1][0] - pts[i][0]) / 3; d += "C" + [pts[i][0] + h, pts[i][1] + m[i] * h, pts[i + 1][0] - h, pts[i + 1][1] - m[i + 1] * h, ...pts[i + 1]]; }
  return d;
}

// The moment of now. That of made-up numbers stands still.
const present = d => made ? d.tried ?? d.at : Date.now() / 1000;
// From when numbers are: the time, and the day where it is not today.
const day = s => { const t = new Date(s * 1000); return t.getDate() + " " + t.toLocaleString("en-US", { month: "short" }); };
const ago = s => { const m = Math.max(0, Math.round(s / 60)); return m < 60 ? m + " min" : Math.floor(m / 60) + " h " + two(m % 60); };

// d is what is drawn: the live numbers, or those of an earlier hour. f: the size of the letters, larger where there is much room.
let d = null, live = null, wrong = "", out = [], f = 22;
let back = 0, from = 0, past = [], reading = false;  // so many hours back from the moment "from", and the hours that were read, the last one first
let rep = null, under = null, turn = 0;                // the report that is shown, and the mark in it under the hand
let counting = false;
let form = null, picked = null;                       // what is typed after t, and the session chosen after Enter
const bold = { fill: INK, fontWeight: 650 };
const say = (s, x, y, o = {}) => out.push(text({ text: String(s), x, y, fontSize: f, fill: DIM, ...o }));
const card = (x, y, w, h, fill = CARD, stroke = EDGE) => out.push(rect({ x, y, width: w, height: h, radius: 14, fill, stroke, strokeWidth: 1 }));
const bar = (x, y, w, h, fill) => out.push(rect({ x, y, width: w, height: h, radius: Math.min(6, h / 2), fill }));
const heading = (s, more, x, y, w) => { say(s, x + 18, y + 12, bold); say(more, x + w - 18, y + 12, { align: "right" }); };

// Where the pointer finds something: the place, the mark that lights up, and what the box says.
let spots = [];
const spot = (x, y, width, height, mark, label, lines) => spots.push({ x, y, width, height, mark, label, lines });

// What a part that is drawn from 0, 0 puts out, moved to its place.
function placed(x, y, draw) { const all = out, size = f; out = []; const got = draw(), g = group({ x, y }, out); out = all; f = size; out.push(g); return got; }
// The pointer finds each point of a chart from halfway to the one before it until halfway to the next.
function points(x, y, h, p) {
  const at = p.points, half = i => (at[i].x + at[i + 1].x) / 2;
  at.forEach((q, i) => { const a = i ? half(i - 1) : q.x - 8, b = i < at.length - 1 ? half(i) : q.x + 8; spot(x + a, y, b - a, h, { x: x + q.x, y: y + q.y, top: y + p.top, bottom: y + p.bottom }, q.words[0], q.words.slice(1)); });
}
// The 2 charts of the Floor's strip, by the same code. Below each other where there is no room beside.
function charts(x, y, w, h) {
  card(x, y, w, h); if (band(w).charts == 2 || !d.sums || d.last == null) return points(x, y, h, placed(x, y, () => drawStrip([w, h])));
  const half = h / 2; points(x, y, half, placed(x, y, () => drawPace([w, half], 0, [])));
  points(x, y + half, half, placed(x, y + half, () => ({ points: drawSums(0, w, half).map(dotted).sort((a, b) => a.x - b.x), top: 26, bottom: half - 30 })));
}
const thousands = v => v == null ? "Unknown" : v >= 1e6 ? (v / 1e6).toFixed(v < 1e7 ? 1 : 0) + "M" : v >= 1e3 ? Math.round(v / 1e3) + "k" : num(v);
const fits = (t, size, weight, room) => Math.min(size, size * room / Math.max(1, textWidth(String(t), size, weight)));
const ENOUGH = [[0.8, RED], [1, AMBER], [9, GREEN]], CHEAP = [[1, GREEN], [1.25, AMBER], [9, RED]];  // up to which part of the goal each colour goes
// What each gauge shows: its number, its goal, its word, and two rows as [name, value, more, colour of more, colour of the value].
function commitsGauge() {
  const says = s => s.replace(/^(faster|slower) by (.+)$/, "$2 $1").replace("about the same", "the same"), way = w => w < 0 ? RED : w > 0 ? GREEN : DIM;
  const g = { title: "Commits", note: "last 60 min", v: d.last, show: d.last == null ? "-" : num(d.last), goal: d.target_hour, goalSays: num(d.target_hour), full: d.target_hour * 1.25, zones: d.word == "Resting" ? [] : ENOUGH, word: d.word, c: COLOUR[d.word] };
  return d.last == null ? { ...g, rows: [], why: d.why, label: d.word, lines: [d.why] } : { ...g, rows: [["Hour before", num(d.before), says(d.before_says[0]), way(d.before_says[1])], ["Yesterday", num(d.yesterday), says(d.yesterday_says[0]), way(d.yesterday_says[1])]], label: "The last 60 minutes", lines: sums() };
}
// Now is this very moment. Of an earlier hour only its average is known.
function agentsGauge() {
  const a = d.agents, v = a ? a.now : d.sessions, when = a ? "now" : "last 60 min", g = { title: "Agents at work", note: when, label: "Agents at work" };
  if (v == null || d.needed == null) return { ...g, show: "-", zones: [], word: "Unknown", c: GREY, rows: [], why: d.cause_lines?.[0] ?? "", lines: d.cause_lines ?? [] };
  const need = Math.max(1, Math.round(d.needed)), [word, c] = d.word == "Resting" ? ["Resting", BLUE] : v >= need ? ["Enough", GREEN] : v >= 0.8 * need ? ["Nearly", AMBER] : ["Too few", RED], wait = d.waits?.length;
  return { ...g, v, show: num(v), goal: need, goalSays: need, full: need * 1.5, zones: d.word == "Resting" ? [] : ENOUGH, word: word + (a && word != "Resting" ? " now" : ""), c,
    rows: [a ? ["Last 60 min", d.sessions, "on average", DIM] : ["That day", d.average, "on average", DIM], [back ? "Waited" : "Wait for you", wait ?? "Unknown", a ? a.rest + " rest" : "", DIM, wait ? AMBER : INK]],
    lines: [...(a ? ["now: " + a.now] : []), "needed: " + need, "the last 60 minutes: " + d.sessions + " on average", "the day until then: " + d.average + " on average", ...(wait == null ? [] : ["wait for you: " + wait]), ...(a ? ["without work: " + a.rest] : [])] };
}
// Copilot's rows below Claude's number, and what the pointer says of it. Nothing where there is no Copilot.
function copilot() {
  const c = d.credits; if (!c) return null; if (c.why) return { rows: [["Copilot", "Unknown", "", DIM]], lines: ["Copilot: " + c.why] };
  const least = c.without || c.unread ? "at least " : "", each = c.each == null ? "-" : least + num(c.each);
  return { rows: [["Copilot", each, "credits a commit", DIM], ["Copilot's month", least + num(c.month), c.of ? Math.round(100 * c.month / c.of) + "% used" : "credits", DIM]],
    lines: ["Copilot in " + c.name + ": " + least + num(c.month) + (c.of ? " of " + num(c.of) : "") + " credits", "Copilot today: " + num(c.day) + " credits for " + num(c.commits) + " commits, " + each + " a commit", "a credit is a cent", "Copilot counted until " + clock(c.until), ...(c.without ? ["its answers without a number: " + num(c.without)] : []), ...(c.unread ? ["its records not read: " + c.unread] : []), ...(c.wrong ? ["in the settings: " + c.wrong] : [])] };
}
function costGauge() {
  const c = d.cost, own = copilot(), old = c?.until && present(d) - c.until > 900, g = { title: "Cost per commit", note: old ? "Claude, until " + clock(c.until) : "Claude only", label: "Cost per commit, today" };
  const why = !c ? (back ? "only counted for now" : d.why ?? "not counted yet") : c.why ?? (c.each == null ? "no commit yet today" : ""); if (why) return { ...g, show: "-", zones: [], word: "Unknown", c: GREY, rows: own?.rows.slice(-1) ?? [], why, lines: [why, ...(own?.lines ?? [])] };
  // Few commits say little, since one long talk outweighs them.
  const [word, colour] = c.commits < 50 ? ["Too early to say", GREY] : !c.hold ? [c.wrong ? "The line is no number" : "No line is set", GREY] : c.each <= c.hold ? ["Under the line", GREEN] : c.each <= 1.25 * c.hold ? ["Just over", AMBER] : ["Over the line", RED], usd = v => "$" + v.toFixed(2), part = c.cached == null ? "Unknown" : Math.round(c.cached * 100) + "%";
  return { ...g, v: c.each, show: usd(c.each), goal: c.hold, goalSays: c.hold && usd(c.hold), full: (c.hold || c.each || 1) * 2, zones: c.hold ? CHEAP : [], word, c: colour, rows: own?.rows ?? [["Tokens", thousands(c.tokens), "a commit", DIM], ["From cache", part, "of input", DIM]],
    lines: ["by Claude's list price", "today: " + usd(c.usd) + " for " + num(c.commits) + " commits", ...(c.hold ? ["the line: " + usd(c.hold)] : c.wrong ? ["in the settings: " + c.wrong] : []), "tokens for a commit: " + thousands(c.tokens), "input from the cache: " + part, "counted until " + clock(c.until), ...(own?.lines ?? [])] };
}
function dial(g, cx, cy, r, thick) {
  const at = v => 180 + 180 * Math.max(0, Math.min(1, v / g.full)), arcs = (r, a, b, stroke, strokeWidth) => out.push(arc({ x: cx, y: cy, r, start: a, end: b, stroke, strokeWidth })), o = r + thick / 2 + 6;
  arcs(r, 180, 360, "#ffffff14", thick); if (g.v) arcs(r, 180, at(g.v), g.c, thick);
  // The thin line outside says where each word begins. In a rest nothing is judged.
  let was = 180; for (const [k, c] of g.zones) { const to = at(k * g.goal); arcs(o, was, to - 1, fade(c, 0.7), 3); was = to; }
  if (g.goal) {
    const a = at(g.goal) * Math.PI / 180, on = r => [cx + r * Math.cos(a), cy + r * Math.sin(a)], [x1, y1] = on(r - thick / 2 - 4), [x2, y2] = on(o + 5), [x3, y3] = on(o + 9);
    out.push(line({ x1, y1, x2, y2, stroke: GREEN, strokeWidth: 4 })); say(g.goalSays, x3, y3 - 22, { fill: GREEN, fontWeight: 650, fontSize: 18, align: Math.abs(Math.cos(a)) < 0.2 ? "center" : "left" });
  }
  const size = fits(g.show, r * 0.62, 700, r * 1.25); say(g.show, cx, cy - size * 1.12, { align: "center", fontSize: size, fontWeight: 700, fill: INK });
}
// The title at the left and its note at the right, and the rows below, all smaller where the card is narrow.
function titled(g, x, y, w) { const s = Math.min(f, f * (w - 14) / (textWidth(g.title, f, 650) + textWidth(g.note, f, 400))); say(g.title, x, y, { ...bold, fontSize: s }); say(g.note, x + w, y, { align: "right", fontSize: s }); }
function rowsOf(g, x, y, w) {
  if (g.why) say(g.why, x, y, { width: w, maxLines: g.rows.length ? 1 : 2 });
  const size = rows => Math.min(f, ...rows.map(([name, v, more]) => f * (w - 24) / (textWidth(name, f, 400) + textWidth(String(v), f, 700) + textWidth(more, f, 400))));
  // Before the letters get too small to read the soft words go. The box of the pointer has them.
  const rows = size(g.rows) < 16 ? g.rows.map(([name, v, , c, fill]) => [name, v, "", c, fill]) : g.rows, s = size(rows);
  rows.forEach(([name, v, more, c, fill], i) => { const yy = y + (g.why ? 1 : i) * f * 1.6, o = { align: "right", fontSize: s }; say(name, x, yy, { fontSize: s }); if (more) say(more, x + w, yy, { ...o, fill: c }); say(v, x + w - (more ? textWidth(more, s, 400) + 8 : 0), yy, { ...o, fill: fill ?? INK, fontWeight: 700 }); });
}
// A gauge with its word and its rows below it, or beside it where the card is wide and low. In a narrow and low one the rows are only behind the pointer.
function gauge(g, x, y, w, h, below) {
  card(x, y, w, h, fade(g.c, 0.08), fade(g.c, 0.4)); spot(x, y, w, h, { x: x + 1, y: y + 1, width: w - 2, height: h - 2, round: 14 }, g.label, g.lines);
  if (w > 440 ? h < 300 : below && h < 200) {
    const r = Math.min((w * 0.42 - 70) / 2, h - 72), left = x + 2 * r + 100, room = x + w - 18 - left; dial(g, x + 30 + r, y + h - (h - r - 30) / 2 + 4, r, 16);
    titled(g, left, y + 12, room); say(g.word, left, y + 12 + f * 1.5, { fontSize: fits(g.word, f * 1.3, 700, room), fontWeight: 700, fill: g.c }); return rowsOf(g, left, y + h - f * 3.2 - 12, room);
  }
  const bare = h < 260 && !g.why, under = f * (bare ? 1.9 : 5.5) + 8, r = Math.min((w - 96) / 2, h - f * 2 - 44 - under), cy = y + f * 2 + 40 + r; titled(g, x + 18, y + 12, w - 36); dial(g, x + w / 2, cy, r, w > 400 ? 22 : 16);
  say(g.word, x + w / 2, cy + 6, { align: "center", fontSize: fits(g.word, f * 1.25, 700, w - 36), fontWeight: 700, fill: g.c }); if (!bare) rowsOf(g, x + 18, y + h - f * 3.2 - 8, w - 36);
}
// One line: the cause, and nobody who waits. The rest is behind the pointer and Enter.
function cause(x, y, w, h) {
  const c = d.cause == "Nothing" ? GREEN : d.cause == "Unknown" || !d.cause ? GREY : AMBER, name = d.cause == "Nothing" ? "Nothing holds it up" : d.cause ?? "Unknown", more = d.short ?? d.cause_lines?.[0] ?? "", nobody = d.waits && !d.waits.length ? (back ? "nobody waited" : "nobody waits") : "";
  card(x, y, w, h, fade(c, 0.07), fade(c, 0.35)); const wide = w - 36 - (nobody ? textWidth(nobody, f, 400) + 20 : 0), whole = name + (more ? ": " + more : ""), size = Math.min(f, f * wide / textWidth(whole, f, 560)), alone = size < f * 0.8, s = alone ? Math.min(f, f * (w - 36) / textWidth(whole, f, 560)) : size;
  out.push(text({ x: x + 18, y: y + (h - s * 1.4) / 2, fontSize: s, width: w - 30, maxLines: 1, text: [{ text: name, fill: c, fontWeight: 650 }, { text: more ? ": " + more : "", fill: INK }] }));
  if (nobody && !alone) say(nobody, x + w - 18, y + (h - f * 1.4) / 2, { align: "right", fill: GREEN });
  spot(x, y, w, h, { x: x + 1, y: y + 1, width: w - 2, height: h - 2, round: 14 }, name, [...(d.cause_lines ?? []), ...(back ? [] : ["Enter or a click: all of it"])]);
}
const LINE = () => f * 2.1;  // the height of a card with one line
function tiles(x, y, w, h) {
  const plan = d.scheduled, tw = (w - 14) / 2, th = plan ? (h - LINE() - 28) / 2 : (h - 14) / 2, goal = "of " + num(d.target_day), size = f * 1.4;
  [["Today so far", num(d.today), goal], ["By midnight, at this pace", num(d.by_midnight), goal], ["A session makes", d.each ?? "-", "an hour, usually " + d.usual], ["Fixes in this hour", d.last ? Math.round((d.fixes / d.last) * 100) + "%" : "-", d.fixes + " of " + num(d.last)]].forEach(([a, n, o], i) => {
    const tx = x + (i % 2) * (tw + 14), ty = y + (i >> 1) * (th + 14 + (plan ? LINE() + 14 : 0)), at = 27 + textWidth(String(n), size, 700); card(tx, ty, tw, th);
    say(a, tx + 18, ty + 6, { width: tw - 30, maxLines: 1, fontSize: f * 0.86 }); say(n, tx + 17, ty + 6 + f * 1.05, { fontSize: size, fontWeight: 700, fill: INK }); const room = Math.max(30, tw - at - 22); say(o, tx + at, ty + 6 + f * 1.44, { width: room + 12, maxLines: 1, fontSize: fits(o, f, 400, room) });
  });
  if (!plan) return;
  // The accepted work by itself, without the commits that are made already.
  const ty = y + th + 14, hours = num(plan.hours < 10 ? plan.hours : Math.round(plan.hours)), says = hours + " agent hours, about " + num(plan.commits < 100 ? plan.commits : Math.round(plan.commits / 10) * 10) + " commits";
  const name = "Work scheduled", big = Math.min(f, f * (w - 54) / (textWidth(name, f, 400) + textWidth(says, f, 650)));
  card(x, ty, w, LINE()); say(name, x + 18, ty + (LINE() - big * 1.4) / 2, { fontSize: big }); say(says, x + w - 18, ty + (LINE() - big * 1.4) / 2, { fontSize: big, align: "right", fill: INK, fontWeight: 650 });
  spot(x, ty, w, LINE(), { x: x + 1, y: ty + 1, width: w - 2, height: LINE() - 2, round: 14 }, name, ["pieces: " + plan.pieces + (plan.over ? ", " + plan.over + " over their guess" : ""), "an agent hour: " + plan.each + " commits, in the last 24 hours", "without what waits for you"]);
}
// The day from left to right, and the lines over it: [values, colour, is it the main one].
function chart(x, y, w, h, lines, goal, name, tell) {
  const small = f - 2, x0 = x + 24 + textWidth("200", small, 400), x1 = x + w - 22, t = y + f * 2.4, b = y + h - f * 1.9;
  const top = Math.max(goal, 1, ...lines.flatMap(l => l[0])) * 1.1, X = q => x0 + (q / 96) * (x1 - x0), Y = v => b - (v / top) * (b - t);
  // The hours of rest, which can go over midnight.
  for (const [from, to] of !d.rest ? [] : d.rest[0] < d.rest[1] ? [d.rest] : [[0, d.rest[1]], [d.rest[0], 24]]) out.push(rect({ x: X(from * 4), y: t, width: X(to * 4) - X(from * 4), height: b - t, fill: fade(BLUE, 0.1) }));
  const step = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].find(s => top / s <= Math.min(6, (b - t) / 55)) ?? 2000;
  for (let v = 0; v <= top; v += step) { out.push(line({ x1: x0, x2: x1, y1: Y(v), y2: Y(v), stroke: v ? GRID : "#ffffff2e", strokeWidth: 1 })); say(num(v), x0 - 12, Y(v) - small * 0.72, { fontSize: small, align: "right" }); }
  for (let i = 0; i <= 24; i += 3) say(two(i), X(i * 4), b + 8, { fontSize: small, align: "center" });
  for (const [values, c, main, whole] of lines) {
    const pts = values.map((v, i) => [X(!whole && i == values.length - 1 ? d.pace_ends : i), Y(v)]).filter((p, i, all) => !i || p[0] - all[i - 1][0] > 0.01), p = pts[pts.length - 1];
    if (pts.length > 1) {
      const s = curve(pts); if (main) out.push(path({ d: s + "L" + [p[0], b] + "L" + [x0, b] + "Z", fill: grade(0, 1, fade(c, 0.42), fade(c, 0.01)) }));
      out.push(path({ d: s, stroke: main ? c : fade(c, whole ? 0.53 : 0.9), strokeWidth: main ? 3.5 : 2, ...(main ? { glow: { size: 10, color: c, strength: 0.35 } } : {}) }));
    }
    if (main) out.push(circle({ x: p[0], y: p[1], r: 13, fill: fade(c, 0.3) }), circle({ x: p[0], y: p[1], r: 7, fill: INK, stroke: c, strokeWidth: 3 }));
  }
  out.push(line({ x1: x0, x2: x1, y1: Y(goal), y2: Y(goal), stroke: GREEN, strokeWidth: 2, dash: [8, 6] })); say(name, x0 + 8, Y(goal) - small * 1.55 < t - 4 ? Y(goal) + 4 : Y(goal) - small * 1.55, { fontSize: small, fill: GREEN });
  for (let i = 0; i <= 96; i++) { const s = tell(i); if (s) spot(X(i - 0.5), y, X(1) - X(0), h, { x: X(s.at ?? i), y: Y(s.v), top: t, bottom: b }, s.label, s.lines); }
}
const quarter = i => two(Math.floor(i / 4) % 24) + ":" + two((i % 4) * 15);
function sessions(x, y, w, h) {
  card(x, y, w, h); heading("Sessions", "", x, y, w);
  const now = a => a[a.length - 1], parts = [["at work", d.at_work, PURPLE], ["wait for you", d.waiting, AMBER]].filter(p => p[1]);
  let right = x + w - 18; for (const [name, , c] of parts.slice().reverse()) { say(name, right, y + 12, { align: "right", fill: c }); right -= textWidth(name, f, 400) + 24; }
  chart(x, y, w, h, parts.slice().reverse().map(([, v, c]) => [v, c, c == PURPLE]), d.needed, "needed " + Math.round(d.needed), i => {
    const last = d.at_work.length - 1; if (i > last) return null;
    return { v: d.at_work[i], at: i == last ? d.pace_ends : i, label: i == last ? clock(d.at) : quarter(i), lines: ["at work: " + d.at_work[i], ...(d.waiting ? ["wait for you: " + d.waiting[i]] : []), "needed: " + d.needed] };
  });
}
const ROW = () => f * 1.7, HEAD = () => f * 2.5, listed = n => HEAD() + n * ROW() + 10, rowsIn = h => Math.floor((h - HEAD() - 10) / ROW() + 0.01);
function waits(x, y, w, h) {
  const all = d.waits ?? [], rows = all.slice(0, rowsIn(h)); card(x, y, w, h, all.length ? fade(AMBER, 0.07) : CARD, all.length ? fade(AMBER, 0.35) : EDGE);
  heading(back ? "Waited for you" : "Waits for you", all.length > rows.length ? "the longest " + rows.length + " of " + all.length : all.length ? "the longest first" : "", x, y, w);
  if (!all.length) say(d.waits ? "Nobody" : "Unknown", x + 18, y + HEAD(), { fill: d.waits ? GREEN : DIM });
  rows.forEach(([who, since, kind], i) => { const yy = y + HEAD() + i * ROW(); say(who, x + 18, yy, { fill: INK, width: w * 0.42, maxLines: 1 }); say(kind, x + 18 + w * 0.45, yy, { width: w * 0.28, maxLines: 1 }); say(ago(d.at - since), x + w - 18, yy, { fill: AMBER, align: "right" }); });
}
// With room for it a title has two lines, so that it can be read to its end.
function landed(x, y, w, h) {
  const side = Math.min(w * 0.3, f * 9), wide = w - side - 36 - f * 3.8, fit = rowsIn(h), rows = []; let used = 0, spare = fit - Math.min(fit, d.landed.length);
  for (const l of d.landed) { const two = spare > 0 && textWidth(l[2], f, 400) > wide; if (used + 1 + two > fit) break; rows.push([...l, two, used]); used += 1 + two; spare -= two; } card(x, y, w, h); heading("Landed in this hour", rows.length < d.landed.length ? "the newest " + rows.length + " of " + d.landed.length : d.landed.length || "", x, y, w);
  if (!rows.length) say("Nothing yet", x + 18, y + HEAD());
  rows.forEach(([at, p, title, two, line]) => { const yy = y + HEAD() + line * ROW(); say(p, x + 18, yy, { fill: LILAC, width: side - 12, maxLines: 1 }); say(title, x + 18 + side, yy, { fill: INK, width: wide, maxLines: two ? 2 : 1 }); say(ago(d.at - at), x + w - 18, yy, { align: "right" }); });
}
function projects(x, y, w, h) {
  const rows = d.projects.slice(0, rowsIn(h)), side = Math.min(w * 0.36, f * 10), n = f * 2.3, full = w - 36 - side - 2 * n, most = Math.max(1, ...rows.flatMap(p => [p[1], p[2]]));
  card(x, y, w, h); say("Projects in this hour", x + 18, y + 12, bold); say("yesterday", x + w - 18, y + 12, { align: "right" }); say(back ? "then" : "now", x + w - 18 - Math.max(n, textWidth("yesterday", f, 400) + 16), y + 12, { align: "right", fill: INK });
  rows.forEach(([p, v, was], i) => {
    const yy = y + HEAD() + i * ROW(), bx = x + 18 + side; say(p, x + 18, yy, { fill: LILAC, width: side - 12, maxLines: 1 });
    if (v) bar(bx, yy + f * 0.2, Math.max(6, (full * v) / most), f * 0.62, grade(1, 0, fade(PURPLE, 0.55), PURPLE)); if (was) bar(bx, yy + f * 0.95, Math.max(4, (full * was) / most), f * 0.22, fade(GREY, 0.7));
    say(num(v), x + w - 18 - n, yy, { fill: INK, align: "right" }); say(num(was), x + w - 18, yy, { align: "right" });
    spot(x, yy - f * 0.2, w, ROW(), { x: x + 8, y: yy - f * 0.18, width: w - 16, height: ROW() - 2, round: 8 }, p, ["commits in this hour: " + num(v) + (d.last ? ", " + Math.round(100 * v / d.last) + "% of all" : ""), "yesterday at this time: " + num(was)]);
  });
}

// One column: what matters least goes first when it is too low, and lists and charts take what is left.
function column(parts, x, w, top, bottom) {
  let on = parts.filter(Boolean); const need = () => on.reduce((s, p) => s + p.least + 14, -14);
  while (on.length && need() > bottom - top) { const last = Math.max(...on.map(p => p.rank)); on = on.filter(p => p.rank != last); }
  let left = Math.max(0, bottom - top - need()); const h = on.map(p => p.least);
  on.forEach((p, i) => { if (p.rows) { const more = Math.min(left, Math.floor(Math.min(left, p.rows - h[i]) / ROW() + 0.01) * ROW()); if (more > 0) { h[i] += more; left -= more; } } });
  for (const share of ["grows", "last"]) { const takes = on.map((p, i) => i).filter(i => (share == "last" ? i == on.length - 1 && on[i].fills : on[i].grows)); const each = left / takes.length; for (const i of takes) { const more = Math.min(each, (on[i].most ?? 1e9) - h[i]); if (more > 0) { h[i] += more; left -= more; } } }
  let y = top; on.forEach((p, i) => { p.draw(x, y, w, h[i]); y += h[i] + 14; });
}
const TOP = 46, FOOT = floor ? 6 : 40;  // on the Floor the row of keys that all its screens share is right below
// The views, by a number each. They stand at the head, since the letters belong to the screens of the Floor.
const VIEWS = [["1", "now"], ["2", "day"], ["3", "week"], ["4", "month"]];
function head(W, right, o = {}) {
  let x = 20; if (W > 900) { say("Phactory Metrics", x, 9, { fontSize: 26, fontWeight: 700, fill: INK }); x += textWidth("Phactory Metrics", 26, 700) + 40; }
  VIEWS.forEach(([k, name], i) => {
    const on = (rep?.kind ?? "now") == name, w = textWidth(k + " " + name, 22, 650) + 20; if (on) out.push(rect({ x: x - 10, y: 7, width: w, height: 32, radius: 9, fill: fade(PURPLE, 0.32) }));
    out.push(text({ x, y: 10, fontSize: 22, text: [{ text: k, fill: BLUE, fontWeight: 650 }, { text: " " + name, fill: on ? INK : DIM, fontWeight: on ? 650 : 400 }] })); buttons.push({ x: x - 10, y: 0, width: w, height: 44, key: k }); x += w + 6;
  });
  if (!rep && !back && d) { const w = textWidth("t target", 22, 400) + 14; if (x + 14 + w < W - 24 - (right ? textWidth(right, 22, 400) : 0)) { out.push(text({ x: x + 14, y: 10, fontSize: 22, text: [{ text: "t", fill: BLUE, fontWeight: 650 }, { text: " target", fill: DIM }] })); buttons.push({ x: x + 6, y: 0, width: w, height: 44, key: "t" }); } }
  if (right) say(right, W - 20, 10, { fontSize: 22, align: "right", ...o });
}
let buttons = [];
// The hour over the day, and beside it the day adding up where there is room for both. In a low one without words and hours. Gives where its points are.
function drawStrip([W, H]) {
  const both = d.sums && d.last != null && H >= 100 && band(W).charts == 2, more = both ? drawSums(W / 2, W, H) : [];
  return drawPace([both ? W / 2 : W, H], both ? W - 14 : 0, more);
}
// The strip is counted every 5 minutes, so its numbers are old later than those of the screen.
const tooOld = () => !back && !kept && (!!d.failed || present(d) - d.at > 900);
const dotted = ([x, y, ...words]) => ({ x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, words });
// All commits of today as a line, those of them on main as the fill under it, and yesterday in grey.
function drawSums(x0, W, H) {
  const s = d.sums, left = x0 + 128, right = W - 14, t = 26, b = H - 30, end = d.pace_ends, n = s.all.length - 1, was = s.yesterday, all = s.all[n], main = s.main[n];
  const top = Math.max(1, was[was.length - 1], all) * 1.04, X = q => left + (q / 96) * (right - left), Y = v => b - (v / top) * (b - t), at = i => (i == n ? end : i);
  const line_ = v => v.map((c, i) => [X(at(i)), Y(c)]).filter((p, i, a) => !i || p[0] - a[i - 1][0] > 0.01), size = v => (v > 9999 ? 30 : v > 999 ? 36 : 54);
  say(!all && tooOld() ? "-" : num(all), x0 + 14, H / 2 - 62, { fontSize: size(all), fontWeight: 700, fill: INK }); say("today", x0 + 15, H / 2 - 62 + size(all) * 1.22, { fontSize: 18 });
  say(num(main), x0 + 14, H / 2 + 20, { fontSize: 26, fontWeight: 700, fill: GREEN }); say("on main", x0 + 15, H / 2 + 50, { fontSize: 18, fill: GREEN });
  for (let i = 0; i <= 24; i += 6) say(two(i), Math.min(X(i * 4), W - 22), b + 5, { fontSize: 17, align: "center" }); out.push(line({ x1: left, x2: right, y1: b, y2: b, stroke: "#ffffff2e", strokeWidth: 1 }));
  out.push(path({ d: curve(was.map((v, i) => [X(i), Y(v)])), stroke: fade(GREY, 0.75), strokeWidth: 2 }));
  const pts = line_(s.all), low = line_(s.main), p = pts[pts.length - 1];
  if (pts.length > 1) { const m = curve(low); out.push(path({ d: m + "L" + [p[0], b] + "L" + [left, b] + "Z", fill: grade(0, 1, fade(GREEN, 0.6), fade(GREEN, 0.16)) }), path({ d: m, stroke: GREEN, strokeWidth: 2 }), path({ d: curve(pts), stroke: PURPLE, strokeWidth: 3.5, glow: { size: 10, color: PURPLE, strength: 0.35 } })); }
  out.push(circle({ x: p[0], y: p[1], r: 7, fill: INK, stroke: PURPLE, strokeWidth: 3 }));
  const words = (i, when) => ["The day until " + when, "commits: " + num(s.all[i]), "on main here: " + num(s.main[i])];
  return [...was.map((v, i) => (i < n ? [X(i), Y(s.all[i]), ...words(i, quarter(i)), "yesterday: " + num(v)] : [X(i), Y(v), "The day until " + quarter(i), "yesterday: " + num(v), "today: not yet"])).filter(q => Math.abs(q[0] - p[0]) > 1),
    [...p, ...words(n, clock(d.at)), "older work that came to main today: " + num(s.older)]];
}
function drawPace([W, H], end, more) {
  const old = tooOld(), none = old && d.last === 0, shown = none ? "-" : num(d.last ?? 0), word = none ? "Unknown" : d.word, low = H < 100, c = COLOUR[word], left = low ? 150 : 128, right = W - 14, t = low ? 8 : 26, b = low ? H - 8 : H - 30, from_ = since(d); f = 22;
  if (d.last == null) { say(d.word, 14, H / 2 - 18, { fontSize: 26, fontWeight: 700, fill: c }); return { at: d.at, old, left, right, top: t, bottom: b, points: [], number: { left: 0, right: W, words: [d.word, d.why ?? ""] } }; }
  const goal = d.target_full, top = Math.max(goal, ...d.pace, ...d.pace_yesterday) * 1.04, X = q => left + (q / 96) * (right - left), Y = v => b - (v / top) * (b - t), last = d.pace.length - 1, state = old ? "old, " + from_ : "of " + d.target_hour;
  if (low) {
    const x = 20 + textWidth(shown, d.last > 999 ? 28 : 40, 700); say(shown, 14, H / 2 - 27, { fontSize: d.last > 999 ? 28 : 40, fontWeight: 700, fill: c });
    if (old) { say("old,", x, H / 2 - 21, { fontSize: 17, fill: RED }); say(from_, x, H / 2 - 1, { fontSize: 17, fill: RED }); }  // on one line the time would be cut off
    else say(state, x, H / 2 - 8, { fontSize: 18, fill: DIM, width: 70, maxLines: 1 });
  }
  else {
    say(shown, 14, H / 2 - 62, { fontSize: d.last > 999 ? 36 : 54, fontWeight: 700, fill: INK }); say(word, 15, H / 2 - 2, { fontSize: Math.min(24, 24 * 106 / textWidth(word, 24, 700)), fontWeight: 700, fill: c }); say(state, 15, H / 2 + 28, { fontSize: 18, fill: old ? RED : DIM });
    for (let i = 0; i <= 24; i += 6) say(two(i), Math.min(X(i * 4), W - 22), b + 5, { fontSize: 17, align: "center" }); out.push(line({ x1: left, x2: right, y1: b, y2: b, stroke: "#ffffff2e", strokeWidth: 1 }));
  }
  for (const [from, to] of !d.rest ? [] : d.rest[0] < d.rest[1] ? [d.rest] : [[0, d.rest[1]], [d.rest[0], 24]]) out.push(rect({ x: X(from * 4), y: t, width: X(to * 4) - X(from * 4), height: b - t, fill: fade(BLUE, 0.1) }));
  out.push(path({ d: curve(d.pace_yesterday.map((v, i) => [X(i), Y(v)])), stroke: fade(GREY, 0.5), strokeWidth: 2 }));
  const pts = d.pace.map((v, i) => [X(i == last ? d.pace_ends : i), Y(v)]).filter((p, i, a) => !i || p[0] - a[i - 1][0] > 0.01), p = pts[pts.length - 1];
  if (pts.length > 1) { const s = curve(pts); out.push(path({ d: s + "L" + [p[0], b] + "L" + [left, b] + "Z", fill: grade(0, 1, fade(PURPLE, 0.42), fade(PURPLE, 0.02)) }), path({ d: s, stroke: PURPLE, strokeWidth: low ? 2.5 : 3.5, glow: { size: 10, color: PURPLE, strength: 0.35 } })); }
  out.push(line({ x1: left, x2: right, y1: Y(goal), y2: Y(goal), stroke: GREEN, strokeWidth: 2, dash: [8, 6] })); if (!low) say("target " + goal, left + 4, Y(goal) - 24, { fontSize: 17, fill: GREEN });
  out.push(circle({ x: p[0], y: p[1], r: low ? 5 : 7, fill: INK, stroke: PURPLE, strokeWidth: 3 }));
  const points = d.pace_yesterday.map((was, i) => i < last ? [X(i), Y(d.pace[i]), quarter(i), "commits: " + num(d.pace[i]), "yesterday: " + num(was), "target: " + num(goal)] : [X(i), Y(was), quarter(i), "yesterday: " + num(was), "target: " + num(goal), "today: not yet"]).filter(q => q[0] < p[0] - 1 || q[0] > p[0] + 1);
  points.push([p[0], p[1], clock(d.at), "commits: " + num(d.last), "yesterday: " + num(d.yesterday), "target: " + num(goal)]); points.sort((a, b) => a[0] - b[0]);
  return { at: d.at, old, state, left, right: end || right, top: t, bottom: b, points: [...points.map(([x, y, when, ...words]) => [x, y, "The hour until " + when, ...words]), ...more].sort((a, b) => a[0] - b[0]).map(dotted), number: { left: 0, right: left - 8, words: [old ? "The hour until " + from_ + ", " + ago(present(d) - d.at) + " ago" : "The last 60 minutes", ...(d.failed ? [d.failed] : []), ...sums()] } };
}
// What stands behind the number of the last 60 minutes.
function sums() { const off = d.last - d.target_hour; return ["commits: " + num(d.last), "target: " + num(d.target_hour) + (off < 0 ? ", " + num(-off) + " are missing" : ", " + num(off) + " more"), "the hour before: " + num(d.before) + ", " + d.before_says[0], "yesterday at this time: " + num(d.yesterday) + ", " + d.yesterday_says[0], "of them fixes: " + d.fixes]; }
// What is drawn of old numbers. A 0 in them was true at its time, such as in the night, and would stand here as one of now until the count is through: so it isn't shown. How many work at this very moment is no longer known either.
const since = d => day(d.at) == day(present(d)) ? clock(d.at) : day(d.at);
function honest(d) {
  if (!d || kept || !(d.failed || present(d) - d.at > 180) || d.last == null) return d;
  const now = { ...d, agents: null, sessions: d.sessions || null, waits: d.waits?.length ? d.waits : null, cause_lines: [...(d.cause_lines ?? []), "counted at " + since(d)] }; if (d.last) return now;
  const why = d.failed ?? "the last numbers are of " + since(d);
  return { ...now, last: null, sessions: null, word: d.failed || wrong ? "Unknown" : "Counting", why, cause: "Unknown", cause_lines: [why], short: why };
}
function draw() { const all = d; if (!back && !strip) d = honest(d); paint(); d = strip ? null : all; }  // the strip has its own word for old numbers
function paint() {
  if (strip) { out = []; if (d) { writeText(args.find(a => a.startsWith("points=")).slice(7), JSON.stringify(drawStrip(strip))); stage.add(...out); } return; }
  const W = stage.width, H = stage.height, large = W >= 2000; if (args.includes("typing")) stage.typing = !!form; out = []; spots = []; buttons = []; f = large ? 25 : 22;
  const show = () => { const old = stage.children.filter(c => c.id != "tip"); stage.add(...out); if (old.length) stage.remove(...old); tip.toFront(); aim(); };
  if (rep) { drawReport(W, H); return show(); }
  if (!d) { head(W); say(wrong || "Counting. The first time takes about 15 seconds.", 20, 64, { width: W - 32, fill: wrong ? RED : DIM }); foot(W, H); return show(); }
  const old = !kept && (!!d.failed || present(d) - d.at > 180);
  const when = new Date(d.at * 1000), today = when.toDateString() == new Date(live.at * 1000).toDateString();
  if (back) head(W, (reading ? "reading " : "-" + back + " h, ") + (reading ? clock(from - back * 3600) : (today ? "" : when.toDateString().slice(0, 3) + " ") + clock(d.at)), { fill: BLUE, fontWeight: 650 });
  else head(W, (old && counting ? "counting, " : old ? "old, " : "") + clock(d.at), { fill: old && !counting ? RED : DIM });
  layout(W - 32, H - FOOT - 4);
  foot(W, H);
  if (form) targetCard(W, H); else if (picked != null) waitCard(W, H);
  show();
}

// The Floor's charts, the 3 gauges, what holds it up, and then the lists, each only where it has room.
function layout(w, end) {
  const x = 16, known = d.last != null, { gauges: each, panels, lists } = band(w), two = panels == 2, beside = each == 3, all = [commitsGauge(), agentsGauge(), costGauge()], third = (w - 28) / 3, line = f * 2.1; let y = TOP;
  // In a low pane the gauges get lower first, then the charts go, and then a gauge.
  const room = end - y - line - 14, most = beside ? Math.min(f * 18.2, (third - 96) / 2 + f * 7.5 + 52) : 3 * 186 - 14, least = beside ? f * 13.5 : most, top = [beside ? (two ? 190 : 170) : 310, ...(beside ? [] : [130])].find(h => room - h - 14 >= least) ?? 0;
  const gauges = Math.min(most, room - (top && top + 14)), count = beside ? 3 : Math.max(1, Math.min(3, Math.floor((gauges + 14) / 186))), gh = beside ? gauges : 172;
  if (top == 130) { card(x, y, w, top); points(x, y, top, placed(x, y, () => drawPace([w, top], 0, []))); } else if (top) charts(x, y, w, top);
  if (top) y += top + 14;
  all.slice(0, count).forEach((g, i) => beside ? gauge(g, x + i * (third + 14), y, third, gh) : gauge(g, x, y + i * (gh + 14), w, gh, true)); y += (beside ? gh : count * 186 - 14) + 14;
  if (y + line <= end) cause(x, y, w, line); y += line + 14; if (!known) return;
  const th = f * 6 + 26 + (d.scheduled ? LINE() + 14 : 0), n = Math.max(1, d.waits?.length ?? 1), list = (n, least, most) => ({ least: listed(Math.max(1, Math.min(n, least))), rows: listed(Math.max(1, Math.min(n, most))) });
  if (!two) return y + 100 < end && column([d.waits?.length && { rank: 1, ...list(n, 2, 4), draw: waits }, d.at_work && { rank: 2, least: f * 8, most: f * 14, grows: true, draw: sessions }, { rank: 3, least: th, draw: tiles }, d.not_on_main && { rank: 4, ...list(d.not_on_main.length, 2, 4), draw: notMain }, { rank: 5, ...list(d.projects.length, 3, 99), fills: true, draw: projects }], x, w, y, end);
  // The sessions are as high as the numbers and who waits beside them.
  const half = (w - 14) / 2, right = x + half + 14, rows = Math.min(n, 5, Math.floor((end - y - th - 14 - HEAD() - 10) / ROW() + 0.01)), wh = rows > 0 ? listed(rows) : 0, h = th + (wh ? wh + 14 : 0);
  if (y + th > end) return; tiles(x, y, half, th); if (wh) waits(x, y + th + 14, half, wh); if (d.at_work) sessions(right, y, half, h); y += h + 14;
  if (end - y < listed(2)) return;
  // On the right what is not on main, and below it what landed. Without room for both the three lists stand side by side, or what landed goes.
  const open = d.not_on_main, rest = end - y, want = open ? listed(Math.max(1, Math.min(7, open.length))) : 0, fit = Math.min(want, listed(Math.max(0, rowsIn(rest - 14 - listed(3)))));
  if (!open) { projects(x, y, half, rest); landed(right, y, half, rest); }
  else if (fit >= Math.min(want, listed(4))) { projects(x, y, half, rest); notMain(right, y, half, fit); landed(right, y + fit + 14, half, rest - fit - 14); }
  else if (lists == 3) [projects, notMain, landed].forEach((list, i) => list(x + i * (third + 14), y, third, rest));
  else { projects(x, y, half, rest); notMain(right, y, half, rest); }
}

// What was made today and is not on main, by project. The projects without room stand together in the last row.
function notMain(x, y, w, h) {
  const fit = rowsIn(h), all = d.not_on_main, cut = all.length > fit, rows = cut ? all.slice(0, fit - 1) : all, rest = all.slice(rows.length), side = Math.min(w * 0.36, f * 10), sum = all.reduce((s, p) => s + p[1], 0), room = w - 36 - side - f * 2.6, most = Math.max(1, ...all.map(p => p[1])), label = textWidth("not at GitHub", f, 400) + 20;
  // All bars get shorter by what the words beside one need. Where under 30% of the room would be left the words go, and the box of the pointer says it.
  const short = Math.min(room, ...rows.filter(p => !p[2]).map(p => (room - label) * most / p[1])), full = short < room * 0.3 ? room : short;
  card(x, y, w, h); if (!all.length) say("Nothing", x + 18, y + HEAD(), { fill: GREEN }); say("Not on main yet", x + 18, y + 12, bold); out.push(text({ x: x + w - 18, y: y + 12, fontSize: f, align: "right", text: [{ text: num(sum), fill: AMBER, fontWeight: 700 }, { text: " of " + num(d.today) + " today", fill: DIM }] }));
  [...rows, ...(cut ? [[rest.length + " more", rest.reduce((s, p) => s + p[1], 0), true, 1]] : [])].forEach(([p, n, there, more], i) => { const yy = y + HEAD() + i * ROW(), bx = x + 18 + side; say(p, x + 18, yy, { fill: more ? DIM : LILAC, width: side - 12, maxLines: 1 });
    if (!more) { const b = Math.max(6, full * n / most); bar(bx, yy + f * 0.35, b, f * 0.62, grade(1, 0, fade(AMBER, 0.45), AMBER)); if (!there && b + label <= room + 1) say("not at GitHub", bx + b + 12, yy); } say(num(n), x + w - 18, yy, { fill: INK, align: "right" });
    spot(x, yy - f * 0.2, w, ROW(), { x: x + 8, y: yy - f * 0.18, width: w - 16, height: ROW() - 2, round: 8 }, more ? "Further projects" : p, more ? rest.map(q => q[0] + ": " + num(q[1])).slice(0, 12) : ["not on main yet: " + num(n), ...(there ? [] : ["no repository at GitHub, so nothing of it counts as on main"])]); });
}
// The line at the bottom: the keys of this view.
function foot(W, H) {
  const note = wrong || rep?.wrong || (!back && !rep && d?.failed && "Counting failed: " + d.failed) || (d?.unread?.length ? "Not read: " + d.unread.join(", ") : "");
  if (note) { if (floor) out.push(rect({ x: 0, y: H - 40, width: W, height: 40, fill: "#0d0718" })); return say(note, 20, H - 34, { fontSize: 20, fill: RED, width: W - 32, maxLines: 1 }); }
  if (floor) return;
  const all = [...(made ? [["", "made-up"]] : []), ...(rep ? [["← →", "earlier, later"], ["Backspace", "now"]] : back ? [["← →", "an hour"], ["Backspace", "now"]] : [["Enter", "why, who waits"], ["←", "an hour back"]]), ["q", "ends"]];
  let x = 20; for (const [k, name] of all) {
    const w = textWidth(k, 20, 650) + (k ? 7 : 0) + textWidth(name, 20, 400); if (x + w > W - 12) break;
    if (k) say(k, x, H - 34, { fontSize: 20, fill: BLUE, fontWeight: 650 }); say(name, x + (k ? textWidth(k, 20, 650) + 7 : 0), H - 34, { fontSize: 20, fill: DIM }); if (k) buttons.push({ x: x - 9, y: H - FOOT, width: w + 18, height: FOOT, key: { "←": "ArrowLeft", "← →": "ArrowLeft" }[k] ?? k }); x += w + 26;
  }
}

// A card over all else, in the middle. Gives where its inside begins, and how wide that is.
function over(W, H, w, h, title) {
  w = Math.min(w, W - 24); h = Math.min(h, H - 24); const x = (W - w) / 2, y = Math.max(12, (H - h) / 2.6);
  out.push(rect({ x: 0, y: 0, width: W, height: H, fill: "#07030fc8" }), rect({ x, y, width: w, height: h, radius: 16, fill: "#1b1130", stroke: PURPLE, strokeWidth: 2 }));
  say(title, x + 28, y + 22, { ...bold, fontSize: f * 1.3 }); return [x + 28, y + 28 + f * 2.2, w - 56];
}
function targetCard(W, H) {
  const line = f * 2.2, [x, y, w] = over(W, H, 620, 50 + f * 2.2 + line * 3 + f * 5.6, "Your target");
  ["Commits a day", "Rest from, hour", "Rest to, hour"].forEach((name, i) => {
    const on = form.at == i, yy = y + i * line, wide = f * 6, bx = x + w - wide; say(name, x, yy + f * 0.3, { fill: on ? INK : DIM });
    out.push(rect({ x: bx, y: yy, width: wide, height: f * 1.8, radius: 8, fill: "#ffffff0c", stroke: on ? PURPLE : "#ffffff22", strokeWidth: on ? 2 : 1 }));
    say(form.fields[i] || (i ? "none" : ""), bx + wide - 14, yy + f * 0.3, { align: "right", fill: form.fields[i] ? INK : GREY, fontWeight: on ? 650 : 400 });
  });
  const [day, a, b] = form.fields.map(v => (v == "" ? null : +v)), rest = a != null && b != null ? (((b - a) % 24) + 24) % 24 : 0;
  const says = form.wrong || (form.busy ? "Setting it" : !day ? "" : a == null && b == null ? Math.round(day / 24) + " an hour, nights count" : rest ? Math.round(day / (24 - rest)) + " an hour in the other " + (24 - rest) : "a rest needs two hours");
  say(says, x, y + line * 3 + f * 0.3, { fill: form.wrong ? RED : GREEN, width: w, maxLines: 1 }); say("It holds from now on. Earlier days keep theirs.", x, y + line * 3 + f * 1.8, { width: w, maxLines: 1 });
  say("Tab next   Enter set   Escape leave", x, y + line * 3 + f * 3.3, { fontSize: f - 2, width: w, maxLines: 1 });
}
function waitCard(W, H) {
  const now = honest(live), all = now.waits ?? [], why = now.cause_lines ?? [], i = Math.max(0, all.findIndex(a => a[0] == picked)), most = Math.max(1, Math.floor((H - 74 - f * 7 - why.length * f * 1.4) / ROW())), rows = Math.max(1, Math.min(all.length, most)), first = Math.max(0, Math.min(i - rows + 1, all.length - rows));
  let [x, y, w] = over(W, H, 760, 50 + f * 6.4 + why.length * f * 1.4 + rows * ROW(), now.cause == "Nothing" ? "Nothing holds it up" : now.cause ?? "Unknown");
  why.forEach((s, i) => say(s, x, y + i * f * 1.4, { width: w, maxLines: 1 })); y += why.length * f * 1.4 + f * 0.6; say("Waits for you", x, y, bold); y += f * 1.6;
  if (!all.length) say(now.waits ? "Nobody" : "Unknown", x, y, { fill: now.waits ? GREEN : DIM });
  all.slice(first, first + rows).forEach(([who, since, kind], k) => {
    const yy = y + k * ROW(), on = first + k == i; if (on) out.push(rect({ x: x - 12, y: yy - f * 0.22, width: w + 24, height: ROW(), radius: 8, fill: fade(PURPLE, 0.35) }));
    say(who, x, yy, { fill: INK, fontWeight: on ? 650 : 400, width: w * 0.48, maxLines: 1 }); say(kind, x + w * 0.5, yy, { fill: on ? INK : DIM, width: w * 0.28, maxLines: 1 }); say(ago(live.at - since), x + w, yy, { fill: AMBER, align: "right" });
  });
  say(all.length ? "↑ ↓ choose   Enter go there   Escape leave" : "Escape leave", x, y + rows * ROW() + f * 0.6, { fontSize: f - 2, width: w, maxLines: 1 });
}

// The report for a day, a week or a month: a picture by the charts library, and here what the hand and the keys do on it.
async function open(kind, back, quiet) {
  const mine = ++turn, W = stage.width, H = stage.height, picture = data + "/pictures/" + Date.now() + ".png"; back = Math.max(0, back);
  const before = rep?.picture ? { kind: rep.kind, back: rep.back } : {};
  if (!quiet) { rep = { ...(rep ?? {}), kind, back, busy: true, wrong: "", slow: false }; draw(); setTimeout(() => { if (mine == turn && rep?.busy) { rep.slow = true; draw(); } }, 4000); }
  try {
    const got = JSON.parse(await run({ limit: 180000 }, "python3", here + "/report.py", kind, String(back), "--png", picture, W + "x" + (H - FOOT - TOP + 8)));
    if (mine == turn && rep) { rep = { kind, back, picture, areas: got.areas, W, H }; }
  } catch (e) { if (mine == turn && rep) rep = { ...rep, ...before, busy: false, wrong: failed(e) }; }
  draw();
}
function drawReport(W, H) {
  const y0 = TOP - 8; head(W);
  if (rep.picture && rep.W == W && rep.H == H) out.push(image({ src: rep.picture, x: 0, y: y0, width: W, height: H - FOOT - y0, alpha: rep.busy ? 0.35 : 1 }));
  if (rep.busy) say("Reading the " + rep.kind, 24, H / 2 - f * 2, { align: "center", width: W - 48, fill: INK, fontSize: f * 1.3 });
  if (rep.busy && rep.slow) say("The first time it reads the last 37 days, which can take a minute", 24, H / 2, { align: "center", width: W - 48 });
  if (!rep.busy) for (const a of rep.areas ?? []) { const m = a.mark; spot(a.x, a.y + y0, a.width, a.height, m.width && m.height ? { x: m.x - 2, y: m.y + y0 - 2, width: m.width + 4, height: m.height + 4, round: 7 } : { x: m.x, y: m.y + y0 }, a.label, a.values.map(v => v.name.replace(/^(target|needed) [0-9,]+$/, "$1") + ": " + (v.value == null ? "not counted" : num(v.value)))); }
  foot(W, H);
}

// The box at the pointer, the same everywhere. It stays over all else, and glides from one place to the next.
const ring = rect({ x: 0, y: 0, width: 1, height: 1, radius: 8, fill: "#ffffff14", stroke: INK, strokeWidth: 2, visible: false }), guide = rect({ x: 0, y: 0, width: 2, height: 1, fill: "#ffffff55", visible: false }), dot = circle({ x: 0, y: 0, r: 9, fill: INK, stroke: PURPLE, strokeWidth: 3, visible: false });
const back_ = rect({ x: 0, y: 0, width: 1, height: 1, radius: 12, fill: "#1b1130f5", stroke: PURPLE, strokeWidth: 2 }), words = group({}), box = group({ x: 0, y: 0 }, [back_, words]), tip = group({ id: "tip", visible: false }, [guide, ring, dot, box]);
stage.add(tip);
let hand = null, shown = "";  // where the pointer is, and what the box says now
const inside = (a, p) => p.x >= a.x && p.x < a.x + a.width && p.y >= a.y && p.y < a.y + a.height;
function aim() {
  const s = hand && !form && picked == null ? spots.find(a => inside(a, hand)) ?? null : null, W = stage.width, H = stage.height;
  under = s; if (!s) { if (shown) { shown = ""; tip.set({ visible: false }); } return; }
  const m = s.mark, flat = !m.width, key = JSON.stringify(s); if (key == shown) return;
  const glide = shown != "", ms = 110, go = (n, to) => (glide && n.visible !== false ? n.to(to, ms, "ease-out") : n.set({ ...to, visible: true })); shown = key;
  const lines = [s.label, ...s.lines], w = Math.min(W - 16, Math.max(...lines.map((t, i) => textWidth(t, f, i ? 400 : 650))) + 36), h = lines.length * f * 1.4 + 22;
  if (words.children.length) words.remove(...words.children.slice());
  words.add(...lines.map((t, i) => text({ text: t, x: 18, y: 10 + i * f * 1.4, fontSize: f, width: w - 30, maxLines: 1, fill: i ? LILAC : INK, fontWeight: i ? 400 : 650 })));
  if (flat) { ring.set({ visible: false }); go(dot, { x: m.x, y: m.y }); } else { dot.set({ visible: false }); ring.set({ radius: m.round }); go(ring, { x: m.x, y: m.y, width: m.width, height: m.height }); }
  if (m.top != null) go(guide, { x: m.x - 1, y: m.top, height: m.bottom - m.top }); else guide.set({ visible: false });
  // Above the mark, or else below it. Beside a point, so that the line stays to be seen.
  const x = flat ? (m.x + 24 + w < W - 8 ? m.x + 24 : m.x - 24 - w) : m.x + m.width / 2 - w / 2, top = m.top != null ? m.top - 8 : m.y - h - 12;
  go(back_, { width: w, height: h }); go(box, { x: Math.max(8, Math.min(W - w - 8, x)), y: top > 4 ? top : Math.min(H - h - 8, m.y + (m.height || 0) + 12) }); tip.set({ visible: true });
}
// Both where the terminal tells the moves of the pointer and where it tells only clicks.
function moved(e) { hand = { x: e.x, y: e.y }; aim(); }
function clicked(e) { const now = back ? d : honest(d), b = !form && picked == null && buttons.find(b => inside(b, e)); if (b) pressed({ key: b.key }); else if (under?.lines && !rep && under.label == (now?.cause == "Nothing" ? "Nothing holds it up" : now?.cause)) pressed({ key: "Enter" }); else moved(e); }
function page(k) {
  if (k == "ArrowLeft" || k == "h") open(rep.kind, rep.back + 1); else if (k == "ArrowRight" || k == "l") { if (rep.back) open(rep.kind, rep.back - 1); } else if (k == "Home") open(rep.kind, 0);
  else if (k == "Escape" || k == "Backspace") view("now");
}
function view(name) { if (name != "now") return open(name, 0); turn++; rep = null; draw(); if (back) go(0); }

const FORM = 8;  // as in count.py. Numbers that an earlier version wrote are not drawn, the next count replaces them.
const FAR = 6 * 24;  // hours back. Older ones would need repositories that rest since then.
const take = s => { let n; try { n = JSON.parse(s); } catch { return; } if (n.form == FORM) { live = n; costs(); if (!back) d = n; if (rep && !rep.back && !rep.busy) open(rep.kind, 0, true); else draw(); } };
const failed = e => String(e.message ?? e).trim().split("\n").pop().replace(/^\S+ failed \(exit status: \d+\): /, "");
// One count a minute is enough, however many screens are open: what another one wrote comes by the file.
const tick = () => { if (!live || made || Date.now() / 1000 - live.at > 50) count(); };
async function count() {
  counting = true; draw();
  try { await run({ limit: 55000 }, "python3", here + "/count.py"); wrong = ""; } catch (e) { wrong = "Counting failed: " + failed(e); }
  counting = false; draw();
}
// What Claude Code and Copilot used is counted every 5 minutes, in the background, so that the first count comes to its end also when this screen ends before. cost.py sees to it that only one counts at a time, and the next count of the commits takes it up.
let paid = 0;
function costs() {
  const now = Date.now() / 1000, until = live?.cost?.until ?? live?.credits?.until; if (made || kept || strip || until == null || now - Math.max(paid, until) < 300) return;
  paid = now; run({ limit: 10000 }, "python3", here + "/cost.py", "start").catch(() => {});  // why a count failed stands in the numbers
}
// Reads 24 hours at a time, so only the first step back and each full day take some seconds.
async function go(hours) {
  if (!live || kept) return;
  if (!back) { from = live.at; past = []; }
  back = Math.max(0, Math.min(FAR, hours)); d = back ? past[back - 1] ?? d : live; draw();
  if (reading) return;
  reading = true;
  while (back && !past[back - 1]) {
    const start = from; draw();
    try { const more = JSON.parse(await run({ limit: 55000 }, "python3", here + "/count.py", "--hours", String(start - (past.length + 1) * 3600))); if (start == from) past.push(...more); }
    catch (e) { wrong = "Reading failed: " + failed(e); back = 0; }
  }
  reading = false; d = back ? past[back - 1] : live; draw();
}
async function set() {
  const [day, a, b] = form.fields, mine = form; if ((a == "") != (b == "")) { form.wrong = "a rest needs two hours"; return draw(); } if (form.busy) return; form.busy = true; draw();
  try { await run({ limit: 10000 }, "python3", here + "/count.py", "--target", day || "0", ...(a == "" ? [] : [a, b])); } catch (e) { mine.wrong = failed(e); mine.busy = false; return draw(); }
  if (form == mine) form = null; await go(0); draw(); count();
}
function typed(e) {
  const k = e.key; form.wrong = "";
  if (k == "Escape") form = null; else if (k == "Enter") return set();
  else if (k == "ArrowUp" || (k == "Tab" && e.shift)) form.at = (form.at + 2) % 3; else if (k == "ArrowDown" || k == "Tab") form.at = (form.at + 1) % 3;
  else { const i = form.at, now = form.fresh[i] && k != "Backspace" ? "" : form.fields[i]; if (k == "Backspace") form.fields[i] = now.slice(0, -1); else if (/^[0-9]$/.test(k) && now.length < (i ? 2 : 6)) form.fields[i] = now + k; else return; form.fresh[i] = false; }
  draw();
}
async function choose(k) {
  const all = live.waits ?? [], i = Math.max(0, all.findIndex(a => a[0] == picked));
  if (k == "Escape" || k == "q" || k == "Backspace") picked = null; else if (k == "ArrowDown" || k == "j") picked = all[Math.min(all.length - 1, i + 1)]?.[0] ?? ""; else if (k == "ArrowUp" || k == "k") picked = all[Math.max(0, i - 1)]?.[0] ?? "";
  else if (k == "Enter" && all.length) { const who = all[i][0]; picked = null; draw(); if (made) return; try { await run({ limit: 10000 }, "ph", "focus", who); if (floor) return quit(0); } catch (e) { wrong = "Not gone there: " + failed(e); } }
  draw();
}
function pressed(e) {
  const k = e.key, to = VIEWS.find(v => v[0] == k)?.[1]; if (form) return typed(e); if (picked != null) return choose(k);
  if (k == "q") quit(0); else if (to) { if (!kept || to == "now") view(to); } else if (rep) page(k); else if (k == "Escape" || (k == "Backspace" && (back || !floor))) go(0); else if (k == "Backspace") quit(0);
  else if (k == "ArrowLeft" || k == "h") go(back + 1); else if (k == "ArrowRight" || k == "l") go(back - 1); else if (k == "Home") go(0);
  else if (k == "t" && live) { form = { at: 0, fields: [String(live.target_day), ...(live.rest ?? ["", ""]).map(String)], fresh: [true, true, true], wrong: "" }; draw(); }
  else if (k == "Enter" && live) { picked = live.waits?.[0]?.[0] ?? ""; draw(); }
}
draw(); onFile(source, take); on("resize", () => { hand = null; draw(); if (rep) open(rep.kind, rep.back); }); on("pointermove", moved); on("click", clicked); on("key", pressed);
if (!kept && !strip) { setTimeout(tick, 100); setInterval(tick, 60000); }
