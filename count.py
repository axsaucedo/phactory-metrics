#!/usr/bin/env python3
"""Counts how the factory does now, from git and ph's log. Writes data/now.json, which now.js shows, and keeps each finished day.

  count.py            count, write data/now.json and the days that are missing
  count.py --at SEC   the same for an earlier moment, printed and not written

Of sessions it reads only times, states and names, never what was said.
"""
import bisect, collections, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("METRICS_WORK", os.path.expanduser("~/Programming"))
PH = os.environ.get("METRICS_PH", os.path.expanduser("~/.ph"))
DATA = os.environ.get("METRICS_DATA", HERE + "/data")
SKIP = {".git", "tmp", "node_modules", "target", ".venv", "venv", "deps", "worktrees"}
SHOWN = {"agentic-multiplexer": "ph"}
HOUR, DAY = 3600, 86400


def git(where, *args):
    # By its own folder, or git would answer for a repository further up when this one is broken.
    r = subprocess.run(["git", "--git-dir", where + "/.git", *args], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else None


def save(path, what):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(f"{path}.{os.getpid()}", "w") as f:
        json.dump(what, f)
    os.replace(f.name, path)  # whoever reads it never sees half a file


def read(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def repositories(now):
    """Those with a commit in the last 7 days. Looking through all folders takes seconds, so once an hour is enough."""
    kept = read(DATA + "/repositories.json")
    if kept and kept["work"] == WORK and 0 <= now - kept["at"] < HOUR:
        return kept["active"]
    if not os.path.isdir(WORK):
        raise OSError(f"{WORK} cannot be read")
    found = []
    for folder, folders, _ in os.walk(WORK):
        if ".git" in folders:
            found.append(folder)
        folders[:] = [f for f in folders if f not in SKIP and "backup" not in f]
    # A copy made for publishing has the same commits, and the project itself is to give them its name.
    found.sort(key=lambda r: ("/publish/" in r, r))
    active = [r for r in found if git(r, "log", "--all", "-1", f"--since=@{now - 8 * DAY}", "--format=%h") != ""]
    save(DATA + "/repositories.json", {"at": now, "work": WORK, "active": active})
    return active


def commits(now, since):
    """Each commit of you once, as (second, project, is it a fix), and the repositories that could not be read."""
    seen, unread, places = {}, [], repositories(now)
    mine = (git(HERE, "config", "--global", "--get-all", "user.email") or "").split()
    if os.path.exists(DATA + "/me"):  # further addresses of you, as the one that GitHub gives out
        with open(DATA + "/me") as f:
            mine += f.read().split()
    for r in filter(os.path.isdir, places):  # one may have been deleted since they were looked up
        out = git(r, "log", "--all", f"--since=@{since - DAY}", "--format=%at%x1f%ae%x1f%s")
        if out is None:
            unread.append(os.path.basename(r))
            continue
        own = {*mine, *(git(r, "config", "--get-all", "user.email") or "").split()}
        for line in filter(None, out.split("\n")):
            at, who, title = line.split("\x1f", 2)
            if who in own and since <= int(at) <= now:
                seen.setdefault((int(at), title), os.path.basename(r))
    if places and len(unread) == len(places):
        raise OSError("git could not be read")
    return sorted((at, SHOWN.get(p, p), bool(re.match(r"fix[(:!]", title))) for (at, title), p in seen.items()), unread


def turns(now, awake):
    """When each session was at work, as (session, from, to), from ph's log. awake: those at work now by ph, or None."""
    out, open_, errors, last, restart = [], {}, [], None, 0
    with open(PH + "/log.jsonl", errors="replace") as f:
        for line in f:
            try:
                r = json.loads(line)
                t, who = r["t"] / 1000, r.get("pane")
            except (ValueError, KeyError, TypeError):
                continue
            if t > now:
                break
            if last and t - last > 120:  # ph itself was away
                out += [(p, s, last) for p, s in open_.items()]
                open_.clear()
            last = t
            if r.get("op") == "restart":
                restart = t
            if "op" not in r and "state" in r:
                if r["state"] == "working":
                    open_.setdefault(who, t)
                elif who in open_:
                    out.append((who, open_.pop(who), t))
                if r["state"] == "error":
                    errors.append(t)
            elif ("exit" in r or r.get("op") == "kill") and who in open_:
                out.append((who, open_.pop(who), t))
    if last is None:
        raise OSError("ph's log is empty")
    for p, s in open_.items():
        # A turn that a restart of ph cut has no end in the log.
        out.append((p, s, now if awake is None or p in awake else max(s, restart)))
    return [x for x in out if x[0] != "phantom" and x[2] > x[1]], errors


def sessions_now():
    """What ph says of each session at this moment, or None."""
    kept = os.environ.get("METRICS_LS")
    if kept:
        return read(kept)
    try:
        r = subprocess.run(["ph", "ls", "--json"], capture_output=True, text=True, timeout=10)
        return json.loads(r.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def midnight(t):
    d = time.localtime(t)
    return int(time.mktime((d.tm_year, d.tm_mon, d.tm_mday, 0, 0, 0, 0, 0, -1)))


def settings():
    with open(os.environ.get("METRICS_SETTINGS", HERE + "/settings.conf")) as f:
        return {k.strip(): int(v) for k, v in (l.split("=") for l in f if "=" in l and not l.startswith("#"))}


def against(n, other):
    if not other:
        return "nothing then", 1 if n else 0
    d = (n - other) / other
    return ("about the same", 0) if abs(d) < 0.15 else (f"{'faster' if d > 0 else 'slower'} by {abs(d):.0%}", 1 if d > 0 else -1)


def look(now, live):
    s = settings()
    today, target = midnight(now), s["target"] / 24
    yesterday = midnight(today - HOUR)
    back = [d for d in (midnight(today - i * DAY + HOUR) for i in range(1, 8)) if live and not os.path.exists(day_file(d))]
    out = {"at": now, "target_day": s["target"], "target_hour": round(target), "usual": s["usual"], "unread": []}
    clock = lambda t: time.strftime("%H:%M", time.localtime(t))

    try:
        made, out["unread"] = commits(now, min([yesterday - HOUR, *back]))
    except OSError as e:
        made = None
        out |= {"word": "Unknown", "why": str(e)}
    ls = sessions_now() if live else None
    try:
        work, errors = turns(now, {p["pane"] for p in ls if p["state"] == "working"} if ls else None)
    except OSError as e:
        work = None
        out |= {"cause": "Unknown", "cause_lines": [f"ph's log cannot be read: {e.strerror or e}"]}

    if made is not None:
        times = [c[0] for c in made]
        n = lambda a, b: bisect.bisect_right(times, b) - bisect.bisect_right(times, a)  # after a, until b
        last, before, then = n(now - HOUR, now), n(now - 2 * HOUR, now - HOUR), n(now - DAY - HOUR, now - DAY)
        so_far = n(today - 1, now)
        hour = [c for c in made if c[0] > now - HOUR]
        out |= {
            "word": "On target" if last >= target else "Nearly" if last >= 0.8 * target else "Behind" if last else "Stopped",
            "last": last, "before": before, "before_says": against(last, before), "yesterday": then, "yesterday_says": against(last, then),
            "today": so_far, "by_midnight": round(so_far + last * (today + DAY - now) / HOUR), "fixes": sum(c[2] for c in hour),
            "pace": [n(t - HOUR, t) for t in range(today, now + 1, 900)] + [last], "pace_ends": (now - today) / 900,
            "pace_yesterday": [n(t - HOUR, t) for t in range(yesterday, today + 1, 900)],
            "projects": collections.Counter(c[1] for c in hour).most_common(6),
        }
    if work is not None:
        spent = lambda a, b: sum(max(0, min(e, b) - max(s, a)) for _, s, e in work) / (b - a)
        out["sessions"], needed = round(spent(now - HOUR, now), 1), target / s["usual"]
        busy = sum(e >= now for _, _, e in work)
        if made is not None:
            out["each"] = round(last / out["sessions"]) if out["sessions"] >= 0.5 else None
            if not busy:
                ended = max((e for _, _, e in work), default=None)
                out |= {"cause": "Nobody works", "cause_lines": [f"since {clock(ended)}" if ended and ended > now - DAY else "for more than a day"]}
            elif last >= target:
                out |= {"cause": "Nothing", "cause_lines": [f"{out['sessions']} sessions at work in this hour"]}
            elif out["sessions"] < needed:
                out |= {"cause": "Too few sessions at work", "cause_lines": [f"{out['sessions']} in this hour, about {needed:.0f} needed"]}
            else:
                load = f"load {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores, " if live else ""
                wrong = sum(e > now - HOUR for e in errors)
                out |= {"cause": "Each session is slow", "cause_lines": [f"{out['each']} commits an hour each, usually {s['usual']}", f"{load}{wrong} {'error' if wrong == 1 else 'errors'} in this hour"]}
            if ls and out["cause"] != "Nothing":
                own = [p for p in ls if p["level"] in ("coordinator", "worker")]
                asks, rests = sum(p["state"] == "blocked" for p in own), sum(p["state"] in ("idle", "done") for p in own)
                out["cause_lines"].append(f"{asks} {'waits' if asks == 1 else 'wait'} for you, {rests} {'has' if rests == 1 else 'have'} no work")
        # A finished day is kept once both can be read, since history is rewritten and a log does not live for ever.
        if made is not None and not out["unread"]:
            for d in back:
                end = midnight(d + DAY + HOUR)
                save(day_file(d), {"day": time.strftime("%Y-%m-%d", time.localtime(d)), "target": s["target"],
                                   "commits": [c for c in made if d <= c[0] < end],
                                   "sessions": [round(spent(t, t + HOUR), 2) for t in range(d, end, HOUR)]})
    return out


def day_file(d):
    return DATA + time.strftime("/days/%Y-%m-%d.json", time.localtime(d))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--at"]:
        print(json.dumps(look(int(sys.argv[2]), False)))
    else:
        save(DATA + "/now.json", look(int(time.time()), True))
