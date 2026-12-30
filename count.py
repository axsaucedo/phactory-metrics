#!/usr/bin/env python3
"""Counts how the factory does now, from git, from what github.py read, and from ph's log. Writes data/now.json, which now.js shows, and keeps each finished day.

  count.py            count, write data/now.json and the days that are missing
  count.py --at SEC   the same for an earlier moment, printed and not written
  count.py --hours SEC   that moment and each full hour before it, 24 in all, in one reading
  count.py --target N [FROM TO]   from now on N commits a day, with rest between these hours of the clock

Of sessions it reads only times, states and names, never what was said.
"""
import bisect, calendar, collections, functools, glob, gzip, json, os, re, shutil, subprocess, sys, time, zlib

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
WORK = os.path.expanduser(os.environ.get("METRICS_WORK") or next(iter(lines("work")), BESIDE))
SHOWN = dict(l.split() for l in lines("names"))  # a folder and the name that it is shown by
PH = os.environ.get("METRICS_PH", os.path.expanduser("~/.ph"))
SKIP = {".git", "tmp", "node_modules", "target", ".venv", "venv", "deps", "worktrees"}
HOUR, DAY = 3600, 86400
# The same for the file of a finished day. One that is counted anew for it keeps what it has: its hours, and all commits, waits and ways to main.
# So to raise it adds what is new, and mends no hours that were wrong.
DAY_FORM = 3
FORM = 5  # one more whenever what is written changes its form, here and in now.js, so that an older file is not drawn

# Where a commit is, by the first that fits: on the main branch at GitHub, on a main branch here alone, on a side branch at GitHub, on one here alone.
# Those of a repository that stands apart are kept too, and count nowhere.
PUSHED, MAIN, SIDE, UNPUSHED, APART = range(5)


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


def logs():
    """What git said before, by data/logs.json."""
    if not LOGS:
        LOGS.update(read(DATA + "/logs.json") or {"": 0})
    return LOGS


def log(r, since, *how):
    """git log from a moment on, and maybe some hours before it. What it said is kept until the refs change, since to start git for each repository is what a count costs."""
    key, now = "\n".join([r, *how]), refs(r)
    kept = logs().get(key)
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
    if kept and kept["work"] == WORK and 0 <= clock() - kept["at"] < HOUR:
        return kept["active"]
    found = []
    for folder, folders, _ in os.walk(WORK):
        if ".git" in folders:
            found.append(folder)
        folders[:] = [f for f in folders if f not in SKIP and "backup" not in f]
    # A copy has the same commits, and the project itself is to give them its name: it lies higher than a clone in some folder of work.
    found.sort(key=lambda r: (is_copy(r), r.count("/"), r))
    since = now - days * DAY
    newest = {r: log(r, since, "--all", "-1", "--format=%ct") for r in found}
    active = [r for r in found if newest[r] is None or int(newest[r] or 0) >= since]
    if days == 8:
        save(DATA + "/repositories.json", {"at": clock(), "work": WORK, "active": active})
    return active


def owner():
    """The addresses that you commit with."""
    mine = (git(HERE, "config", "--global", "--get-all", "user.email") or "").split()
    return mine + lines("me")  # further ones, as the one that GitHub gives out


def says(r):
    """The addresses of one repository, and its names at GitHub. Looked up again when its settings change."""
    try:
        now = os.stat(r + "/.git/config").st_mtime_ns
    except OSError:
        return [], []
    kept = logs().get(r)
    if not kept or kept[0] != now or len(kept) < 3:
        said = [l.split(" ", 1) for l in (git(r, "config", "--get-regexp", r"^(user\.email|remote\..*\.url)$") or "").split("\n") if " " in l]
        there = [re.search(r"github\.com[:/]([^/]+/[^/]+?)(\.git)?/?$", v) for k, v in said if k != "user.email"]
        kept = LOGS[r] = [now, [v for k, v in said if k == "user.email"], [m[1] for m in there if m]]
    return kept[1], kept[2]


def addresses(r):
    return says(r)[0]


def is_apart(name):
    """Whether the commits of a repository of this name count nowhere: those in the line apart of settings.conf."""
    return name in str(settings().get("apart", "")).split()


@functools.cache
def found():
    """What github.py wrote."""
    return read(DATA + "/github.json") or {}


def hub():
    """The same, or {} as long as GitHub was never read whole."""
    return found() if "at" in found() else {}


