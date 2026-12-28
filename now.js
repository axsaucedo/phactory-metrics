// How the factory does now. Counts once a minute with count.py and draws what that wrote.
//   e2d now.js              live
//   e2d now.js FILE         one file of numbers
//   ground                  on a dark ground, for pictures
//   floor                   as a screen of the Phactory Floor: Backspace leads back to it
//   data=FOLDER demo        with made-up numbers, whose clock stands still
const INK = "#f1eaff", DIM = "#8f8aa3", CARD = "#a870ff12", EDGE = "#a870ff26", GRID = "#ffffff12";
const RED = "#ff5e87", PURPLE = "#a870ff", AMBER = "#ffb454", GREEN = "#2ee6a0", GREY = "#8f8aa3", BLUE = "#00b0ff";
const LILAC = "#bbb5cc";
const COLOUR = { "On target": GREEN, "Nearly": AMBER, "Behind": RED, "Stopped": RED, "Resting": BLUE, "Unknown": GREY };
const kept = args.find(a => a.endsWith(".json")), data = args.find(a => a.startsWith("data="))?.slice(5) ?? here + "/data", source = kept ?? data + "/now.json";
const made = args.includes("demo"), floor = args.includes("floor");
stage.background = args.includes("ground") ? "#0d0718" : "#0d071800";

const fade = (c, a) => c.slice(0, 7) + Math.round(a * 255).toString(16).padStart(2, "0");
const grade = (x2, y2, a, b) => ({ type: "linear", x1: 0, y1: 0, x2, y2, stops: [[0, a], [1, b]] });
const num = v => v.toLocaleString("en-US"), two = v => String(v).padStart(2, "0");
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

