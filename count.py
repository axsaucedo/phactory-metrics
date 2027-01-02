#!/usr/bin/env python3
"""Counts how the factory does now, from git and ph's log. Writes data/now.json, which now.js shows, and keeps each finished day.

  count.py            count, write data/now.json and the days that are missing
  count.py --at SEC   the same for an earlier moment, printed and not written. Several, the last one first, give a list from one reading
  count.py --hours SEC   that moment and each full hour before it, 24 in all, in one reading
  count.py --target N [FROM TO]   from now on N commits a day, with rest between these hours of the clock

Of sessions it reads only times, states and names, never what was said.
"""
import bisect, calendar, collections, glob, gzip, json, os, re, subprocess, sys, time, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("METRICS_DATA", HERE + "/data")


def lines(name):
    """What stands in a file of data/ that only this Mac has, line by line."""
    try:
        with open(f"{DATA}/{name}") as f:
            return [l.strip() for l in f if l.strip()]
    except OSError:
        return []


# The folder that this repository stands in, also when this is a worktree of it.
BESIDE = os.path.dirname(os.path.dirname(subprocess.run(["git", "-C", HERE, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True).stdout.strip() or HERE + "/.git"))
# The folder with your repositories: from METRICS_WORK, or the first line of data/work, or BESIDE.
WORK = os.path.expanduser(os.environ.get("METRICS_WORK") or next(iter(lines("work")), BESIDE)).rstrip("/")  # a shell writes ~/code/ with Tab
SHOWN = dict(l.split() for l in lines("names"))  # a folder and the name that it is shown by
PH = os.environ.get("METRICS_PH", os.path.expanduser("~/.ph"))
RECORDS = os.environ.get("METRICS_CLAUDE", os.path.expanduser("~/.claude/projects"))  # where Claude Code keeps what it used, for cost.py
COPILOT = os.environ.get("METRICS_COPILOT", os.path.expanduser("~/.copilot/session-state"))  # the same of Copilot
SKIP = {".git", "tmp", "node_modules", "target", ".venv", "venv", "deps", "worktrees"}
HOUR, DAY = 3600, 86400
DAY_FORM = 2  # the same for the file of a finished day
FORM = 8  # one more whenever what is written changes its form, here and in now.js, so that an older file is not drawn


def clock():
    """Now, in seconds. It stands still at METRICS_NOW, for made-up numbers."""
    return int(os.environ.get("METRICS_NOW") or time.time())


def git(where, *args):
    # By its own folder, or git would answer for a repository further up when this one is broken.
    r = subprocess.run(["git", "--git-dir", where + "/.git", *args], capture_output=True)
    # As text it would turn a carriage return in a title into a new line.
    return r.stdout.decode(errors="replace") if r.returncode == 0 else None


def refs(r):
    """What changes with every commit, branch or fetch: a ref is swapped in whole, so its folder has a new time."""
    out = []
    for p in (f"{r}/.git/HEAD", f"{r}/.git/packed-refs", *(at for at, _, _ in os.walk(f"{r}/.git/refs"))):
        try:
            out.append(os.stat(p).st_mtime_ns)
        except OSError:
            out.append(0)
    return out


LOGS = {}


def log(r, since, *how):
    """git log from a moment on, and maybe some hours before it. What it said is kept until the refs change, since to start git for each repository is what a count costs."""
    if not LOGS:
        LOGS.update(read(DATA + "/logs.json") or {"": 0})
    key, now = "\n".join([r, *how]), refs(r)
    kept = LOGS.get(key)
    if kept and kept[0] == now and 0 <= since - kept[1] < DAY:
        return kept[2]
    out = git(r, "log", "--no-show-signature", *how, f"--since=@{since}")  # to check one would start a program that the repository names
    if out is not None:
        LOGS[key] = [now, since, out]
    return out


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


def repositories(now, days=8):
    """Those with a commit in so many days before now. Looking through all folders takes seconds, so once an hour is enough."""
    if not os.path.isdir(WORK):
        raise OSError(f"{WORK} cannot be read")
    kept = read(DATA + "/repositories.json") if days == 8 else None
    # One that is gone may have been moved, and then its work stands in a folder that is not listed yet.
    if kept and kept["work"] == WORK and 0 <= clock() - kept["at"] < HOUR and all(map(os.path.isdir, kept["active"])):
        return [r for r in kept["active"] if not left_out(r)]
    found = []

    def stop(e):  # os.walk says nothing of a folder that it cannot read, and all its commits would be missing for an hour. One that is closed or gone below the first is passed over
        if e.filename == WORK or not isinstance(e, (PermissionError, FileNotFoundError, NotADirectoryError)):
            raise OSError(f"{e.filename} cannot be read")
    for folder, folders, _ in os.walk(WORK, onerror=stop):
        if ".git" in folders:
            found.append(folder)
        folders[:] = [f for f in folders if f not in SKIP and "backup" not in f]
    if not found and kept and kept["work"] == WORK and kept["active"]:  # as with a disk that is not there now
        raise OSError(f"{WORK} has no repositories any more")
    # A copy has the same commits, and the project itself is to give them its name.
    found.sort(key=lambda r: (is_copy(r), r))
    since = now - days * DAY
    newest = {r: log(r, since, "--all", "-1", "--format=%ct") for r in found}
    active = [r for r in found if newest[r] is None or int(newest[r] or 0) >= since]
    if days == 8:
        save(DATA + "/repositories.json", {"at": clock(), "work": WORK, "active": active})
    return [r for r in active if not left_out(r)]


def owner():
    """The addresses that you commit with."""
    r = subprocess.run(["git", "-C", "/", "config", "--global", "--get-all", "user.email"], capture_output=True, text=True)
    if r.returncode not in (0, 1) or r.returncode and r.stderr:  # 1 is that there is none, and with a warning that a file is closed
        raise OSError("git's settings cannot be read")
    return r.stdout.split() + lines("me")  # further ones, as the one that GitHub gives out


def says(r):
    """The addresses of one repository, and its names at GitHub. Looked up again when its settings change."""
    try:
        now = os.stat(r + "/.git/config").st_mtime_ns
    except OSError:
        return [], []
    kept = LOGS.get(r)
    if not kept or kept[0] != now or len(kept) < 3:
        got = subprocess.run(["git", "--git-dir", r + "/.git", "config", "--get-regexp", r"^(user\.email|remote\..*\.url)$"], capture_output=True, text=True, errors="replace")
        if got.returncode not in (0, 1):  # not kept, so it is asked again
            return ([], []) if not kept or len(kept) < 3 else (kept[1], kept[2])
        said = [l.split(" ", 1) for l in got.stdout.split("\n") if " " in l]
        there = [re.search(r"github\.com[:/]([^/]+/[^/]+?)(\.git)?/?$", v) for k, v in said if k != "user.email"]
        kept = LOGS[r] = [now, [v for k, v in said if k == "user.email"], [m[1].lower() for m in there if m]]
    return kept[1], kept[2]


def addresses(r):
    return says(r)[0]


def on_github(places):
    """The folders whose main branch counts as finished work: for each repository at GitHub the highest one that has it as a remote, since the others are clones of it.

    A project that is pushed from another folder has no such remote. The line on_github in settings.conf names it, as folder:repository."""
    out, taken = [], set()
    named = dict((n + ":" + n).split(":")[:2] for n in str(settings().get("on_github", "")).split())
    for r in sorted((r for r in places if os.path.isdir(r) and not is_copy(r)), key=lambda r: (r.count("/"), len(r), r)):
        name = os.path.basename(r)
        there = {n.split("/")[1] for n in says(r)[1]} | ({named[name].lower()} if name in named else set())
        if there and not there & taken:
            out.append(r)
        taken |= there
    return out


def commits(now, since, hour, days=8):
    """Each commit of yours once, as (second, project, is it a fix), the repositories that could not be read, what landed since hour, and the project of each (second, title)."""
    seen, unread, places, mine, titles = {}, [], repositories(now, days), owner(), {}
    for r in filter(os.path.isdir, places):  # one may have been deleted since they were looked up
        out = log(r, since - DAY, "--all", "--format=%at%x1f%ae%x1f%s")
        if out is None:
            unread.append(os.path.basename(r))
            continue
        own = {*mine, *addresses(r)}
        copy = is_copy(r)
        for line in filter(None, out.split("\n")):
            at, who, title = line.split("\x1f", 2)
            if who in own and since <= int(at) <= now:
                # What was carried over to a copy has the same title, some time later.
                if copy and titles.get(title, r) != r:
                    continue
                titles.setdefault(title, r)
                seen.setdefault((int(at), title), os.path.basename(r))
    if places and len(unread) == len(places):
        raise OSError("git could not be read")
    fresh = {p for (at, _), p in seen.items() if at > hour}
    done = landed(now, hour, [r for r in places if os.path.basename(r) in fresh], mine)
    return sorted((at, SHOWN.get(p, p), bool(re.match(r"fix[(:!]", title))) for (at, title), p in seen.items()), unread, done, {c: SHOWN.get(p, p) for c, p in seen.items()}


def landed(now, since, places, mine):
    """What came to the main branch, as [second, project, title], the newest first. Papers and chores are left out."""
    out = {}
    for r in places:
        own = {*mine, *addresses(r)}
        said = next((o for o in (log(r, since, b, "--first-parent", "--format=%ct%x1f%ae%x1f%s") for b in ("main", "master")) if o is not None), "")
        for line in filter(None, said.split("\n")):
            at, who, title = line.split("\x1f", 2)
            if who in own and since <= int(at) <= now and not re.match(r"(docs|chore|test|style|ci|build|refactor)[(:!]", title):
                name = os.path.basename(r)
                out.setdefault(title, [int(at), SHOWN.get(name, name), re.sub(r"^(Merge[^:]*|feat(\(\S+\))?!?|fix(\(\S+\))?!?): ", "", title)])
    return sorted(out.values(), reverse=True)


def history(r, since):
    """The main branch of a repository from 14 days before a moment on: its commits as (parents, made, at, who, title) by their names, and the newest."""
    said = next((o for o in (log(r, since - 14 * DAY, m, "--format=%H%x1f%P%x1f%at%x1f%ct%x1f%ae%x1f%s") for m in ("main", "master")) if o is not None), "")
    all_, tip = {}, None
    for line in filter(None, said.split("\n")):
        h, parents, made, at, who, title = line.split("\x1f", 5)
        all_[h], tip = (parents.split(), int(made), int(at), who, title), tip or h
    return all_, tip


def reached(since, places):
    """When each commit of yours first came to the main branch here, pushed or not, as {(second, title): when}. Of those that came since a moment, and maybe older ones."""
    out, mine = {}, owner()
    for r in on_github(places):
        (all_, tip), own, line, there = history(r, since), {*mine, *addresses(r)}, [], set()
        while tip in all_:
            line.append(tip)
            tip = (all_[tip][0] or [None])[0]
        for step in reversed(line):  # the oldest first, so each commit gets the step of main that brought it
            todo = [step]
            while todo:
                h = todo.pop()
                if h in there or h not in all_:
                    continue
                there.add(h)
                parents, made, _, who, title = all_[h]
                todo += parents
                if who in own:
                    out[made, title] = min(all_[step][2], out.get((made, title), all_[step][2]))
    return out


def sums(now, times, came):
    """The day adding up, at each quarter of an hour and now: all commits, and those of them that are on main by then. Older work that came to main today stands apart, so the second never passes the first."""
    today = midnight(now)
    yesterday, quarters = midnight(today - HOUR), [*range(today, now + 1, 900), now]
    kept = kept_day(yesterday)
    was = [c[0] for c in kept["commits"]] if kept else [t for t in times if yesterday <= t < today]
    until = lambda v, moments: [bisect.bisect_right(v, t) for t in moments]
    return {"all": until([t for t in times if today <= t], quarters), "main": until(sorted(max(at, made) for (made, _), at in came.items() if made >= today), quarters),
            "yesterday": until(was, range(yesterday, today + 1, 900)), "older": sum(made < today <= at <= now for (made, _), at in came.items())}


def not_on_main(now, whose, came, places):
    """The commits of today that are not on main by then, as [project, how many, whether it has a repository at GitHub], the most first. Together they are the two sums of the strip, the first less the second."""
    today, named = midnight(now), {n.split(":")[0] for n in str(settings().get("on_github", "")).split()}
    left = collections.Counter(p for c, p in whose.items() if today <= c[0] <= now and came.get(c, now + 1) > now)
    there = {p for r in places for p in [SHOWN.get(os.path.basename(r), os.path.basename(r))] if p in left and os.path.isdir(r) and (says(r)[1] or os.path.basename(r) in named)}
    return sorted(([p, n, p in there] for p, n in left.items()), key=lambda p: (-p[1], p[0]))


def to_main(a, b, places):
    """What merges brought to the main branches from a to b, as (when, made, minutes on the way), each commit once.

    Each repository is read once and its history walked here, since asking git about each merge takes minutes."""
    out, mine = {}, owner()
    for r in filter(os.path.isdir, places):
        all_, tip = history(r, a)
        if not any(len(x[0]) > 1 and a <= x[2] < b for x in all_.values()):
            continue
        own, line = {*mine, *addresses(r)}, []
        while tip in all_:
            line.append(tip)
            tip = (all_[tip][0] or [None])[0]
        there = set()
        for merge in reversed(line):
            at, todo = all_[merge][2], all_[merge][0][1:]
            there.add(merge)
            while todo:
                h = todo.pop()
                if h in there or h not in all_:
                    continue
                there.add(h)
                parents, made, _, who, title = all_[h]
                todo += parents
                if who in own and len(parents) < 2 and a <= at < b and made <= at:
                    out.setdefault((made, title), (at, made, round((at - made) / 60, 1)))
    return list(out.values())


def log_lines(since):
    """ph's log from a moment on, the oldest first. Older days may lie beside it, packed or not, each named after a day; what counts is the time in a line."""
    first, days = time.strftime("%Y-%m-%d", time.gmtime(since)), {}
    for f in sorted(os.listdir(PH)):
        if m := re.fullmatch(r"log-(\d{4}-\d\d-\d\d)\.jsonl(\.gz)?", f):
            if m[1] >= first:
                days.setdefault(m[1], f)  # while a day is packed both are there, and the plain one is whole
    for f in [*(days[d] for d in sorted(days)), "log.jsonl"]:
        with (gzip.open if f.endswith(".gz") else open)(f"{PH}/{f}", "rt", errors="replace") as lines:
            try:
                yield from lines
            except (EOFError, zlib.error):
                raise OSError(f"{f} is broken") from None


def turns(now, awake, since=None):
    """When each session was at work, as (session, from, to), from ph's log of the last nine days or since a moment. awake: those at work now by ph, or None.

    A stretch without a line ends no turn: the log is quiet when nothing changes, and when the Mac sleeps. What a session says next decides. If it
    begins to work again, its turn had ended before the stretch, and else it went on. So a turn may hold hours in which the Mac slept."""
    out, open_, errors, last, restart = [], {}, [], None, 0
    quiet = {}  # of an open turn, the last line before the latest such stretch
    for line in log_lines(since or now - 9 * DAY):
        try:
            r = json.loads(line)
            t, who = r["t"] / 1000, r.get("pane")
        except (ValueError, KeyError, TypeError):
            continue
        if t > now:
            break
        if r.get("op") == "start":  # a new ph, and no turn goes on from before
            out += [(p, s, last) for p, s in open_.items() if last]
            open_.clear()
        elif last and t - last > 120:
            quiet.update(dict.fromkeys(open_, last))
        last = t
        if r.get("op") == "restart":
            restart = t
        if "op" not in r and "state" in r:
            if r["state"] == "working":
                if who in open_ and who in quiet:
                    out.append((who, open_.pop(who), quiet[who]))
                quiet.pop(who, None)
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
        out.append((p, s, now if awake is None or p in awake else max(s, restart, quiet.get(p, 0))))
    return [x for x in out if x[0] != "phantom" and x[2] > x[1]], errors


def waited():
    """What ph keeps of those who wait and waited, or None."""
    kept = os.environ.get("METRICS_WAITS")
    ask = lambda *how: json.loads(subprocess.run(["ph", "waiting", *how, "--json"], capture_output=True, text=True, timeout=10).stdout)
    try:
        return read(kept) if kept else {"open": ask(), "past": ask("--history")}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def waits(rows):
    """Who waits for you and who did, as (session, from, to or None, what for). Never what they asked. None if ph does not say."""
    what = lambda r: {"permission": "a permission", "hangs": "it hangs"}.get(r["kind"], "a question")
    try:
        # ph empties pane once it is closed, and who stays. What the phantom held was never yours.
        name = lambda r: r["pane"] or r.get("who") or ""
        there = lambda r: r["group"] == "holds" and name(r) and "phantom" not in (r["pane"], r.get("who")) and not r.get("held")
        return [(name(r), r["waiting_since"], None, what(r)) for r in rows["open"] if there(r) and r["state"] != "gone"] + [(name(r), r["since"], r["left"], what(r)) for r in rows["past"] if there(r)]
    except (TypeError, KeyError):
        return None


def answers(rows, a, b):
    """How many minutes each question and request for a permission from a to b waited, also of sessions that are closed since."""
    return [round((r["left"] - r["since"]) / 60, 1) for r in (rows or {}).get("past", [])
            if r["group"] == "holds" and r["kind"] in ("needs", "phantom", "permission") and r["left"] and a <= r["since"] < b and not r.get("how", "").startswith("held back")]


def coordinators(rows, ls):
    """The project of a session, by its coordinator: a function from a name to a project, or None for one without."""
    past, ls = read(PH + "/sessions.json") or {}, {p["pane"]: p for p in ls or []}
    ids = {r.get("who") or r["pane"]: (r.get("session") or {}).get("id") for r in (rows or {}).get("past", [])} | {n: p.get("session") for n, p in ls.items()}

    def project(name):
        for _ in range(9):
            now, was = ls.get(name, {}), past.get(ids.get(name) or "", {})
            if (now.get("level") or was.get("level")) == "coordinator":
                where = os.path.basename(now.get("project") or "")
                return SHOWN.get(where, where) if where and os.path.isdir(f"{now['project']}/.git") else SHOWN.get(name, name)
            name = now.get("parent") or was.get("under")
            if not name or name == "phantom":
                return None
    return project


def pieces():
    """The accepted work, from the pages of ph work, or None where there is none. Of each only its guess in minutes, its times, its session and what was reported when."""
    stamp = lambda s: calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M")) if s else None  # they are written in UTC
    asks = {c.get("work") for f in glob.glob(PH + "/phantom/board/*.json") for c in [read(f)] if isinstance(c, dict) and c.get("state") == "open"}
    out = []
    for path in glob.glob(PH + "/phantom/work/*.md"):
        try:
            with open(path) as f:
                text = f.read()
            head = dict(re.findall(r"^([a-z ]+): (.*)$", text.split("\n## ")[0], re.M))
            said = sorted((stamp(at), what) for at, what in re.findall(r"^- (\d{4}-\d\d-\d\d \d\d:\d\d) (\w+)", text.split("## Reports")[-1], re.M) if what != "piece")
            out.append({"project": head.get("project", ""), "session": head.get("session", ""), "state": head["state"], "guess": int(head.get("guess") or 0) * 60,
                        "given": stamp(head.get("started")), "ended": stamp(head.get("ended")), "said": said, "asks": head["id"] in asks})
        except (OSError, ValueError, KeyError):
            continue
    return out or None


def scheduled(now, made, work, all_):
    """What the accepted work still holds: its agent hours, and the commits that so many hours made in the last day. Without the pieces that wait for you."""
    turns_of, spent_all = collections.defaultdict(list), sum(max(0, min(e, now) - max(b, now - DAY)) for _, b, e in work)
    for p, b, e in work:
        turns_of[p].append((b, e))
    took = lambda p, end: sum(max(0, min(e, end) - max(b, p["given"])) for b, e in turns_of[p["session"]]) if p["given"] else 0
    middle = lambda v: sorted(v)[len(v) // 2] if v else 0
    usual = lambda project: middle([p["guess"] for p in all_ if p["guess"] and p["project"] == project] or [p["guess"] for p in all_ if p["guess"]])
    # A piece over its guess goes on for as long as the finished ones that ran over still took, in the middle, until their first "done".
    over = middle([x for p in all_ if p["state"] == "done" and p["guess"] and p["given"] and p["ended"]
                   for x in [took(p, min([at for at, what in p["said"] if what in ("done", "review")] or [p["ended"]])) - p["guess"]] if x > 0])
    left = []
    for p in all_:
        if p["state"] not in ("next", "going") or p["asks"] or p["said"] and p["said"][-1][1] in ("done", "review", "question"):
            continue
        rest = (p["guess"] or usual(p["project"])) - took(p, now)
        left.append((rest if rest > 0 else over, rest <= 0))
    if not left or spent_all < HOUR:
        return None
    each = sum(now - DAY < c[0] <= now for c in made) / (spent_all / HOUR)
    hours = sum(l for l, _ in left) / HOUR
    return {"hours": round(hours, 1), "commits": round(hours * each), "pieces": len(left), "over": sum(o for _, o in left), "each": round(each, 1)}


def sessions_now():
    """What ph says of each session at this moment, or None."""
    kept = os.environ.get("METRICS_LS")
    if kept:
        return read(kept) or None
    try:
        r = subprocess.run(["ph", "ls", "--json"], capture_output=True, text=True, timeout=10)
        return json.loads(r.stdout) or None  # none at all is a ph that has only begun
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def midnight(t):
    d = time.localtime(t)
    return int(time.mktime((d.tm_year, d.tm_mon, d.tm_mday, 0, 0, 0, 0, 0, -1)))


def settings():
    """From settings.conf, and over it what is set for this Mac alone in data/settings.conf."""
    with open(os.environ.get("METRICS_SETTINGS", HERE + "/settings.conf")) as f:
        both = [*f, *lines("settings.conf")]
    return {k.strip(): int(v) if v.strip().isdigit() else v.strip() for k, v in (l.split("=", 1) for l in both if "=" in l and not l.startswith("#"))}


def within(r, line):
    """Whether a repository lies in one of the folders that this line of the settings names, looked at from the folder of all of them."""
    return any(f"/{name}/" in r.removeprefix(WORK) for name in str(settings().get(line, "")).split())


def left_out(r):
    """Whether a repository is old work that no longer counts, by the name of a folder or by its own."""
    return within(r + "/", "left_out")


def is_copy(r):
    """Whether work of others here is only carried over to this repository."""
    return within(r, "copies")


def target_at(t, s):
    """The commits a day that were asked for at that moment, and the hours of rest as [from, to] or None."""
    held = [(day, rest) for since, day, rest in read(DATA + "/targets.json") or [] if since <= t]
    return held[-1] if held else (s["target"], None)


def set_target(now, words):
    """From now on so many commits a day, and with two hours of the clock a rest between them. Earlier days keep what they had."""
    try:
        day, *rest = map(int, words)
    except ValueError:
        sys.exit("only whole numbers")
    if not 1 <= day <= 100000:
        sys.exit("from 1 to 100,000 commits a day")
    if len(rest) not in (0, 2):
        sys.exit("a rest needs two hours, from and to")
    if any(not 0 <= h <= 24 for h in rest):
        sys.exit("an hour is from 0 to 24")
    rest = [h % 24 for h in rest]
    if rest and rest[0] == rest[1]:
        sys.exit("a rest cannot begin and end at the same hour")
    kept = DATA + "/targets.json"
    if os.path.exists(kept) and read(kept) is None:
        sys.exit(kept + " cannot be read, so it is left as it is")
    if (day, rest or None) != tuple(target_at(now, settings())):
        save(kept, [*(read(kept) or []), [now, day, rest or None]])


def rests(t, rest):
    return bool(rest) and (time.localtime(t).tm_hour - rest[0]) % 24 < (rest[1] - rest[0]) % 24


def awake_part(a, b, rest):
    """How many seconds from a to b are not rest."""
    if not rest:
        return b - a
    total, t = 0, a
    while t < b:
        end = min(b, t - t % 900 + 900)  # an hour of the clock begins at a quarter of an hour everywhere
        total += 0 if rests(t, rest) else end - t
        t = end
    return total


def against(n, other):
    if not other:
        return "nothing then", 1 if n else 0
    d = (n - other) / other
    return ("about the same", 0) if abs(d) < 0.15 else (f"{'faster' if d > 0 else 'slower'} by {abs(d):.0%}", 1 if d > 0 else -1)


def look(moments, live=False):
    """How it was at each of these moments, the last one first, all from one reading."""
    s, now, first = settings(), moments[0], min(moments)
    today = midnight(now)
    back = [d for d in (midnight(today - i * DAY + HOUR) for i in range(1, 8)) if live and not kept_day(d)]
    made, unread, done, whose, why = None, [], [], {}, ""
    try:
        made, unread, done, whose = commits(now, min([midnight(midnight(first) - HOUR) - HOUR, *back]), first - HOUR)
    except OSError as e:
        why = str(e)
    places = repositories(now) if made is not None else []
    came = reached(midnight(first), places) if made is not None else {}
    ls, work, errors, silent = sessions_now() if live else None, None, [], ""
    try:
        work, errors = turns(now, {p["pane"] for p in ls if p["state"] == "working"} if ls else None)
    except OSError as e:
        silent = f"ph's log cannot be read: {e.strerror or e}"
    rows = waited()
    asked = waits(rows)
    out = [view(t, s, made, unread, done, why, work, errors, silent, asked, ls) | ({"sums": sums(t, [c[0] for c in made], came), "not_on_main": not_on_main(t, whose, came, places)} if made is not None else {}) for t in moments]
    if live and made is not None:
        out[0]["cost"] = paid(now, made, s)
        out[0]["credits"] = credits(now, made, s)
    if live and made is not None and work is not None and (all_ := pieces()):
        out[0]["scheduled"] = scheduled(now, made, work, all_)
    # A finished day is kept once both can be read, since history is rewritten and a log does not live for ever.
    if live and made is not None and work is not None:
        # The way to main is read every five minutes, since it costs as much as all the rest.
        kept, project = read(DATA + "/today.json") or {}, coordinators(rows, ls)
        landings = None if not back and kept.get("form") == DAY_FORM and today < kept["ways_at"] > now - 300 else to_main(back[-1] if back else today, now + 1, repositories(now))
        save(DATA + "/today.json", day_of(today, now, s, made, work, rows, project, landings, kept))  # for the report
        for d in back if not unread else []:
            save(day_file(d), day_of(d, midnight(d + DAY + HOUR), s, made, work, rows, project, landings))
    # A question may be answered days after its own, and only then it is known how long it waited.
    for d in (midnight(today - i * DAY + HOUR) for i in range(1, 8)) if live and rows else []:
        kept, asked_then = kept_day(d), sorted(answers(rows, d, midnight(d + DAY + HOUR)))
        if kept and len(asked_then) > len(kept["asked"]):
            save(day_file(d), read(day_file(d)) | {"asked": asked_then})
    if live and made is not None:
        save(DATA + "/logs.json", {k: v for k, v in LOGS.items() if k and os.path.isdir(k.split("\n")[0])})
    return out


def count_now():
    """Counts and writes now.json. Where the commits could not be read, the last good numbers stay with their time, and only say so."""
    new, kept = look([clock()], True)[0], read(DATA + "/now.json")
    if "last" not in new and kept and kept.get("form") == FORM and "last" in kept:
        new = {**kept, "failed": new["why"], "tried": new["at"]}
    save(DATA + "/now.json", new)


def hold(s):
    """The dollars that a commit may cost by the settings, or None without such a line or with one that is no number."""
    try:
        line = float(s["cost"])
        return line if 0 <= line < float("inf") else None
    except (KeyError, TypeError, ValueError):
        return None


def paid(now, made, s):
    """What a commit of today cost, from what cost.py counted last. Without a sum that holds it only says why."""
    kept, failed, today = read(DATA + "/cost.json"), read(DATA + "/cost.failed"), str(midnight(now))
    if not os.path.isdir(RECORDS):
        return {"why": "no records of Claude Code here"}
    out = {"until": kept["until"] if kept else 0, "hold": hold(s), **({"wrong": f"cost = {s['cost']} is no number"} if s.get("cost") and hold(s) is None else {})}
    if failed:
        out["why"] = "counting failed: " + failed
    elif not kept or kept["until"] < midnight(now) or "tokens" not in kept:
        out["why"] = "not counted yet"
    elif kept["unknown"].get(today):
        out["why"] = "no price for " + ", ".join(kept["unknown"][today])
    elif kept["unread"]:
        out["why"] = f"{kept['unread']} records not read"
    if "why" in out or today not in kept["tokens"]:
        return {"why": "nothing used yet"} | out
    n, tokens = sum(midnight(now) <= c[0] <= kept["until"] for c in made), kept["tokens"][today]
    return out | {"usd": kept["today"][today], "commits": n, "each": round(kept["today"][today] / n, 2) if n else None, "tokens": round(sum(tokens) / n) if n else None,
                  "cached": round(tokens[3] / sum(tokens[:4]), 3) if sum(tokens[:4]) else None}


def month_start(t):
    """GitHub's month begins on the 1st at 0:00 UTC."""
    d = time.gmtime(t)
    return calendar.timegm((d.tm_year, d.tm_mon, 1, 0, 0, 0))


def credits(now, made, s):
    """Copilot's credits of this month and for each commit of today, from what cost.py counted last, or why not. None without Copilot."""
    if not os.path.isdir(COPILOT):
        return None
    kept, failed, start, today = read(DATA + "/copilot.json"), read(DATA + "/copilot.failed"), month_start(now), midnight(now)
    until = kept["until"] if kept else 0
    if failed or until < max(start, today):
        return {"until": until, "why": "counting failed: " + failed if failed else "not counted yet"}
    sums = lambda since: [sum(u[i] for f in kept["files"].values() for t, u in f["used"].items() if int(t) >= since) for i in (0, 1)]
    (month, without), (day, _), n = sums(start), sums(today), sum(today <= c[0] <= until for c in made)
    return {"until": until, "name": time.strftime("%B", time.gmtime(now)), "month": round(month), "day": round(day), "commits": n, "each": round(day / n, 1 if day < 10 * n else None) if n else None, "without": without, "unread": kept["unread"],
            **({"of": s["copilot"]} if isinstance(s.get("copilot"), int) else {"wrong": f"copilot = {s['copilot']} is no number"} if s.get("copilot") else {})}


def spent(work, a, b):
    """How many sessions were at work from a to b, on average."""
    return sum(max(0, min(e, b) - max(s, a)) for _, s, e in work) / (b - a)


def view(now, s, made, unread, done, why, work, errors, silent, asked, ls):
    """How it was at now. ls: what ph says of the sessions, only for this very moment."""
    today, (day, rest) = midnight(now), target_at(now, s)
    yesterday = midnight(today - HOUR)
    full = day / ((24 - (rest[1] - rest[0]) % 24 if rest else 24))
    resting, target = rests(now, rest), full * awake_part(now - HOUR, now, rest) / HOUR
    out = {"form": FORM, "at": now, "target_day": day, "rest": rest, "target_full": round(full), "target_hour": round(full if resting else max(1, target)), "usual": s["usual"], "unread": unread}
    clock = lambda t: time.strftime("%H:%M", time.localtime(t))

    if made is None:
        out |= {"word": "Unknown", "why": why}
    else:
        # A finished day as it was kept, as in sums: its commits may be gone from git, or lie in a folder that is left out since.
        kept = kept_day(yesterday)
        times = sorted([c[0] for c in made if not (kept and yesterday <= c[0] < today)] + [c[0] for c in (kept or {}).get("commits", [])])
        n = lambda a, b: bisect.bisect_right(times, b) - bisect.bisect_right(times, a)  # after a, until b
        last, before, then = n(now - HOUR, now), n(now - 2 * HOUR, now - HOUR), n(now - DAY - HOUR, now - DAY)
        so_far = n(today - 1, now)
        hour = [c for c in made if now - HOUR < c[0] <= now]
        out |= {
            "word": "Resting" if resting else "On target" if last >= target else "Nearly" if last >= 0.8 * target else "Behind" if last else "Stopped",
            "last": last, "before": before, "before_says": against(last, before), "yesterday": then, "yesterday_says": against(last, then),
            "today": so_far, "by_midnight": round(so_far + last * awake_part(now, midnight(today + DAY + HOUR), rest) / HOUR), "fixes": sum(c[2] for c in hour),
            "pace": [n(t - HOUR, t) for t in range(today, now + 1, 900)] + [last], "pace_ends": (now - today) / 900,
            "pace_yesterday": [n(t - HOUR, t) for t in range(yesterday, today + 1, 900)],
            "landed": [l for l in done if now - HOUR <= l[0] <= now],
        }
        by, was = collections.Counter(c[1] for c in hour), collections.Counter(c[1] for c in made if now - DAY - HOUR < c[0] <= now - DAY)
        out["projects"] = sorted(([p, by[p], was[p]] for p in by | was), key=lambda p: (-p[1], -p[2], p[0]))[:12]
    if asked is not None:  # the longest first, and each session once
        longest = {}
        for who, since, left, kind in sorted(asked, key=lambda a: a[1]):
            if since <= now and (left is None or now < left):
                longest.setdefault(who, [who, since, kind])
        out["waits"] = list(longest.values())
    own = [p for p in ls or [] if p["level"] in ("coordinator", "worker")]
    who = {w[0] for w in out["waits"]} if "waits" in out else {p["pane"] for p in own if p["state"] == "blocked"}
    if ls is not None:  # of this very moment, where sessions is the average of the last 60 minutes
        out["agents"] = {"now": sum(p["state"] == "working" and p["pane"] != "phantom" for p in ls), "rest": sum(p["state"] in ("idle", "done") and p["pane"] not in who for p in own)}
    if work is None:
        return out | {"cause": "Unknown", "cause_lines": [silent]}

    out["sessions"], needed = round(spent(work, now - HOUR, now), 1), target / s["usual"]
    near = int(needed + 0.5) or needed  # the whole number that the gauge says
    out["needed"] = round(full / s["usual"], 1)
    out["average"] = round(spent(work, today, now), 1) if now > today else 0
    quarters = [*range(today, now + 1, 900), now]
    out["at_work"] = [round(spent(work, t - 900, t), 1) for t in quarters]
    if asked is not None:
        out["waiting"] = [len({a[0] for a in asked if a[1] <= t < (a[2] or now + 1)}) for t in quarters]
    if made is None:
        return out
    out["each"] = round(last / out["sessions"]) if out["sessions"] >= 0.5 else None
    at_work = f"{out['sessions']} sessions at work in this hour"
    if resting:
        out |= {"cause": "Nothing", "cause_lines": [f"your hours of rest, until {rest[1]:02}:00", at_work]}
    elif not any(b <= now <= e for _, b, e in work):
        ended = max((e for _, _, e in work if e <= now), default=None)
        out |= {"cause": "Nobody works", "cause_lines": [f"since {clock(ended)}" if ended and ended > now - DAY else "for more than a day"]}
    elif last >= target:
        out |= {"cause": "Nothing", "cause_lines": [at_work]}
    elif out["sessions"] < near:
        out |= {"cause": "Too few agents in the last 60 min", "cause_lines": [f"{out['sessions']} in this hour, about {near:.0f} needed"]}
    else:
        load = f"load {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores, " if ls else ""
        wrong = sum(now - HOUR < e <= now for e in errors)
        out |= {"cause": "Each session is slow", "cause_lines": [f"{out['each']} commits an hour each, usually {s['usual']}", f"{load}{wrong} {'error' if wrong == 1 else 'errors'} in this hour"]}
    # The same in one line
    out["short"] = {"Nobody works": out["cause_lines"][0], "Too few agents in the last 60 min": f"{out['sessions']} on average, about {near:.0f} needed", "Each session is slow": f"{out['each']} an hour, usually {s['usual']}",
                    "Nothing": f"rest until {rest[1]:02}:00" if resting else f"{out['sessions']} agents on average in the last 60 min"}[out["cause"]]
    if out["cause"] != "Nothing":
        if ls:
            asks, free = len(who), out["agents"]["rest"]
            out["cause_lines"].append(f"{asks} {'waits' if asks == 1 else 'wait'} for you, {free} {'has' if free == 1 else 'have'} no work")
        elif out.get("waits"):
            out["cause_lines"].append(f"{len(out['waits'])} waited for you")
    return out


def day_of(d, end, s, made, work, rows, project, landings, kept=None):
    """One day, from its midnight d to end, which is now if it is not over. Without landings those of kept are taken."""
    over = midnight(d + DAY + HOUR)  # one that is set in this very second counts today, and not for a day that ends in it
    (day, rest), old = target_at(min(end, over - 1), s), read(day_file(d)) or {}
    mine = [list(c) for c in made if d <= c[0] < end]
    if len(old.get("commits", [])) > len(mine):  # history has been rewritten since
        mine = old["commits"]
    turns = [(p, max(b, d), min(e, end)) for p, b, e in work if e > d and b < end]
    hours, active = collections.Counter(), set()
    for p, b, e in turns:
        hours[project(p) or ""] += (e - b) / HOUR
        active.update(range(int(b - d) // 60, int(e - d - 0.001) // 60 + 1))  # each minute of the clock in which somebody worked
    # Before ph's log begins, or where commits came and ph saw hardly a session, they worked outside of ph: not counted, and not none.
    seen = bool(work) and end > min(b for _, b, _ in work) and len(mine) <= 100 * sum(hours.values())
    new = {"form": DAY_FORM, "until": end, "day": time.strftime("%Y-%m-%d", time.localtime(d)), "target": day, "rest": rest, "commits": mine,
           "sessions": [round(spent(turns, t, min(t + HOUR, end)), 2) for t in range(d, end, HOUR)] if seen else None,
           "active": len(active) if seen else None, "hours": {p: round(h, 2) for p, h in hours.most_common()} if seen else None,
           "to_main": kept["to_main"] if landings is None else sorted(way for at, made_, way in landings if d <= made_ and at < end), "ways_at": kept["ways_at"] if landings is None else end, "asked": sorted(answers(rows, d, end))}
    # A day that is counted anew, for a new form of its file, keeps what ph's log and git no longer say.
    return new | {k: old[k] for k in ("sessions", "active", "hours", "to_main") if old.get(k) and not new[k]} | {"asked": max(new["asked"], old.get("asked") or [], key=len)}


def kept_day(d):
    """A finished day as it was kept, or None if it has to be counted. Its file is only read."""
    kept = read(day_file(d))
    if kept and kept.get("form") == 3:  # of a version that kept a place and a sign with each commit. Those of the place 4 stood apart and counted nowhere
        kept = {**kept, "form": DAY_FORM, "commits": [c[:3] for c in kept["commits"] if c[3] != 4]}
    return kept if kept and kept.get("form") == DAY_FORM else None


def day_file(d):
    return DATA + time.strftime("/days/%Y-%m-%d.json", time.localtime(d))


if __name__ == "__main__":
    what, *more = sys.argv[1:] or [""]
    if what == "--at":
        out = look([int(t) for t in more])
        print(json.dumps(out if len(more) > 1 else out[0]))
    elif what == "--hours":
        print(json.dumps(look([int(more[0]) - i * HOUR for i in range(24)])))
    elif what == "--target":
        set_target(clock(), more)
    else:
        count_now()