def ask_github():
    """Starts github.py beside this, at most every five minutes. Nobody waits for it: the next count has what it finds."""
    if settings().get("github") and not 0 <= clock() - (found().get("tried", 0)) < 300:
        subprocess.Popen([sys.executable, HERE + "/github.py"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def from_github(now):
    """What the screen says of GitHub: whether the main number is that of GitHub, and a line where that is not as it should be."""
    name, kept = settings().get("github"), found()
    if hub():
        late = now - kept["at"] > 900
        why = "no line github in settings.conf" if not name else kept.get("failed")
        return {"read": True, "at": kept["at"], "says": f"Not complete yet: {len(kept['unread'])} of {len(kept['repos'])} repositories at GitHub could not be read" if kept.get("unread") else time.strftime("GitHub is as of %-d %b %H:%M", time.localtime(kept["at"])) + (": " + why if why else "") if late else ""}
    return {"read": False, "set": bool(name), "says": "Without a line github in settings.conf, the main branches on this Mac count" if not name else "Not complete yet: GitHub is read for the first time" + (", " + kept["failed"] if kept.get("failed") else "")}


def counts(c):
    """Whether a commit is in the main number. As long as GitHub was never read, that is what is on a main branch here."""
    return c[3] <= (PUSHED if hub() else MAIN)


def at_github(since, until, names):
    """What GitHub has of a time, as {(second, title): [kind, project, on the main branch of how many repositories]}. names: how a repository there is called here."""
    out = {}
    for name, r in hub().get("repos", {}).items():
        short = name.split("/")[1]
        apart, short = is_apart(short), names.get(name, SHOWN.get(short, short))
        for where in (PUSHED, SIDE):
            kind = APART if apart else where
            for at, title in r["main" if where == PUSHED else "side"]:
                if since <= at <= until:
                    was = out.get((at, title), [9, "", 0])
                    out[at, title] = [*([kind, short] if kind < was[0] else was[:2]), was[2] + (kind == PUSHED)]
    return out


def names_there(places):
    """How a repository at GitHub is called here, by the first of its copies."""
    out = {}
    for r in places:
        for name in says(r)[1]:
            out.setdefault(name, SHOWN.get(os.path.basename(r), os.path.basename(r)))
    return out


def sign(title):
    """A short sign for a title, so that a commit is found again and its words are not kept."""
    return f"{zlib.crc32(title.encode()):08x}"


def commit(at, title, project, kind):
    """One commit as it is kept."""
    return [at, project, bool(re.match(r"fix[(:!]", title)), kind, sign(title)]


def joined(old, new):
    """The commits of a day by a new count, and those that only the old one still knows. None gets a lesser place than it had."""
    out = {(c[0], c[4]): list(c) for c in new}
    fresh, unsigned = dict(out), []
    for c in old:
        if len(c) < 5 or not c[4]:
            unsigned.append(c)
            continue
        now = fresh.pop((c[0], c[4]), c)
        out[c[0], c[4]] = [*c[:3], now[3] if APART in (c[3], now[3]) else min(c[3], now[3]), c[4]]
    # Before form 3 a commit had no sign. There its second and whether it is a fix have to do, and first of all the same project. The new name of the project holds.
    free = collections.defaultdict(list)
    for c in fresh.values():
        free[c[0], c[2]].append(c)
    for same in (True, False):
        left = []
        for c in unsigned:
            found = next((n for n in free[c[0], c[2]] if n[1] == c[1] or not same), None)
            if found:
                free[c[0], c[2]].remove(found)
            else:
                left.append(c)
        unsigned = left
    return sorted([*out.values(), *([*c[:3], c[3] if len(c) > 3 else APART if is_apart(c[1]) else UNPUSHED, ""] for c in unsigned)])


def commits(now, since, hour, days=8):
    """Each commit of yours once, as commit() gives it, the repositories that could not be read, and what landed since hour."""
    seen, unread, places, mine, titles = {}, [], repositories(now, days), owner(), {}
    there = at_github(since, now, names_there(places))
    for r in filter(os.path.isdir, places):  # one may have been deleted since they were looked up
        how = ("--format=%at%x1f%ae%x1f%s", "--all")
        out, sides = log(r, since - DAY, *how), log(r, since - DAY, *how, "--not", "--branches=mai[n]", "--branches=maste[r]")
        if out is None or sides is None:
            unread.append(os.path.basename(r))
            continue
        own, name, copy, apart = {*mine, *addresses(r)}, os.path.basename(r), is_copy(r), is_apart(os.path.basename(r))
        # The same commit may be on a side branch as well, by an older copy of itself.
        sides = collections.Counter(filter(None, sides.split("\n")))
        often = collections.Counter(filter(sides.__contains__, out.split("\n"))) if sides else {}
        for line in filter(None, out.split("\n")):
            at, who, title = line.split("\x1f", 2)
            if who in own and since <= int(at) <= now:
                hub_kind = there.get((int(at), title), [UNPUSHED])[0]
                # What was carried over to a copy has the same title, some time later. At GitHub it is a commit as any other.
                if copy and hub_kind == UNPUSHED and titles.get(title, r) != r:
                    continue
                titles.setdefault(title, r)
                kind = APART if apart or hub_kind == APART else min(hub_kind, UNPUSHED if sides[line] and sides[line] >= often[line] else MAIN)
                was = seen.get((int(at), title), [name, APART])
                seen[int(at), title] = [name if was[1] == APART else was[0], min(was[1], kind)]
    if places and len(unread) == len(places):
        raise OSError("git could not be read")
    fresh = {p for (at, _), (p, kind) in seen.items() if at > hour and kind != APART}
    done = landed(now, hour, [r for r in places if os.path.basename(r) in fresh], mine)
    made = {k: (SHOWN.get(p, p), kind) for k, (p, kind) in seen.items()}
    for k, (kind, project, _) in there.items():  # also what this Mac has not
        if k not in made or made[k][1] == APART != kind:
            made[k] = project, kind
    return sorted(commit(at, title, *of) for (at, title), of in made.items()), unread, done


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


def to_main(a, b, places, on=None):
    """What merges brought to the main branches from a to b, as (when, made, minutes on the way), each commit once. on: takes each commit that is there.

    Each repository is read once and its history walked here, since asking git about each merge takes minutes."""
    out, mine = {}, owner()
    for r in (r for r in places if os.path.isdir(r) and not is_apart(os.path.basename(r))):
        said = next((o for o in (log(r, a - 14 * DAY, m, "--format=%H%x1f%P%x1f%at%x1f%ct%x1f%ae%x1f%s") for m in ("main", "master")) if o is not None), "")
        all_, tip = {}, None
        for line in filter(None, said.split("\n")):
            h, parents, made, at, who, title = line.split("\x1f", 5)
            all_[h], tip = (parents.split(), int(made), int(at), who, title), tip or h
            if on is not None and int(made) >= a - 8 * DAY:
                on.add((int(made), sign(title)))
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
        return [(r["pane"], r["waiting_since"], None, what(r)) for r in rows["open"] if there(r) and r["state"] != "gone"] + [(name(r), r["since"], r["left"], what(r)) for r in rows["past"] if there(r)]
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
        return read(kept)
    try:
        r = subprocess.run(["ph", "ls", "--json"], capture_output=True, text=True, timeout=10)
        return json.loads(r.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def midnight(t):
    d = time.localtime(t)
    return int(time.mktime((d.tm_year, d.tm_mon, d.tm_mday, 0, 0, 0, 0, 0, -1)))


@functools.cache
def settings():
    """From settings.conf, and over it what is set for this Mac alone in data/settings.conf."""
    with open(os.environ.get("METRICS_SETTINGS", HERE + "/settings.conf")) as f:
        both = [*f, *lines("settings.conf")]
    return {k.strip(): int(v) if v.strip().isdigit() else v.strip() for k, v in (l.split("=") for l in both if "=" in l and not l.startswith("#"))}


def is_copy(r):
    """Whether a repository lies in the folder that copies names, where work of others here is only carried over to."""
    name = settings().get("copies")
    return bool(name) and f"/{name}/" in r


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
    made, unread, done, why, on = None, [], [], "", set()
    try:
        made, unread, done = commits(now, min([midnight(midnight(first) - HOUR) - HOUR, *back]), first - HOUR)
    except OSError as e:
        why = str(e)
    ls, work, errors, silent = sessions_now() if live else None, None, [], ""
    try:
        work, errors = turns(now, {p["pane"] for p in ls if p["state"] == "working"} if ls else None)
    except OSError as e:
        silent = f"ph's log cannot be read: {e.strerror or e}"
    rows = waited()
    asked = waits(rows)
    out = [view(t, s, made, unread, done, why, work, errors, silent, asked, ls) | {"github": from_github(clock())} for t in moments]
    if live and made is not None and work is not None and (all_ := pieces()):
        out[0]["scheduled"] = scheduled(now, [c for c in made if counts(c)], work, all_)
    if live and made is not None and hub():
        out[0]["github"] |= beside_ours(today, now, made)
    # A finished day is kept once both can be read, since history is rewritten and a log does not live for ever.
    if live and made is not None and work is not None:
        # The way to main is read every five minutes, since it costs as much as all the rest.
        kept, project = read(DATA + "/today.json") or {}, coordinators(rows, ls)
        landings = None if not back and kept.get("form") == DAY_FORM and today < kept["ways_at"] > now - 300 else to_main(back[-1] if back else today, now + 1, repositories(now), on)
        save(DATA + "/today.json", day_of(today, now, s, made, work, rows, project, landings, kept))  # for the report
        for d in back if not unread else []:
            keep(d, day_of(d, midnight(d + DAY + HOUR), s, made, work, rows, project, landings))
    if live and made is not None:
        names = names_there(repositories(now))
        for d in (midnight(today - i * DAY + HOUR) for i in range(1, 9)):
            follow(d, kept_day(d), names, on)
    # A question may be answered days after its own, and only then it is known how long it waited.
    for d in (midnight(today - i * DAY + HOUR) for i in range(1, 8)) if live and rows else []:
        kept, asked_then = kept_day(d), sorted(answers(rows, d, midnight(d + DAY + HOUR)))
        if kept and len(asked_then) > len(kept["asked"]):
            keep(d, kept | {"asked": longer(kept["asked"], asked_then)})
    if live and made is not None:
        save(DATA + "/logs.json", {k: v for k, v in LOGS.items() if k and os.path.isdir(k.split("\n")[0])})
    return out


def count_now():
    """Counts and writes now.json. Where the commits could not be read, the last good numbers stay with their time, and only say so."""
    ask_github()
    new, kept = look([clock()], True)[0], read(DATA + "/now.json")
    if "last" not in new and kept and kept.get("form") == FORM and "last" in kept:
        new = {**kept, "failed": new["why"], "tried": new["at"]}
    save(DATA + "/now.json", new)


def beside_ours(today, now, made):
    """What GitHub's own number of today has beside ours: what is on 2 main branches, the repositories that stand apart, and pull requests and the like."""
    own = hub().get("today") or {}
    if own.get("day") != time.strftime("%Y-%m-%d", time.localtime(now)):
        return {}
    return {"total": own["total"], "other": own["other"], "twice": sum(n - 1 for _, _, n in at_github(today, now, {}).values() if n > 1), "apart": sum(c[3] == APART for c in made if today <= c[0])}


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
        kinds = lambda some: [sum(c[3] == k for c in some) for k in (PUSHED, MAIN, SIDE, UNPUSHED)]
        since = lambda a: made[bisect.bisect_right(made, a, key=lambda c: c[0]):bisect.bisect_right(made, now, key=lambda c: c[0])]
        in_hour = since(now - HOUR)
        out |= {"kinds": kinds(in_hour), "today_kinds": kinds(since(today - 1))}
        made = [c for c in made if counts(c)]
        times = [c[0] for c in made]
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
        out["project_kinds"] = {p[0]: kinds([c for c in in_hour if c[1] == p[0]]) for p in out["projects"]}
    if asked is not None:  # the longest first, and each session once
        longest = {}
        for who, since, left, kind in sorted(asked, key=lambda a: a[1]):
            if since <= now and (left is None or now < left):
                longest.setdefault(who, [who, since, kind])
        out["waits"] = list(longest.values())
    if work is None:
        return out | {"cause": "Unknown", "cause_lines": [silent]}

    out["sessions"], needed = round(spent(work, now - HOUR, now), 1), target / s["usual"]
    out["needed"] = round(full / s["usual"], 1)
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
    elif out["sessions"] < needed:
        out |= {"cause": "Too few sessions at work", "cause_lines": [f"{out['sessions']} in this hour, about {needed:.0f} needed"]}
    else:
        load = f"load {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores, " if ls else ""
        wrong = sum(now - HOUR < e <= now for e in errors)
        out |= {"cause": "Each session is slow", "cause_lines": [f"{out['each']} commits an hour each, usually {s['usual']}", f"{load}{wrong} {'error' if wrong == 1 else 'errors'} in this hour"]}
    # The same in one line
    out["short"] = {"Nobody works": out["cause_lines"][0], "Too few sessions at work": f"{out['sessions']}, about {needed:.0f} needed", "Each session is slow": f"{out['each']} an hour, usually {s['usual']}",
                    "Nothing": f"rest until {rest[1]:02}:00" if resting else f"{out['sessions']} sessions at work"}[out["cause"]]
    if out["cause"] != "Nothing":
        if ls:
            own = [p for p in ls if p["level"] in ("coordinator", "worker")]
            who = {w[0] for w in out["waits"]} if "waits" in out else {p["pane"] for p in own if p["state"] == "blocked"}
            asks, free = len(who), sum(p["state"] in ("idle", "done") and p["pane"] not in who for p in own)
            out["cause_lines"].append(f"{asks} {'waits' if asks == 1 else 'wait'} for you, {free} {'has' if free == 1 else 'have'} no work")
        elif out.get("waits"):
            out["cause_lines"].append(f"{len(out['waits'])} waited for you")
    return out


def day_of(d, end, s, made, work, rows, project, landings, kept=None):
    """One day, from its midnight d to end, which is now if it is not over. Without landings those of kept are taken."""
    over = midnight(d + DAY + HOUR)  # one that is set in this very second counts today, and not for a day that ends in it
    (day, rest), old = target_at(min(end, over - 1), s), read(day_file(d)) or {}
    mine = joined(old.get("commits", []), [c for c in made if d <= c[0] < end])
    turns = [(p, max(b, d), min(e, end)) for p, b, e in work if e > d and b < end]
    hours, active = collections.Counter(), set()
    for p, b, e in turns:
        hours[project(p) or ""] += (e - b) / HOUR
        active.update(range(int(b - d) // 60, int(e - d - 0.001) // 60 + 1))  # each minute of the clock in which somebody worked
    # Before ph's log begins, or where commits came and ph saw hardly a session, they worked outside of ph: not counted, and not none.
    seen = bool(work) and end > min(b for _, b, _ in work) and sum(c[3] != APART for c in mine) <= 100 * sum(hours.values())
    new = {"form": DAY_FORM, "until": end, "day": time.strftime("%Y-%m-%d", time.localtime(d)), "target": day, "rest": rest, "commits": mine, "apart": sum(c[3] == APART for c in mine), "github": followed(),
           "sessions": [round(spent(turns, t, min(t + HOUR, end)), 2) for t in range(d, end, HOUR)] if seen else None,
           "active": len(active) if seen else None, "hours": {p: round(h, 2) for p, h in hours.most_common()} if seen else None,
           "to_main": kept["to_main"] if landings is None else sorted(way for at, made_, way in landings if d <= made_ and at < end), "ways_at": kept["ways_at"] if landings is None else end, "asked": sorted(answers(rows, d, end))}
    # A day that is counted anew, for a new form of its file, keeps what ph's log and git no longer say. Its hours are one count, so they stay together.
    if old.get("sessions") is not None:
        new |= {k: old[k] for k in ("sessions", "active", "hours")}
    return new | {k: longer(old.get(k) or [], new[k]) for k in ("to_main", "asked")}


def longer(old, new):
    """The longer one of two lists of minutes, with all that the old one had."""
    return sorted((collections.Counter(old) | collections.Counter(new)).elements()) if len(new) > len(old) else old


def keep(d, day):
    """Writes a finished day. Those from before GitHub counted are laid aside first, whole and once, and nothing is written there again."""
    aside = DATA + "/days-before-github"
    if not os.path.exists(aside) and any((read(f) or {}).get("form", 0) < 3 for f in glob.glob(DATA + "/days/*.json")):
        shutil.copytree(DATA + "/days", f"{aside}.{os.getpid()}")
        try:
            os.rename(f"{aside}.{os.getpid()}", aside)
        except OSError:  # another count was first
            shutil.rmtree(f"{aside}.{os.getpid()}")
    save(day_file(d), day)


def followed():
    """Up to what a day has followed GitHub, or None as long as something there was never read."""
    return hub().get("changed") if "whole" in hub() else None


def follow(d, day, names, on=()):
    """Gives a day that is kept what came to a main branch since, at GitHub or by on here, and what only GitHub has. Gives the day."""
    if not day:
        return day
    new = day | {"commits": [[*c[:3], MAIN, c[4]] if MAIN < c[3] < APART and (c[0], c[4]) in on else c for c in day["commits"]]}
    if hub() and (day["github"] or 0) < hub().get("changed", 0):
        there = at_github(d, midnight(d + DAY + HOUR) - 1, names)
        new["commits"] = joined(new["commits"], [commit(at, title, project, kind) for (at, title), (kind, project, _) in there.items()])
        new |= {"apart": sum(c[3] == APART for c in new["commits"]), "github": followed()}
    if new != day:
        keep(d, new)
    return new


def kept_day(d):
    kept = read(day_file(d))
    return kept if kept and kept.get("form") == DAY_FORM else None


def day_file(d):
    return DATA + time.strftime("/days/%Y-%m-%d.json", time.localtime(d))


if __name__ == "__main__":
    what, *more = sys.argv[1:] or [""]
    if what == "--at":
        print(json.dumps(look([int(more[0])])[0]))
    elif what == "--hours":
        print(json.dumps(look([int(more[0]) - i * HOUR for i in range(24)])))
    elif what == "--target":
        set_target(clock(), more)
    else:
        count_now()
