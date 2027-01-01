#!/usr/bin/env python3
"""The report for a day, a week or a month, drawn by the charts of terminal-charts.

  report.py day|week|month [BACK]                    in this terminal, or as letters into a file. BACK: so many days, or weeks, earlier
  report.py day|week|month BACK --png FILE WxH       a picture, and on standard output where each mark is
  report.py day|week|month BACK --page               the numbers, as the charts take them

Each finished day is read from data/days. What is missing there is counted once, which takes some seconds.
"""
import collections, json, os, shutil, statistics, subprocess, sys, time
import count, cost

# From CHARTS, or on the PATH, or built in a folder beside this one.
CHARTS = os.environ.get("CHARTS") or shutil.which("charts") or next((c for c in (f"{count.BESIDE}/{d}/target/release/charts" for d in ("phantom-charts", "terminal-charts")) if os.path.exists(c)), "https://github.com/axsaucedo/phantom-charts, in a folder beside this one")
SPAN = {"day": 1, "week": 7, "month": 30}
KEPT = 37  # days: a month, and the week before it


def read_days(now):
    """The last days by their midnight, today among them, the moment until which today is counted, and what could not be read."""
    today = count.midnight(now)
    days = {d: count.kept_day(d) for d in (count.midnight(today - i * count.DAY + count.HOUR) for i in range(1, KEPT))}
    kept, missing, unread = count.read(count.DATA + "/today.json"), [d for d in days if not days[d]], []
    fresh = kept and kept.get("form") == count.DAY_FORM and kept["day"] == time.strftime("%Y-%m-%d", time.localtime(now)) and now - kept["until"] < 180
    if fresh and not missing:
        return days | {today: kept}, kept["until"], unread
    # Counted here: today, and once each day that is not kept yet.
    s, first = count.settings(), min([today, *missing])
    span = KEPT + 8 if first < today - 7 * count.DAY else 8
    made, unread, *_ = count.commits(now, first - count.HOUR, now, span)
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
            count.save(count.day_file(d), days[d])
    return days, now, unread


def minutes(m):
    return f"{m:.0f} min" if m < 60 else f"{int(m // 60)} h {int(m % 60):02}"


def half(values):
    return minutes(statistics.median(values)) if values else "-"


def total(days):
    return sum(len(d["commits"]) for d in days)


def by_project(days):
    n, h = collections.Counter(c[1] for d in days for c in d["commits"]), collections.Counter()
    for d in days:
        h.update(d["hours"] or {})
    return n, h