// Each part draws itself into the place that it is given.
function gauge(x, y, w, h) {
  const c = COLOUR[d.word], known = d.last != null, thick = 24, side = textWidth("slower by 100%", f, 400) + textWidth("125", f, 650) + 56;
  const r = Math.min((h - 40 - thick) / 1.55, (w - side) / 2 - thick - 20);
  const cx = x + 26 + thick + r, cy = y + (h - 1.55 * r - thick) / 2 + r + thick, full = d.target_hour * 1.25, at = v => 150 + 240 * Math.min(1, v / full);
  const arcs = (r, a, b, stroke, strokeWidth) => out.push(arc({ x: cx, y: cy, r, start: a, end: b, stroke, strokeWidth }));
  card(x, y, w, h, fade(c, 0.09), fade(c, 0.4));
  arcs(r, 150, 390, "#ffffff14", thick);
  // The thin line outside says where each word begins. In a rest nothing is judged.
  if (d.word != "Resting") { arcs(r + thick / 2 + 7, 150, at(0.8 * d.target_hour) - 0.8, fade(RED, 0.6), 4); arcs(r + thick / 2 + 7, at(0.8 * d.target_hour), at(d.target_hour) - 0.8, fade(AMBER, 0.7), 4); arcs(r + thick / 2 + 7, at(d.target_hour), 390, fade(GREEN, 0.8), 4); }
  if (d.last) arcs(r, 150, at(d.last), c, thick);
  const a = at(d.target_hour) * Math.PI / 180, on = r => [cx + r * Math.cos(a), cy + r * Math.sin(a)], [x1, y1] = on(r - thick / 2 - 6), [x2, y2] = on(r + thick / 2 + 12), [x3, y3] = on(r + thick / 2 + 20);
  out.push(line({ x1, y1, x2, y2, stroke: GREEN, strokeWidth: 5 })); say(d.target_hour, x3, y3 - f * 0.75, { fill: GREEN, fontWeight: 650 });
  const mid = { align: "center" }, big = r * (d.last > 999 ? 0.5 : 0.62), word = r * 0.3;
  if (known) say(num(d.last), cx, cy - r * 0.62, { ...mid, fontSize: big, fontWeight: 700, fill: INK });
  say(d.word, cx, cy + (known ? r * 0.08 : -word * 0.6), { ...mid, fontSize: word, fontWeight: 700, fill: c });
  if (known) say("commits in 60 minutes", cx, cy + r * 0.55 - f * 0.75, { ...mid, fontSize: f - 4 });
  const sx = cx + r + thick / 2 + 34 + textWidth(String(d.target_hour), f, 650), sw = x + w - 14 - sx;
  if (!known) return say(d.why, sx, y + 30, { width: sw, fill: INK });
  [["Hour before", d.before, d.before_says], ["Yesterday", d.yesterday, d.yesterday_says]].forEach(([a, n, [s, way]], i) => {
    const yy = y + h / 2 + (i ? f * 0.7 : -f * 5.2); say(a, sx, yy, { width: sw, maxLines: 1 }); say(num(n), sx, yy + f * 1.25, { fontSize: f * 1.6, fontWeight: 700, fill: INK });
    say(s, sx, yy + f * 3.25, { fill: way < 0 ? RED : way > 0 ? GREEN : DIM, width: sw, maxLines: 1 });
  });
}
const causes = () => (d.cause_lines ?? []).slice(0, 3);
function cause(x, y, w) {
  const c = d.cause == "Nothing" ? GREEN : d.cause == "Unknown" || !d.cause ? GREY : AMBER;
  card(x, y, w, causeHeight(), fade(c, 0.07), fade(c, 0.35));
  say("What holds it up", x + 18, y + 12); say(d.cause ?? "Unknown", x + 18, y + 12 + f * 1.4, { fontSize: f * 1.45, fontWeight: 700, fill: c });
  causes().forEach((s, i) => say(s, x + 18, y + 12 + f * (3.4 + i * 1.45), { fill: INK, width: w - 36, maxLines: 1 }));
}
const causeHeight = () => 24 + f * (3.4 + causes().length * 1.45);
function tiles(x, y, w, h) {
  const tw = (w - 14) / 2, th = (h - 14) / 2, goal = "of " + num(d.target_day), size = f * 1.8;
  [["Today so far", num(d.today), goal], ["By midnight, at this pace", num(d.by_midnight), goal], ["A session makes", d.each ?? "-", "an hour, usually " + d.usual], ["Fixes in this hour", d.last ? Math.round((d.fixes / d.last) * 100) + "%" : "-", d.fixes + " of " + num(d.last)]].forEach(([a, n, o], i) => {
    const tx = x + (i % 2) * (tw + 14), ty = y + (i >> 1) * (th + 14), at = 27 + textWidth(String(n), size, 700); card(tx, ty, tw, th);
    say(a, tx + 18, ty + 9, { width: tw - 30, maxLines: 1 }); say(n, tx + 17, ty + 9 + f * 1.2, { fontSize: size, fontWeight: 700, fill: INK }); say(o, tx + at, ty + 9 + f * 1.98, { width: Math.max(30, tw - at - 12), maxLines: 1 });
  });
}
// The day from left to right, and the lines over it: [values, colour, is it the main one].
function chart(x, y, w, h, lines, goal, name) {
  const small = f - 2, x0 = x + 24 + textWidth("200", small, 400), x1 = x + w - 22, t = y + f * 2.8, b = y + h - f * 1.9;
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
  out.push(line({ x1: x0, x2: x1, y1: Y(goal), y2: Y(goal), stroke: GREEN, strokeWidth: 2, dash: [8, 6] })); say(name, x0 + 8, Y(goal) - small * 1.55, { fontSize: small, fill: GREEN });
}
function pace(x, y, w, h) { card(x, y, w, h); heading("Pace over the day", "grey: yesterday", x, y, w); chart(x, y, w, h, [[d.pace_yesterday, GREY, false, true], [d.pace, PURPLE, true]], d.target_full, "target " + d.target_full); }
function sessions(x, y, w, h) {
  card(x, y, w, h); heading("Sessions", "", x, y, w);
  const now = a => a[a.length - 1], parts = [["at work", d.at_work, PURPLE], ["wait for you", d.waiting, AMBER]].filter(p => p[1]);
  let right = x + w - 18; for (const [name, , c] of parts.slice().reverse()) { say(name, right, y + 12, { align: "right", fill: c }); right -= textWidth(name, f, 400) + 24; }
  chart(x, y, w, h, parts.slice().reverse().map(([, v, c]) => [v, c, c == PURPLE]), d.needed, "needed " + Math.round(d.needed));
}
const ROW = () => f * 1.7, HEAD = () => f * 2.5, listed = n => HEAD() + n * ROW() + 10, rowsIn = h => Math.floor((h - HEAD() - 10) / ROW() + 0.01);
function waits(x, y, w, h) {
  const all = d.waits, rows = all.slice(0, rowsIn(h)); card(x, y, w, h, all.length ? fade(AMBER, 0.07) : CARD, all.length ? fade(AMBER, 0.35) : EDGE);
  heading(back ? "Waited for you" : "Waits for you", all.length > rows.length ? "the longest " + rows.length + " of " + all.length : all.length ? "the longest first" : "", x, y, w);
  if (!all.length) say("Nobody", x + 18, y + HEAD(), { fill: GREEN });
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
  });
}

