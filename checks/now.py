#!/usr/bin/env python3
"""Counts made-up repositories and a made-up log of ph, and looks whether the word, the comparison and the cause are right.

  checks/now.py    all of it, in tmp/check
"""
import json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = ROOT + "/tmp/check"
NOW = int(time.mktime((2026, 3, 11, 15, 0, 0, 0, 0, -1)))  # a Wednesday without a change of the clocks near it
ME, OTHER = "me@example.test", "other@example.test"
failed = 0


def check(what, got, want):
    global failed
    ok = got == want
    failed += not ok
    print(("ok    " if ok else "WRONG ") + what + ("" if ok else f": {got!r} and not {want!r}"))


def repository(name, commits, who=ME):
    where = f"{BOX}/work/{name}"
    subprocess.run(["git", "init", "-q", "-b", "main", where], check=True)
    say = "".join(f"commit refs/heads/main\nauthor Me <{who}> {at} +0000\ncommitter Me <{who}> {at} +0000\ndata {len(t)}\n{t}\n" for at, t in commits)
    subprocess.run(["git", "-C", where, "fast-import", "--quiet"], input=say, text=True, check=True)


def some(n, end, title="feat: a thing", first=0):
    """n commits in the hour before end."""
    return [(end - 3599 + i * 3500 // max(1, n), f"{title} {first + i} {end}") for i in range(n)]


def log(turns, errors=()):
    """A log of ph with these turns, as (session, from, to); without a to it goes on. ph says something every minute."""
    rows = [(t, {"op": "version"}) for t in range(NOW - 30 * 3600, NOW + 1, 60)]
    for who, a, b in turns:
        rows.append((a, {"pane": who, "state": "working"}))
        if b:
            rows.append((b, {"pane": who, "state": "done"}))
    rows += [(t, {"pane": "x", "state": "error"}) for t in errors]
    with open(BOX + "/ph/log.jsonl", "w") as f:
        f.writelines(json.dumps({"t": int(t * 1000), **r}) + "\n" for t, r in sorted(rows, key=lambda r: r[0]))


def world(last, before=0, yesterday=0, turns=(), errors=()):
    shutil.rmtree(BOX, ignore_errors=True)
    os.makedirs(BOX + "/work"), os.makedirs(BOX + "/ph"), os.makedirs(BOX + "/data")
    fixes = min(2, last)
    repository("one", some(yesterday, NOW - 86400) + some(before, NOW - 3600) + some(last - fixes, NOW) + some(fixes, NOW, "fix: a thing"))
    log(turns, errors)
    waiting()


def waiting(now=(), past=()):
    """What ph says of those who wait: now as (session, since, kind, state), past as (session, since, left)."""
    with open(BOX + "/waits.json", "w") as f:
        json.dump({"open": [{"pane": p, "waiting_since": s, "kind": k, "state": st, "group": "holds"} for p, s, k, st in now],
                   "past": [{"pane": p, "since": s, "left": l, "kind": "needs", "group": "holds"} for p, s, l in past]}, f)


def count(*args, **env):
    with open(BOX + "/gitconfig", "w") as f:
        f.write(f"[user]\n\temail = {ME}\n")
    with open(BOX + "/settings.conf", "w") as f:
        f.write("# made up\ntarget = 240\nusual = 5\n")  # 10 an hour, so 2 sessions are needed
    env = {**os.environ, "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_DATA": BOX + "/data", "METRICS_SETTINGS": BOX + "/settings.conf", "METRICS_WAITS": BOX + "/waits.json",
           "GIT_CONFIG_GLOBAL": BOX + "/gitconfig", **env}
    r = subprocess.run([sys.executable, ROOT + "/count.py", *(args or ["--at", str(NOW)])], capture_output=True, text=True, env=env)
    if r.returncode:
        print(r.stderr)
    return json.loads(r.stdout) if r.stdout else None


def busy(n, since=3600):
    return [(f"s{i}", NOW - since, None) for i in range(n)]


# Each word
for last, word in ((10, "On target"), (12, "On target"), (9, "Nearly"), (8, "Nearly"), (7, "Behind"), (1, "Behind"), (0, "Stopped")):
    world(last, turns=busy(1))
    check(f"{last} commits where 10 are needed", count()["word"], word)

# The comparison
world(10, before=10, yesterday=20, turns=busy(2))
d = count()
check("as many as in the hour before", (d["before"], d["before_says"][0]), (10, "about the same"))
check("half of yesterday", (d["yesterday"], d["yesterday_says"][0]), (20, "slower by 50%"))
check("today, and by midnight at this pace", (d["today"], d["by_midnight"]), (20, 110))
check("fixes, by their titles", d["fixes"], 2)
check("the pace ends with now, and yesterday's is a whole day", (d["pace"][-1], d["pace_ends"], len(d["pace_yesterday"])), (10, 60.0, 97))
world(12, before=10, turns=busy(2))
check("faster than the hour before", count()["before_says"][0], "faster by 20%")
check("nothing yesterday", count()["yesterday_says"][0], "nothing then")

# Each cause
world(3, turns=[("s1", NOW - 3600, NOW - 1200)])
d = count()
check("nobody works", (d["cause"], d["cause_lines"]), ("Nobody works", ["since 14:40"]))
world(3, turns=busy(1))
d = count()
check("too few sessions", (d["cause"], d["cause_lines"]), ("Too few sessions at work", ["1.0 in this hour, about 2 needed"]))
world(4, turns=busy(4), errors=[NOW - 60, NOW - 7200])
d = count()
check("enough sessions, each slow", (d["cause"], d["cause_lines"]), ("Each session is slow", ["1 commits an hour each, usually 5", "1 error in this hour"]))
world(10, turns=busy(1))
check("on target, so nothing holds it up", count()["cause"], "Nothing")
world(3, turns=[("phantom", NOW - 3600, None)])
check("the phantom does not count as a session at work", count()["cause"], "Nobody works")

# What is counted
world(5, turns=busy(1))
repository("other", some(3, NOW, "feat: by another"), OTHER)
repository("publish/one", some(3, NOW, "feat: a thing"))
repository("tmp/trial", some(4, NOW, "test: made up"))
d = count()
check("a copy counts once, a stranger and a trial not at all", (d["last"], d["projects"]), (5, [["one", 5, 0]]))
with open(BOX + "/data/me", "w") as f:
    f.write(OTHER + "\n")
check("a further address of you counts", count()["last"], 8)

# What fills the room
world(2, yesterday=3, turns=busy(2, 1800))
repository("gone quiet", some(4, NOW - 86400, "feat: only yesterday"))
check("projects against yesterday, also one that rests now", count()["projects"], [["one", 2, 3], ["gone quiet", 0, 4]])
world(0, turns=busy(2, 1800))
repository("lands", [(NOW - 7200, "feat: too long ago"), (NOW - 300, "fix(x): a fault"), (NOW - 200, "docs: a paper"), (NOW - 100, "Merge branch 'b': a thing: whole"), (NOW - 50, "refactor: the same")])
repository("other", [(NOW - 100, "feat: of a stranger")], OTHER)
check("what landed, the newest first, without papers and strangers", count()["landed"], [[NOW - 100, "lands", "a thing: whole"], [NOW - 300, "lands", "a fault"]])
waiting([("a", NOW - 900, "needs", "idle")], [("b", NOW - 7200, NOW - 3000), ("phantom", NOW - 7200, NOW - 60)])
d = count()
check("who waited over the day", (d["waiting"][-10:], len(d["waiting"])), ([1, 1, 1, 1, 1, 0, 0, 1, 1, 1], 62))
check("sessions at work over the day, and how many are needed", (d["at_work"][-4:], d["needed"]), ([0.0, 2.0, 2.0, 2.0], 2.0))
os.remove(BOX + "/waits.json")
check("without a word from ph on who waits, there is no such line", "waiting" in count(), False)

# What cannot be read is said
world(5, turns=busy(1))
os.remove(BOX + "/ph/log.jsonl")
d = count()
check("without ph's log the word holds and the cause is unknown", (d["word"], d["cause"], d["cause_lines"]), ("Behind", "Unknown", ["ph's log cannot be read: No such file or directory"]))
world(5, turns=busy(1))
shutil.rmtree(BOX + "/work")
d = count()
check("without the folder of the work it is unknown and not stopped", (d["word"], "last" in d), ("Unknown", False))
world(5, turns=busy(1))
repository("broken", some(1, NOW))
count()
os.remove(BOX + "/work/broken/.git/HEAD")
d = count()
check("one repository that cannot be read is named", (d["last"], d["unread"]), (5, ["broken"]))

# Live: ph's own word, and the days that are kept
now = int(time.time())
world(0)
start = int(time.mktime((*time.localtime(now)[:3], 0, 0, 0, 0, 0, -1)))
repository("days", [(start - 3600, "feat: yesterday"), (start - 1, "fix: the last second"), (start, "feat: today")])
with open(BOX + "/ph/log.jsonl", "w") as f:
    for t, r in ((now - 100, {"pane": "a", "state": "working"}), (now - 90, {"pane": "cut", "state": "working"}), (now - 50, {"op": "restart"}), (now - 1, {"op": "version"})):
        f.write(json.dumps({"t": t * 1000, **r}) + "\n")
with open(BOX + "/ls.json", "w") as f:
    json.dump([{"pane": p, "state": s, "level": l} for p, s, l in (("a", "working", "worker"), ("cut", "idle", "worker"), ("b", "blocked", "coordinator"), ("shell", "idle", ""))], f)
waiting([("b", now - 50, "needs", "blocked"), ("b", now - 90, "permission", "blocked"), ("shut", now - 99, "needs", "gone")])
check("counting prints nothing", count("live", METRICS_LS=BOX + "/ls.json"), None)
with open(BOX + "/data/now.json") as f:
    d = json.load(f)
check("who waits and who has no work", d["cause_lines"][-1], "1 waits for you, 1 has no work")
check("who waits, the longest, once, and none that is closed", d["waits"], [["b", now - 90, "a permission"]])
kept = sorted(os.listdir(BOX + "/data/days"))
check("seven finished days are kept, and not today", (len(kept), time.strftime("%Y-%m-%d.json") in kept), (7, False))
with open(f"{BOX}/data/days/{kept[-1]}") as f:
    day = json.load(f)
check("yesterday has its commits and its target", ([c[1:] for c in day["commits"]], day["target"], len(day["sessions"])), ([["days", False], ["days", True]], 240, 24))
before = os.stat(f"{BOX}/data/days/{kept[-1]}").st_mtime_ns
count("live", METRICS_LS=BOX + "/ls.json")
check("a day that is kept is not written again", os.stat(f"{BOX}/data/days/{kept[-1]}").st_mtime_ns, before)

shutil.rmtree(BOX)
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
