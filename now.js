// How the factory does now. Counts once a minute with count.py and draws what that wrote.
//   e2d now.js              live
//   e2d now.js FILE ground  one file of numbers, on a dark ground, for the pictures of the checks
const INK = "#f1eaff", DIM = "#8f8aa3", CARD = "#a870ff12", EDGE = "#a870ff26", GRID = "#ffffff12";
const RED = "#ff5e87", PURPLE = "#a870ff", AMBER = "#ffb454", GREEN = "#2ee6a0", GREY = "#8f8aa3";
const COLOUR = { "On target": GREEN, "Nearly": AMBER, "Behind": RED, "Stopped": RED, "Unknown": GREY };
const kept = args.find(a => a.endsWith(".json")), from = kept ?? here + "/data/now.json";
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

let d = null, wrong = "";
function draw() {
  const W = stage.width, H = stage.height, w = W - 32, out = [], right = { align: "right" }, bold = { fill: INK, fontWeight: 650 };
  const say = (s, x, y, o = {}) => out.push(text({ text: String(s), x, y, fontSize: 22, fill: DIM, ...o }));
  const card = (x, y, ww, h, fill = CARD, stroke = EDGE) => out.push(rect({ x, y, width: ww, height: h, radius: 14, fill, stroke, strokeWidth: 1 }));
  const show = () => { const old = stage.children.slice(); stage.add(...out); if (old.length) stage.remove(...old); };
  say("Phactory Metrics", 20, 12, { fontSize: 26, fontWeight: 700, fill: INK });
  if (!d) { say(wrong || "Counting. The first time takes about 15 seconds.", 20, 64, { width: w, fill: wrong ? RED : DIM }); return show(); }
  const old = !kept && Date.now() / 1000 - d.at > 180;
  say((old ? "not new, from " : "now, ") + clock(d.at), W - 20, 14, { ...right, fill: old ? RED : DIM });

  const c = COLOUR[d.word], known = d.last != null;
  card(16, 56, w, 262, fade(c, 0.09), fade(c, 0.4));
  say(d.word, 34, 64, { fontSize: 66, fontWeight: 700, fill: c });
  if (known) {
    say(d.last, W - 34, 64, { fontSize: 66, fontWeight: 700, fill: INK, ...right });
    say("commits in the last 60 minutes", 34, 146, { fill: INK }); say("target " + d.target_hour, W - 34, 146, right);
    out.push(rect({ x: 34, y: 184, width: w - 36, height: 20, radius: 7, fill: "#ffffff10" }));
    if (d.last) out.push(rect({ x: 34, y: 184, width: Math.max(8, (w - 36) * Math.min(1, d.last / d.target_hour)), height: 20, radius: 7, fill: grade(1, 0, fade(c, 0.55), c) }));
    [["The hour before", d.before, d.before_says], ["Yesterday at this time", d.yesterday, d.yesterday_says]].forEach(([a, n, [s, way]], i) => {
      const y = 218 + i * 44; say(a, 34, y); say(num(n), 350, y, { ...bold, ...right }); say(s, 376, y, { fill: way < 0 ? RED : way > 0 ? GREEN : DIM });
    });
  } else say(d.why, 34, 150, { width: w - 36, fill: INK });

  const good = d.cause == "Nothing", cc = good ? GREEN : d.cause == "Unknown" || !d.cause ? GREY : AMBER;
  card(16, 332, w, 178, fade(cc, 0.07), fade(cc, 0.35));
  say("What holds it up", 34, 344); say(d.cause ?? "Unknown", 34, 374, { fontSize: 32, fontWeight: 700, fill: cc });
  (d.cause_lines ?? []).slice(0, 3).forEach((s, i, all) => say(s, 34, 416 + i * (all.length > 2 ? 29 : 36), { fill: INK, width: w - 36, maxLines: 1 }));
  if (!known) return show();

  // The chart takes what the others leave. In a low pane the projects go first, one by one.
  let rows = d.projects.length; const list = () => (rows ? 64 + rows * 37 + 14 : 0), room = () => H - 524 - 14 - 212 - list() - 40;
  while (rows && room() < 220) rows = rows > 3 ? rows - 1 : 0;
  const h = Math.max(160, room()), y0 = 524, x0 = 78, x1 = W - 34, t = y0 + 62, b = y0 + h - 42;
  const top = Math.max(d.target_hour, ...d.pace, ...d.pace_yesterday) * 1.1, X = q => x0 + (q / 96) * (x1 - x0), Y = v => b - (v / top) * (b - t);
  card(16, y0, w, h); say("Pace over the day", 34, y0 + 12, bold); say("grey: yesterday", W - 34, y0 + 12, right);
  const step = [10, 20, 50, 100, 200, 500, 1000].find(s => top / s <= (h > 300 ? 5 : 3)) ?? 2000;
  for (let v = 0; v <= top; v += step) { out.push(line({ x1: x0, x2: x1, y1: Y(v), y2: Y(v), stroke: v ? GRID : "#ffffff2e", strokeWidth: 1 })); say(num(v), x0 - 12, Y(v) - 15, { fontSize: 20, ...right }); }
  for (let i = 0; i <= 24; i += 3) say(two(i), X(i * 4), b + 8, { fontSize: 20, align: "center" });
  out.push(path({ d: curve(d.pace_yesterday.map((v, i) => [X(i), Y(v)])), stroke: "#8f8aa388", strokeWidth: 2 }));
  const pts = d.pace.map((v, i) => [X(i == d.pace.length - 1 ? d.pace_ends : i), Y(v)]).filter((p, i, all) => !i || p[0] - all[i - 1][0] > 0.01), p = pts[pts.length - 1];
  if (pts.length > 1) { const s = curve(pts); out.push(path({ d: s + "L" + [p[0], b] + "L" + [x0, b] + "Z", fill: grade(0, 1, fade(PURPLE, 0.42), fade(PURPLE, 0.01)) }), path({ d: s, stroke: PURPLE, strokeWidth: 3.5, glow: { size: 10, color: PURPLE, strength: 0.35 } })); }
  out.push(line({ x1: x0, x2: x1, y1: Y(d.target_hour), y2: Y(d.target_hour), stroke: GREEN, strokeWidth: 2, dash: [8, 6] })); say("target " + d.target_hour, x0 + 8, Y(d.target_hour) - 32, { fontSize: 20, fill: GREEN });
  out.push(circle({ x: p[0], y: p[1], r: 13, fill: fade(PURPLE, 0.3) }), circle({ x: p[0], y: p[1], r: 7, fill: INK, stroke: PURPLE, strokeWidth: 3 }));

  const sw = (w - 14) / 2, y1 = y0 + h + 14, goal = "of " + num(d.target_day);
  [["Today so far", num(d.today), goal], ["By midnight, at this pace", num(d.by_midnight), goal], ["A session makes", d.each ?? "-", "an hour, usually " + d.usual], ["Fixes in this hour", d.last ? Math.round((d.fixes / d.last) * 100) + "%" : "-", d.fixes + " of " + d.last]].forEach(([a, n, o], i) => {
    const x = 16 + (i % 2) * (sw + 14), y = y1 + (i >> 1) * 106; card(x, y, sw, 92);
    say(a, x + 18, y + 9, { width: sw - 30, maxLines: 1 }); say(n, x + 17, y + 34, { fontSize: 40, fontWeight: 700, fill: INK }); const at = 27 + textWidth(String(n), 40, 700); say(o, x + at, y + 51, { width: Math.max(30, sw - at - 12), maxLines: 1 });
  });

  const y2 = y1 + 212;
  if (rows) {
    card(16, y2, w, 64 + rows * 37); say("Projects in this hour", 34, y2 + 12, bold); say("commits", W - 34, y2 + 12, right);
    const wide = Math.min(w * 0.36, 230), full = w - wide - 100;
    d.projects.slice(0, rows).forEach(([n, v], i) => {
      const y = y2 + 54 + i * 37; say(n, 34, y, { fill: "#bbb5cc", width: wide - 10, maxLines: 1 });
      out.push(rect({ x: 34 + wide, y: y + 5, width: full, height: 19, radius: 6, fill: "#ffffff08" }), rect({ x: 34 + wide, y: y + 5, width: Math.max(8, (full * v) / d.projects[0][1]), height: 19, radius: 6, fill: grade(1, 0, fade(PURPLE, 0.55), PURPLE) }));
      say(num(v), W - 34, y, { fill: INK, ...right });
    });
  }
  const note = wrong || (d.unread.length ? "Not read: " + d.unread.join(", ") : ""); say(note || "q ends", 20, H - 32, { fontSize: 20, fill: note ? RED : DIM, width: w, maxLines: 1 });
  show();
}

const take = s => { try { d = JSON.parse(s); } catch { return; } draw(); };
async function count() {
  try { await run({ limit: 55000 }, "python3", here + "/count.py"); wrong = ""; } catch (e) { wrong = "Counting failed: " + String(e.message ?? e).trim().split("\n").pop(); }
  draw();
}
draw(); onFile(from, take); on("resize", draw);
if (!kept) { count(); setInterval(count, 60000); }
on("key", e => { if (e.key == "q" || e.key == "Escape") quit(0); });