// One column: what matters least goes first when it is too low, and lists and charts take what is left.
function column(parts, x, w, top, bottom) {
  let on = parts.filter(Boolean); const need = () => on.reduce((s, p) => s + p.least + 14, -14);
  while (on.length > 1 && need() > bottom - top) { const last = Math.max(...on.map(p => p.rank)); on = on.filter(p => p.rank != last); }
  let left = Math.max(0, bottom - top - need()); const h = on.map(p => p.least);
  on.forEach((p, i) => { if (p.rows) { const more = Math.min(left, Math.floor(Math.min(left, p.rows - h[i]) / ROW()) * ROW()); if (more > 0) { h[i] += more; left -= more; } } });
  for (const share of ["grows", "last"]) { const takes = on.map((p, i) => i).filter(i => (share == "last" ? i == on.length - 1 && on[i].fills : on[i].grows)); const each = left / takes.length; for (const i of takes) { const more = Math.min(each, (on[i].most ?? 1e9) - h[i]); if (more > 0) { h[i] += more; left -= more; } } }
  let y = top; on.forEach((p, i) => { p.draw(x, y, w, h[i]); y += h[i] + 14; });
}
function draw() {
  const W = stage.width, H = stage.height, cols = W >= 2000 ? 3 : W >= 1300 ? 2 : 1; out = []; f = cols == 3 ? 25 : 22;
  const show = () => { const old = stage.children.slice(); stage.add(...out); if (old.length) stage.remove(...old); };
  if (rep) { drawReport(W, H); return show(); }
  say("Phactory Metrics", 20, 12, { fontSize: 26, fontWeight: 700, fill: INK });
  if (!d) { say(wrong || "Counting. The first time takes about 15 seconds.", 20, 64, { width: W - 32, fill: wrong ? RED : DIM }); return show(); }
  const old = !kept && !made && Date.now() / 1000 - d.at > 180, known = d.last != null;
  const when = new Date(d.at * 1000), today = when.toDateString() == new Date(live.at * 1000).toDateString();
  if (back) say((reading ? "reading, " : "") + back + (back == 1 ? " hour back, " : " hours back, ") + (reading ? clock(from - back * 3600) : (today ? "" : when.toDateString().slice(0, 3) + " ") + clock(d.at)), W - 20, 14, { align: "right", fill: BLUE, fontWeight: 650 });
  else say((!old ? "now, " : counting ? "counting, these are from " : "not new, from ") + clock(d.at), W - 20, 14, { align: "right", fill: old && !counting ? RED : DIM });
  const lines = (n, least) => ({ least: listed(Math.max(1, Math.min(n, least))), rows: listed(Math.max(1, n)) });
  const P = {
    gauge: { rank: 0, least: 330, most: 520, grows: cols > 1, draw: gauge }, cause: { rank: 1, least: causeHeight(), draw: cause },
    waits: d.waits && { rank: 2, ...lines(d.waits.length, H > 1200 ? 3 : 2), draw: waits }, pace: known && { rank: 3, least: H > 1200 ? 230 : 170, grows: true, draw: pace },
    tiles: known && { rank: 4, least: f * 8.4 + 14, draw: tiles }, projects: known && { rank: 5, ...lines(d.projects.length, 3), fills: true, draw: projects },
    sessions: d.at_work && { rank: 6, least: 230, grows: true, draw: sessions }, landed: known && { rank: 7, ...lines(d.landed.length, 3), fills: true, draw: landed },
  };
  const order = { 1: [["gauge", "cause", "waits", "pace", "tiles", "projects", "sessions", "landed"]], 2: [["gauge", "cause", "tiles", "projects"], ["waits", "pace", "sessions", "landed"]], 3: [["gauge", "cause", "tiles", "projects"], ["pace", "sessions"], ["waits", "landed"]] }[cols];
  const parts = { 1: [1], 2: [0.46, 0.54], 3: [0.295, 0.385, 0.32] }[cols], room = W - 32 - (cols - 1) * 14; let x = 16;
  order.forEach((names, i) => { column(names.map(n => P[n]), x, room * parts[i], 56, H - 44); x += room * parts[i] + 14; });
  const note = wrong || (d.unread.length ? "Not read: " + d.unread.join(", ") : ""); if (note) say(note, 20, H - 34, { fontSize: 20, fill: RED, width: W - 32, maxLines: 1 });
  else keys(back ? [["← →", "an hour"], ["Backspace", "now"], ...ends()] : [...REPORTS, ["t", "target"], ...(W < 900 ? [] : [["←", "an hour back"], ["Enter", "who waits"]]), ...ends(floor && "Backspace")]);
  if (form) targetCard(W, H); else if (picked != null) waitCard(W, H);
  show();
}

