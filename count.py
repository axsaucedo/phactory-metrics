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
FORM = 2  # one more whenever what is written changes its form, here and in now.js, so that an older file is not drawn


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
    fresh = {p for (at, _), p in seen.items() if at > now - HOUR}
    done = landed(now, [r for r in places if os.path.basename(r) in fresh], mine)
    return sorted((at, SHOWN.get(p, p), bool(re.match(r"fix[(:!]", title))) for (at, title), p in seen.items()), unread, done


def landed(now, places, mine):
    """What came to the main branch in the last hour, as [second, project, title], the newest first. Papers and chores are left out."""
    out = {}
    for r in places:
        own = {*mine, *(git(r, "config", "--get-all", "user.email") or "").split()}
        log = next((o for o in (git(r, "log", b, "--first-parent", f"--since=@{now - HOUR}", f"--until=@{now}", "--format=%ct%x1f%ae%x1f%s") for b in ("main", "master")) if o is not None), "")
        for line in filter(None, log.split("\n")):
            at, who, title = line.split("\x1f", 2)
            if who in own and not re.match(r"(docs|chore|test|style|ci|build|refactor)[(:!]", title):
                name = os.path.basename(r)
                out.setdefault(title, [int(at), SHOWN.get(name, name), re.sub(r"^(Merge[^:]*|feat(\(\S+\))?!?|fix(\(\S+\))?!?): ", "", title)])
    return sorted(out.values(), reverse=True)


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


def waits():
    """Who waits for you and who did, as (session, from, to or None, what for), from ph. Never what they asked. None if ph does not say."""
    kept = os.environ.get("METRICS_WAITS")
    ask = lambda *how: json.loads(subprocess.run(["ph", "waiting", *how, "--json"], capture_output=True, text=True, timeout=10).stdout)
    what = lambda r: {"permission": "a permission", "hangs": "it hangs"}.get(r["kind"], "a question")
    try:
        rows = read(kept) if kept else {"open": ask(), "past": ask("--history")}
        there = lambda r: r["group"] == "holds" and r["pane"] not in ("", "phantom")
        return [(r["pane"], r["waiting_since"], None, what(r)) for r in rows["open"] if there(r) and r["state"] != "gone"] + [(r["pane"], r["since"], r["left"], what(r)) for r in rows["past"] if there(r)]
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired):
        return None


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
    out = {"form": FORM, "at": now, "target_day": s["target"], "target_hour": round(target), "usual": s["usual"], "unread": []}
    clock = lambda t: time.strftime("%H:%M", time.localtime(t))

    try:
        made, out["unread"], out["landed"] = commits(now, min([yesterday - HOUR, *back]))
    except OSError as e:
        made = None
        out |= {"word": "Unknown", "why": str(e)}
    ls = sessions_now() if live else None
    asked = waits()
    if live and asked is not None:  # the longest first, and each session once
        longest = {}
        for who, since, left, kind in sorted(asked, key=lambda a: a[1]):
            if left is None:
                longest.setdefault(who, [who, since, kind])
        out["waits"] = list(longest.values())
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
        }
        by, was = collections.Counter(c[1] for c in hour), collections.Counter(c[1] for c in made if now - DAY - HOUR < c[0] <= now - DAY)
        out["projects"] = sorted(([p, by[p], was[p]] for p in by | was), key=lambda p: (-p[1], -p[2], p[0]))[:12]
    if work is not None:
        spent = lambda a, b: sum(max(0, min(e, b) - max(s, a)) for _, s, e in work) / (b - a)
        out["sessions"], needed = round(spent(now - HOUR, now), 1), target / s["usual"]
        busy = sum(e >= now for _, _, e in work)
        out["needed"] = round(needed, 1)
        day = [*range(today, now + 1, 900), now]
        out["at_work"] = [round(spent(t - 900, t), 1) for t in day]
        if asked is not None:
            out["waiting"] = [len({a[0] for a in asked if a[1] <= t < (a[2] or now + 1)}) for t in day]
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
                who = {w[0] for w in out["waits"]} if "waits" in out else {p["pane"] for p in own if p["state"] == "blocked"}
                asks, free = len(who), sum(p["state"] in ("idle", "done") and p["pane"] not in who for p in own)
                out["cause_lines"].append(f"{asks} {'waits' if asks == 1 else 'wait'} for you, {free} {'has' if free == 1 else 'have'} no work")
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
