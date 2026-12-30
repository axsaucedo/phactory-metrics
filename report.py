#!/usr/bin/env python3
"""The report for a day, a week or a month, drawn by the charts of terminal-charts.

  report.py day|week|month [BACK]                    in this terminal, or as letters into a file. BACK: so many days, or weeks, earlier
  report.py day|week|month BACK --png FILE WxH       a picture, and on standard output where each mark is
  report.py day|week|month BACK --page               the numbers, as the charts take them

Each finished day is read from data/days. What is missing there is counted once, which takes some seconds.
"""
import collections, json, os, shutil, statistics, subprocess, sys, time
import count

# From CHARTS, or on the PATH, or built in a folder beside this one.
CHARTS = os.environ.get("CHARTS") or shutil.which("charts") or next((c for c in (f"{count.BESIDE}/{d}/target/release/charts" for d in ("phantom-charts", "terminal-charts")) if os.path.exists(c)), "https://github.com/axsaucedo/phantom-charts, in a folder beside this one")
SPAN = {"day": 1, "week": 7, "month": 30}
KEPT = 37  # days: a month, and the week before it


def read_days(now):
    """The last days by their midnight, today among them, the moment until which today is counted, and what could not be read."""
    days, until, unread = kept_days(now)
    for d in filter(None, days.values()):
        d["all"], d["commits"] = d["commits"], [c for c in d["commits"] if count.counts(c)]
    return days, until, unread


def kept_days(now):
    """The same with all commits, also those that are not on the main branch at GitHub."""
    today = count.midnight(now)
    days = {d: count.kept_day(d) for d in (count.midnight(today - i * count.DAY + count.HOUR) for i in range(1, KEPT))}
    kept, missing, unread = count.read(count.DATA + "/today.json"), [d for d in days if not days[d]], []
    if any(d and not d["github"] for d in days.values()) and count.hub():  # kept before GitHub was read
        names = count.names_there(count.repositories(now, KEPT + 8))
        days = {d: day if not day or day["github"] else count.follow(d, day, names) for d, day in days.items()}
    fresh = kept and kept.get("form") == count.DAY_FORM and kept["day"] == time.strftime("%Y-%m-%d", time.localtime(now)) and now - kept["until"] < 180
    if fresh and not missing:
        return days | {today: kept}, kept["until"], unread
    # Counted here: today, and once each day that is not kept yet.
    s, first = count.settings(), min([today, *missing])
    span = KEPT + 8 if first < today - 7 * count.DAY else 8
    made, unread, _ = count.commits(now, first - count.HOUR, now, span)
    ls, rows = count.sessions_now(), count.waited()
    try:
        work, _ = count.turns(now, {p["pane"] for p in ls if p["state"] == "working"} if ls else None, first - count.DAY)
    except OSError:
        work = []
        unread.append("ph's log")
    landings, project = count.to_main(first, now + 1, count.repositories(now, span)), count.coordinators(rows, ls)
    for d in [today, *missing]:
        end = now if d == today else count.midnight(d + count.DAY + count.HOUR)
        days[d] = count.day_of(d, end, s, made, work, rows, project, landings)
        if d != today and not unread:
            count.keep(d, days[d])
    return days, now, unread


def minutes(m):
    return f"{m:.0f} min" if m < 60 else f"{int(m // 60)} h {int(m % 60):02}"


def half(values):
    return minutes(statistics.median(values)) if values else "-"


def total(days):
    return sum(len(d["commits"]) for d in days)


PLACES = ("on main, pushed", "on main, not pushed", "on a side branch, pushed", "on a side branch, not pushed")


def places(commits):
    """How many of them are on each of the 4 places."""
    n = collections.Counter(c[3] for c in commits)
    return [n[k] for k in range(4)]


def by_project(days):
    n, h = collections.Counter(c[1] for d in days for c in d["commits"]), collections.Counter()
    for d in days:
        h.update(d["hours"] or {})
    return n, h