// The line at the bottom: each key, and what it does here.
const REPORTS = [["d", "day"], ["w", "week"], ["m", "month"]], ends = leads => (leads ? [[leads, "the Floor"]] : floor ? [] : [["q", "ends"]]);
function keys(all) {
  const list = made ? [["", "made-up numbers"], ...all] : all;
  out.push(text({ x: 20, y: stage.height - 34, fontSize: 20, width: stage.width - 32, maxLines: 1, text: list.flatMap(([k, says], i) => [{ text: (i ? "     " : "") + k, fill: INK, fontWeight: 650 }, { text: " " + says, fill: DIM }]) }));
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
  const says = form.wrong || (!day ? "" : a == null && b == null ? Math.round(day / 24) + " an hour, nights count" : rest ? Math.round(day / (24 - rest)) + " an hour in the other " + (24 - rest) : "a rest needs two hours");
  say(says, x, y + line * 3 + f * 0.3, { fill: form.wrong ? RED : GREEN, width: w, maxLines: 1 }); say("It holds from now on. Earlier days keep theirs.", x, y + line * 3 + f * 1.8, { width: w, maxLines: 1 });
  say("Tab next   Enter set   Escape leave", x, y + line * 3 + f * 3.3, { fontSize: f - 2, width: w, maxLines: 1 });
}
function waitCard(W, H) {
  const all = live.waits ?? [], i = Math.max(0, all.findIndex(a => a[0] == picked)), most = Math.max(1, Math.floor((H - 74 - f * 4.4) / ROW())), rows = Math.max(1, Math.min(all.length, most)), first = Math.max(0, Math.min(i - rows + 1, all.length - rows));
  const [x, y, w] = over(W, H, 760, 50 + f * 4.4 + rows * ROW(), "Waits for you");
  if (!all.length) say("Nobody", x, y, { fill: GREEN });
  all.slice(first, first + rows).forEach(([who, since, kind], k) => {
    const yy = y + k * ROW(), on = first + k == i; if (on) out.push(rect({ x: x - 12, y: yy - f * 0.22, width: w + 24, height: ROW(), radius: 8, fill: fade(PURPLE, 0.35) }));
    say(who, x, yy, { fill: INK, fontWeight: on ? 650 : 400, width: w * 0.48, maxLines: 1 }); say(kind, x + w * 0.5, yy, { fill: on ? INK : DIM, width: w * 0.28, maxLines: 1 }); say(ago(live.at - since), x + w, yy, { fill: AMBER, align: "right" });
  });
  say(all.length ? "↑ ↓ choose   Enter go there   Escape leave" : "Escape leave", x, y + rows * ROW() + f * 0.6, { fontSize: f - 2, width: w, maxLines: 1 });
}