def cost_of(days, now):
    """The chart of what each commit cost, day by day, or None where Claude Code keeps no records. Counted in the background, so what is there is shown at once."""
    if not os.path.isdir(cost.RECORDS):
        return None
    kept = count.read(cost.KEPT)
    if not kept or kept.get("form") != cost.FORM:
        kept = None
    if not kept or not 0 <= now - kept["until"] < 120:
        subprocess.Popen([sys.executable, count.HERE + "/cost.py"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    today, values = count.midnight(now), []
    for d in days:
        at = count.midnight(d["commits"][0][0]) if d["commits"] else None
        whole, part = (kept["days"].get(str(at)), kept["today"].get(str(at))) if kept and at else (None, None)
        usd = whole or (part if at == today or kept and at and kept["until"] >= at + count.DAY else None)
        # So many commits at least, or a day of few commits and much talk would press all others to the ground.
        n = sum(c[0] <= kept["until"] for c in d["commits"]) if kept else 0
        # A sum that is too low is no number: a model without a price, or a record that could not be read and may belong to any day that is still open.
        known = whole or kept and str(at) not in kept["unknown"] and not kept["unread"]
        values.append(round(usd / n, 2) if usd and n >= 50 and known else None)
    unknown = sorted({m for v in kept["unknown"].values() for m in v}) if kept else []
    failed = count.read(cost.FAILED)
    note = "counting failed" if failed else "counting, takes some minutes" if not kept else f"no price for {', '.join(unknown)}" if unknown else f"{kept['unread']} records not read" if kept["unread"] else time.strftime("counted until %-d %b, %H:%M", time.localtime(kept["until"])) if now - kept["until"] > 900 else "Claude's list price, no Copilot"
    hold = count.settings().get("cost")
    return {"kind": "bars", "title": "Cost for each commit, USD", "colour": "amber", "unit": "USD", "values": values, "note": note} | ({"target": float(hold), "target_name": f"hold {hold}"} if hold else {})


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
        d = these[0]
        hours = range(24)
        cut = lambda d, f=lambda c: 1: [sum(f(c) for c in d["commits"] if time.localtime(c[0]).tm_hour == h) for h in hours]
        ahead = lambda v: [x if not live or h <= time.localtime(now).tm_hour else None for h, x in zip(hours, v)]
        labels, spans = [f"{h:02}" for h in hours], [f"{h:02}:00 to {(h + 1) % 24:02}:00" for h in hours]
        resting = lambda h: d["rest"] and (h - d["rest"][0]) % 24 < (d["rest"][1] - d["rest"][0]) % 24
        values, fixes, earlier = ahead(cut(d)), ahead(cut(d, lambda c: c[2])), cut(before[0]) if before else None
        target, name = [None if resting(h) else round(hour_target(d)) for h in hours], f"target {round(hour_target(d))}"
        sessions = ahead([*(d["sessions"] or [None] * 24), *[None] * 24][:24])
        rest = [] if not d["rest"] else [d["rest"]] if d["rest"][0] < d["rest"][1] else [r for r in ([0, d["rest"][1]], [d["rest"][0], 24]) if r[0] < r[1]]
        note, place = date(back, "%A %-d %B") + (", until " + time.strftime("%H:%M", time.localtime(now)) if live else ""), time.localtime(now).tm_hour
        each, needed, at_work = "Commits an hour", hour_target(d) / s["usual"], "Sessions at work"
    else:
        order = [i + back * span for i in reversed(range(span))]
        labels = [date(i, "%a") if kind == "week" else date(i, "%-d") if (span - 1 - k) % 5 == 0 else "" for k, i in enumerate(order)]
        spans = [date(i, "%A %-d %B") for i in order]
        values, fixes = [len(d["commits"]) for d in these], [sum(c[2] for c in d["commits"]) for d in these]
        earlier, rest = [len(d["commits"]) for d in before] if before else None, []
        target, name = [d["target"] for d in these], "target" if len({d["target"] for d in these}) > 1 else f"target {these[-1]['target']:,}"
        passed = [(now - today) / count.HOUR if live and k == span - 1 else 24 for k in range(span)]
        sessions = [None if d["sessions"] is None else round(sum(d["sessions"][:-1] + [d["sessions"][-1] * min(1, passed[k] % 1 or 1)]) / passed[k], 1) if d["sessions"] else 0 for k, d in enumerate(these)]
        note, place = f"{date(order[0])} to {date(order[-1])}", span - 1
        each, needed, at_work = "Commits a day", hour_target(these[-1]) / s["usual"], "Sessions at work, on average"
    n, h = by_project(these)
    was = by_project(before)[0] if before else None
    top = [p for p, _ in n.most_common(8)]
    rows = [{"name": p, "value": n[p]} | ({"earlier": was[p]} if before else {}) | ({"note": f"{h[p]:.0f} h"} if h[p] >= 0.5 else {}) for p in top]
    if len(n) > 8:
        rows.append({"name": f"{len(n) - 8} others", "value": sum(n.values()) - sum(n[p] for p in top)} | ({"earlier": sum(was.values()) - sum(was[p] for p in top)} if before else {}))
    made, goal = total(these), sum(d["target"] for d in these)
    under = [f"{said}: {total(before):,}", f"{made - total(before):+,}"] if before else []
    if live and before:  # what is not over is compared with the same part of the one before
        same = total(before) - sum(c[0] > at(span) + now - today for c in before[-1]["commits"])
        under = [f"{said}, until now: {same:,}", f"{made - same:+,}"]
    seen = [d for d in these if d["active"] is not None]
    active, main, asked, fixed = sum(d["active"] for d in seen), [m for d in these for m in d["to_main"]], [m for d in these for m in d["asked"]], sum(c[2] for d in these for c in d["commits"])
    whole = sum((now - today) // 60 if live and d is these[-1] else 1440 for d in seen)
    marks = {"labels": labels, "spans": spans} | ({"now": place} if live else {})
    bars = {"kind": "bars", "title": each, "unit": "commits", "values": values, "target": target, "target_name": name, "part": fixes, "part_name": "of them fixes", **marks}
    if earlier:
        bars |= {"earlier": earlier, "earlier_name": said, "note": "grey: " + said}
    if rest:
        bars["rest"] = rest
    lost = h[""]
    large = {"kind": "large", "title": "Commits", "value": f"{made:,}", "of": f"of {goal:,}", "under": under, "unit": "commits", "values": values, **marks}
    line = {"kind": "line", "title": at_work, "unit": "sessions", "values": sessions, "target": round(needed, 1), "target_name": f"needed {needed:.0f}", **marks}
    projects = {"kind": "rows", "title": "Projects", "note": "commits, hours of sessions" + (f", {lost:.0f} h without a project" if lost >= 0.5 and wide else ""), "unit": "commits", "rows": rows} | ({"earlier_name": said} if before else {})
    # In a narrow pane two of them stand side by side with room for about 13 letters behind the number.
    hours = f"{minutes(active)} of {minutes(whole)}" if roomy else f"{active / 60:.0f} of {whole / 60:.0f} h"
    half_of = "half of " if roomy else "of "
    numbers = [{"kind": "number", "title": t, "value": v, "of": of} for t, v, of in (
        ("Somebody worked", f"{active / whole:.0%}" if whole else "-", hours if whole else "not counted"),
        ("From a commit to main", half(main), f"{half_of}{len(main):,}"),
        ("Fixes", f"{fixed / made:.0%}" if made else "-", f"{fixed:,} of {made:,}"),
        ("A question waited", half(asked), f"{half_of}{len(asked)}"))]
    paid = cost_of(these, now) if kind != "day" else None
    bars = [paid | marks, bars] if paid else [bars]
    # Two columns are filled in this order, and the line can grow where the rows cannot.
    charts = [large, *bars, projects, line, *numbers] if wide else [large, *bars, line, projects, *numbers]
    return {"title": note[0].upper() + note[1:], "note": "not read: " + ", ".join(unread) if unread else count.read(cost.FAILED) or "" if paid else "", "charts": charts}


if __name__ == "__main__":
    kind, *more = sys.argv[1:] or [""]
    if kind not in SPAN:
        sys.exit(__doc__)
    size = more[more.index("--png") + 2] if "--png" in more else ""
    wide = int(size.split("x")[0]) > 1500 if size else os.get_terminal_size().columns > 93 if sys.stdout.isatty() else False
    p = page(kind, int(more[0]) if more and more[0].isdigit() else 0, count.clock(), wide, not size or int(size.split("x")[0]) > 760)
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
        r = subprocess.run([CHARTS, "--png", picture, "--size", size], input=json.dumps(p), text=True)
    else:
        r = subprocess.run([CHARTS], input=json.dumps(p), text=True)
    sys.exit(r.returncode)