def page(kind, back, now, wide=False, roomy=True):
    days, now, unread = read_days(now)
    today = count.midnight(now)
    at = lambda i: count.midnight(today - i * count.DAY + count.HOUR)  # the midnight of i days ago
    span, live, s = SPAN[kind], back == 0, count.settings()
    these = [days.get(at(i + back * span)) for i in reversed(range(span))]
    those = [days.get(at(i + (back + 1) * span)) for i in reversed(range(span))]
    if None in these:
        sys.exit("nothing is kept of that time")
    before = those if None not in those else None
    date = lambda i, how="%-d %B": time.strftime(how, time.localtime(at(i)))
    said = {"day": "the day before", "week": "the week before", "month": "the month before"}[kind]
    hour_target = lambda d: d["target"] / (24 - ((d["rest"][1] - d["rest"][0]) % 24 if d["rest"] else 0))
    if kind == "day":
        d, begin = these[0], at(back)
        hours = range(24)
        cut = lambda d, f=lambda c: 1: [sum(f(c) for c in d["commits"] if time.localtime(c[0]).tm_hour == h) for h in hours]
        ahead = lambda v: [x if not live or h <= time.localtime(now).tm_hour else None for h, x in zip(hours, v)]
        labels, spans = [f"{h:02}" for h in hours], [f"{h:02}:00 to {(h + 1) % 24:02}:00" for h in hours]
        resting = lambda h: d["rest"] and (h - d["rest"][0]) % 24 < (d["rest"][1] - d["rest"][0]) % 24
        values, earlier = ahead(cut(d)), cut(before[0]) if before else None
        four = ahead([places(c for c in d["all"] if time.localtime(c[0]).tm_hour == h) for h in hours])
        target, name = [None if resting(h) else round(hour_target(d)) for h in hours], f"target {round(hour_target(d))}"
        sessions = ahead([*(d["sessions"] or [None] * 24), *[None] * 24][:24])
        rest = [] if not d["rest"] else [d["rest"]] if d["rest"][0] < d["rest"][1] else [r for r in ([0, d["rest"][1]], [d["rest"][0], 24]) if r[0] < r[1]]
        note, place = date(back, "%A %-d %B") + (", until " + time.strftime("%H:%M", time.localtime(now)) if live else ""), time.localtime(now).tm_hour
        each, needed, at_work = "Commits an hour", hour_target(d) / s["usual"], "Sessions at work"
    else:
        order = [i + back * span for i in reversed(range(span))]
        labels = [date(i, "%a") if kind == "week" else date(i, "%-d") if (span - 1 - k) % 5 == 0 else "" for k, i in enumerate(order)]
        spans = [date(i, "%A %-d %B") for i in order]
        values, four = [len(d["commits"]) for d in these], [places(d["all"]) for d in these]
        earlier, rest = [len(d["commits"]) for d in before] if before else None, []
        target, name = [d["target"] for d in these], "target" if len({d["target"] for d in these}) > 1 else f"target {these[-1]['target']:,}"
        passed = [(now - today) / count.HOUR if live and k == span - 1 else 24 for k in range(span)]
        sessions = [None if d["sessions"] is None else round(sum(d["sessions"][:-1] + [d["sessions"][-1] * min(1, passed[k] % 1 or 1)]) / passed[k], 1) if d["sessions"] else 0 for k, d in enumerate(these)]
        note, place = f"{date(order[0])} to {date(order[-1])}", span - 1
        each, needed, at_work = "Commits a day", hour_target(these[-1]) / s["usual"], "Sessions at work, on average"
    n, h = by_project(these)
    was = by_project(before)[0] if before else None
    # Also a project of which nothing counts yet is one that was worked on.
    of = collections.defaultdict(list)
    for c in (c for d in these for c in d["all"] if c[3] < count.APART):
        of[c[1]].append(c)
    ranked = sorted(of, key=lambda p: (-n[p], -len(of[p]), p))
    top, rest_of = ranked[:8], ranked[8:]
    pushed = bool(count.hub())
    beside = lambda k: " ".join(f"+{x:,}" for x in (k[1:] if pushed else [k[3]]))
    note_of = lambda p, k: ", ".join([*([beside(k)] if kind == "day" else []), *([f"{h[p]:.0f} h"] if h[p] >= 0.5 else [])])
    rows, row_places = [], []
    for name_, some in [*((p, [p]) for p in top), *([(f"{len(rest_of)} others", rest_of)] if rest_of else [])]:
        k = places(c for p in some for c in of[p])
        said_ = note_of(name_, k)
        row_places.append(k)
        rows.append({"name": name_, "value": sum(n[p] for p in some)} | ({"earlier": was[name_] if name_ in top else sum(was.values()) - sum(was[p] for p in top)} if before else {}) | ({"note": said_} if said_ else {}))
    made, goal = total(these), sum(d["target"] for d in these)
    under = [f"{said}: {total(before):,}", f"{made - total(before):+,}"] if before else []
    if live and before:  # what is not over is compared with the same part of the one before
        same = total(before) - sum(c[0] > at(span) + now - today for c in before[-1]["commits"])
        under = [f"{said}, until now: {same:,}", f"{made - same:+,}"]
    seen = [d for d in these if d["active"] is not None]
    active, main, asked, fixed = sum(d["active"] for d in seen), [m for d in these for m in d["to_main"]], [m for d in these for m in d["asked"]], sum(c[2] for d in these for c in d["commits"])
    whole = sum((now - today) // 60 if live and d is these[-1] else 1440 for d in seen)
    marks = {"labels": labels, "spans": spans} | ({"now": place} if live else {})
    shades = ("bright: main here; pale: side branches" if not pushed else "bright: main, pushed; middle: main, not pushed; pale: side branches" if wide else
              "bright: main, pushed; middle: main, not pushed; pale: side" if roomy else "bright: pushed; middle: not; pale: side")
    # The bar is all that was written. Its foot counts, then comes what only waits for a push, and pale what is on side branches.
    bars = {"kind": "bars", "title": each, "unit": "commits", "values": [k and sum(k) for k in four], "target": target, "target_name": name, "part": values, "part_name": PLACES[0] if pushed else "on main here", "note": shades, **marks}
    if pushed:
        bars |= {"second": [k and k[1] for k in four], "second_name": PLACES[1]}
    if earlier:
        bars |= {"earlier": earlier, "earlier_name": said}
    if rest:
        bars["rest"] = rest
    lost = h[""]
    large = {"kind": "large", "title": "Commits", "value": f"{made:,}", "of": f"of {goal:,}", "under": under, "unit": "commits", "values": values, **marks}
    line = {"kind": "line", "title": at_work, "unit": "sessions", "values": sessions, "target": round(needed, 1), "target_name": f"needed {needed:.0f}", **marks}
    projects = {"kind": "rows", "title": "Projects", "note": ("commits, hours of sessions" if kind != "day" else "+side branches, hours" if not pushed else "+main, not pushed +side, pushed +side, not pushed" + (", hours of sessions" if wide else "") if roomy else "+not pushed +side pushed +side not") + (f", {lost:.0f} h without a project" if lost >= 0.5 and wide else ""), "unit": "commits", "rows": rows} | ({"earlier_name": said} if before else {})
    # In a narrow pane two of them stand side by side with room for about 13 letters behind the number.
    hours = f"{minutes(active)} of {minutes(whole)}" if roomy else f"{active / 60:.0f} of {whole / 60:.0f} h"
    half_of = "half of " if roomy else "of "
    numbers = [{"kind": "number", "title": t, "value": v, "of": of} for t, v, of in (
        ("Somebody worked", f"{active / whole:.0%}" if whole else "-", hours if whole else "not counted"),
        ("From a commit to main", half(main), f"{half_of}{len(main):,}"),
        ("Fixes", f"{fixed / made:.0%}" if made else "-", f"{fixed:,} of {made:,}"),
        ("A question waited", half(asked), f"{half_of}{len(asked)}"))]
    # Two columns are filled in this order, and the line can grow where the rows cannot.
    charts = [large, bars, projects, line, *numbers] if wide else [large, bars, line, projects, *numbers]
    return {"title": note[0].upper() + note[1:], "note": "not read: " + ", ".join(unread) if unread else count.from_github(count.clock())["says"] if count.settings().get("github") or pushed else "", "charts": charts,
            "places": {charts.index(bars): four, charts.index(projects): row_places}}


def all_places(areas, places):
    """The box of the pointer on a bar or a project has all 4 places, which a chart itself cannot name."""
    names = PLACES if count.hub() else ("", "on main here", "", "on side branches")
    for a in areas:
        k = places.get(a["chart"], [])[a["index"]:][:1]
        if k and k[0]:
            others = [v for v in a["values"] if v["name"] != "commits" and v["name"] not in PLACES and v["name"] != "on main here"]
            a["values"] = [{"name": n, "value": v} for n, v in zip(names, k[0]) if n] + [{"name": "together", "value": sum(k[0])}] + others


if __name__ == "__main__":
    kind, *more = sys.argv[1:] or [""]
    if kind not in SPAN:
        sys.exit(__doc__)
    size = more[more.index("--png") + 2] if "--png" in more else ""
    wide = int(size.split("x")[0]) > 1500 if size else os.get_terminal_size().columns > 93 if sys.stdout.isatty() else False
    p = page(kind, int(more[0]) if more and more[0].isdigit() else 0, count.clock(), wide, not size or int(size.split("x")[0]) > 760)
    four = p.pop("places")
    if "--page" in more:
        print(json.dumps(p, indent=1))
        sys.exit()
    if not os.path.exists(CHARTS):
        sys.exit("the charts are not built: " + CHARTS)
    if size:
        picture = more[more.index("--png") + 1]
        folder = os.path.dirname(os.path.abspath(picture))
        os.makedirs(folder, exist_ok=True)
        if folder == os.path.abspath(count.DATA + "/pictures"):  # those that the screen has shown before
            for old in (f"{folder}/{f}" for f in os.listdir(folder)):
                if time.time() - os.path.getmtime(old) > 60:
                    os.remove(old)
        r = subprocess.run([CHARTS, "--png", picture, "--size", size], input=json.dumps(p), text=True, stdout=subprocess.PIPE)
        if r.returncode == 0:
            said = json.loads(r.stdout)
            all_places(said["areas"], four)
            print(json.dumps(said))
    else:
        r = subprocess.run([CHARTS], input=json.dumps(p), text=True)
    sys.exit(r.returncode)