// The report for a day, a week or a month: a picture by the charts library, and here what the hand and the keys do on it.
const foot = 40;
async function open(kind, back, quiet) {
  const mine = ++turn, W = stage.width, H = stage.height, picture = data + "/pictures/" + Date.now() + ".png"; back = Math.max(0, back);
  const before = rep?.picture ? { kind: rep.kind, back: rep.back } : {};
  if (!quiet) { rep = { ...(rep ?? {}), kind, back, busy: true, wrong: "", slow: false }; under = null; draw(); setTimeout(() => { if (mine == turn && rep?.busy) { rep.slow = true; draw(); } }, 4000); }
  try {
    const got = JSON.parse(await run({ limit: 180000 }, "python3", here + "/report.py", kind, String(back), "--png", picture, W + "x" + (H - foot)));
    if (mine == turn && rep) { rep = { kind, back, picture, areas: got.areas, W, H }; under = null; }
  } catch (e) { if (mine == turn && rep) rep = { ...rep, ...before, busy: false, wrong: failed(e) }; }
  draw();
}
function drawReport(W, H) {
  if (rep.picture && rep.W == W && rep.H == H) out.push(image({ src: rep.picture, x: 0, y: 0, width: W, height: H - foot, alpha: rep.busy ? 0.35 : 1 }));
  if (rep.busy) say("Reading the " + rep.kind, 24, H / 2 - f * 2, { align: "center", width: W - 48, fill: INK, fontSize: f * 1.3 });
  if (rep.busy && rep.slow) say("The first time it reads the last 37 days, which can take a minute", 24, H / 2, { align: "center", width: W - 48 });
  if (rep.wrong) say(rep.wrong, 20, H - 34, { fontSize: 20, fill: RED, width: W - 32, maxLines: 1 });
  else keys([...REPORTS, ["← →", "earlier, later"], ["Backspace", "now"], ...ends()]);
  if (!under || rep.busy) return;
  const m = under.mark, lines = [under.label, ...under.values.map(v => v.name.replace(/^(target|needed) [0-9,]+$/, "$1") + ": " + (v.value == null ? "not counted" : num(v.value)))], w = Math.max(...lines.map(s => textWidth(s, f, 650))) + 36, h = lines.length * f * 1.4 + 22;
  if (m.width && m.height) out.push(rect({ x: m.x - 2, y: m.y - 2, width: m.width + 4, height: m.height + 4, radius: 7, fill: "#ffffff22", stroke: INK, strokeWidth: 2 })); else out.push(circle({ x: m.x, y: m.y, r: 9, fill: INK, stroke: PURPLE, strokeWidth: 3 }));
  const x = Math.max(8, Math.min(W - w - 8, m.x + m.width / 2 - w / 2)), y = m.y - h - 16 > 4 ? m.y - h - 16 : Math.min(H - h - 8, m.y + m.height + 16);
  out.push(rect({ x, y, width: w, height: h, radius: 12, fill: "#1b1130f5", stroke: PURPLE, strokeWidth: 2 })); lines.forEach((s, i) => say(s, x + 18, y + 10 + i * f * 1.4, { fill: i ? LILAC : INK, fontWeight: i ? 400 : 650 }));
}
// Both where the terminal tells the moves of the hand and where it tells only clicks.
function hand(e) {
  if (!rep?.areas || rep.busy) return; const a = rep.areas.find(a => e.x >= a.x && e.x <= a.x + a.width && e.y >= a.y && e.y <= a.y + a.height) ?? null;
  if (a != under) { under = a; draw(); }
}
function page(k) {
  const go = { d: "day", w: "week", m: "month" }[k];
  if (go) open(go, 0); else if (k == "ArrowLeft" || k == "h") open(rep.kind, rep.back + 1); else if (k == "ArrowRight" || k == "l") { if (rep.back) open(rep.kind, rep.back - 1); } else if (k == "Home") open(rep.kind, 0);
  else if (k == "Escape" || k == "Backspace") { turn++; rep = under = null; draw(); }
}

const FORM = 3;  // as in count.py. Numbers that an earlier version wrote are not drawn, the next count replaces them.
const FAR = 6 * 24;  // hours back. Older ones would need repositories that rest since then.
const take = s => { let n; try { n = JSON.parse(s); } catch { return; } if (n.form == FORM) { live = n; if (!back) d = n; if (rep && !rep.back && !rep.busy && !under) open(rep.kind, 0, true); else draw(); } };
const failed = e => String(e.message ?? e).trim().split("\n").pop().replace(/^\S+ failed \(exit status: \d+\): /, "");
// One count a minute is enough, however many screens are open: what another one wrote comes by the file.
const tick = () => { if (!live || made || Date.now() / 1000 - live.at > 50) count(); };
async function count() {
  counting = true; draw();
  try { await run({ limit: 55000 }, "python3", here + "/count.py"); wrong = ""; } catch (e) { wrong = "Counting failed: " + failed(e); }
  counting = false; draw();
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
  const [day, a, b] = form.fields, mine = form; if ((a == "") != (b == "")) { form.wrong = "a rest needs two hours"; return draw(); }
  try { await run({ limit: 10000 }, "python3", here + "/count.py", "--target", day || "0", ...(a == "" ? [] : [a, b])); } catch (e) { mine.wrong = failed(e); return draw(); }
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
draw(); onFile(source, take); on("resize", () => { draw(); if (rep) open(rep.kind, rep.back); }); on("pointermove", hand); on("click", hand);
if (!kept) { setTimeout(tick, 100); setInterval(tick, 60000); }
on("key", e => {
  const k = e.key; if (form) return typed(e); if (picked != null) return choose(k);
  if (k == "q") quit(0); else if (rep) page(k); else if (!kept && "dwm".includes(k)) open({ d: "day", w: "week", m: "month" }[k], 0); else if (k == "Escape" || (k == "Backspace" && (back || !floor))) go(0); else if (k == "Backspace") quit(0);
  else if (k == "ArrowLeft" || k == "h") go(back + 1); else if (k == "ArrowRight" || k == "l") go(back - 1); else if (k == "Home") go(0);
  else if (k == "t" && live) { form = { at: 0, fields: [String(live.target_day), ...(live.rest ?? ["", ""]).map(String)], fresh: [true, true, true], wrong: "" }; draw(); }
  else if (k == "Enter" && live) { picked = live.waits?.[0]?.[0] ?? ""; draw(); }
});
