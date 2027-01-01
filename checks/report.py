#!/usr/bin/env python3
"""Makes up 40 days with known commits, sessions and coordinators, and looks whether the reports add up.

  checks/report.py    all of it, in tmp/report
"""
import json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX, DAY = ROOT + "/tmp/report", 86400
failed = 0
now = int(time.time())
today = int(time.mktime((*time.localtime(now)[:3], 0, 0, 0, 0, 0, -1)))
midnight = lambda i: int(time.mktime((*time.localtime(today - i * DAY + 3600)[:3], 0, 0, 0, 0, 0, -1)))


def check(what, got, want):
    global failed
    failed += got != want
    print(("ok    " if got == want else "WRONG ") + what + ("" if got == want else f": {got!r} and not {want!r}"))


shutil.rmtree(BOX, ignore_errors=True)
for d in ("work", "ph", "data"):
    os.makedirs(f"{BOX}/{d}")
env = {**os.environ, "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_CLAUDE": BOX + "/claude", "METRICS_COPILOT": BOX + "/copilot", "METRICS_DATA": BOX + "/data", "METRICS_SETTINGS": BOX + "/settings.conf", "METRICS_WAITS": BOX + "/waits.json",
       "METRICS_LS": BOX + "/ls.json", "GIT_CONFIG_GLOBAL": BOX + "/gitconfig"}


def put(name, what):
    with open(f"{BOX}/{name}", "w") as f:
        f.write(what if isinstance(what, str) else json.dumps(what))


def repository(name, commits):
    where = f"{BOX}/work/{name}"
    subprocess.run(["git", "init", "-q", "-b", "main", where], check=True)
    say = "".join(f"commit refs/heads/main\nauthor Me <me@example.test> {at} +0000\ncommitter Me <me@example.test> {at} +0000\ndata {len(t)}\n{t}\n" for at, t in commits)
    subprocess.run(["git", "-C", where, "fast-import", "--quiet"], input=say, text=True, check=True)
    return where


def report(*args):
    r = subprocess.run([sys.executable, ROOT + "/report.py", *map(str, args)], capture_output=True, text=True, env=env)
    return json.loads(r.stdout) if r.returncode == 0 else r.stderr.strip()


def chart(page, title):
    return next(c for c in page["charts"] if c["title"].startswith(title))


put("gitconfig", "[user]\n\tname = Me\n\temail = me@example.test\n")
put("settings.conf", "target = 240\nusual = 5\n")
# On the day i days ago there are 40 - i commits in "one", from 12:00 on, and two fixes in "two"; three days ago nothing.
one = repository("one", [(midnight(i) + 43200 + k * 60, f"feat: {i} {k}") for i in range(39, 0, -1) if i != 3 for k in range(40 - i)])
repository("two", [(midnight(i) + 3600 + k * 60, f"fix: {i} {k}") for i in range(39, 0, -1) if i != 3 for k in range(2)])
# Yesterday a branch comes to main 30 minutes after its one commit.
at = midnight(1) + 70000
stamp = lambda t: env | {"GIT_AUTHOR_DATE": f"{t} +0000", "GIT_COMMITTER_DATE": f"{t} +0000"}
git = lambda t, *a: subprocess.run(["git", "-C", one, *a], env=stamp(t), check=True, capture_output=True)
git(at, "reset", "-q", "--hard"), git(at, "switch", "-qc", "side"), git(at, "commit", "-q", "--allow-empty", "-m", "feat: on the side")
git(at + 1800, "switch", "-q", "main"), git(at + 1800, "merge", "-q", "--no-ff", "-m", "Merge side: it", "side")
# Sessions, from five days ago. "lead" coordinates one, "hand" works for it, "gone" too and is closed, "alone" has nobody.
rows = [(t, {"op": "version"}) for t in range(midnight(5), now, 60)]
for i in (5, 4, 2, 1):
    for who, a, b in (("hand", 36000, 43200), ("gone", 39600, 43200), ("alone", 36000, 37800)):
        rows += [(midnight(i) + a, {"pane": who, "state": "working"}), (midnight(i) + b, {"pane": who, "state": "done"})]
put("ph/log.jsonl", "".join(json.dumps({"t": t * 1000, **r}) + "\n" for t, r in sorted(rows, key=lambda r: r[0])))
put("ph/sessions.json", {"id-gone": {"level": "worker", "under": "lead"}, "id-alone": {"level": "worker", "under": "phantom"}})
put("ls.json", [{"pane": "lead", "level": "coordinator", "parent": "phantom", "project": one, "state": "idle"}, {"pane": "hand", "level": "worker", "parent": "lead", "project": "", "state": "idle"}])
past = lambda who, since, minutes, kind, how="": {"pane": "", "who": who, "since": since, "left": since + minutes * 60, "kind": kind, "group": "holds", "how": how, "session": {"id": "id-" + who}}
put("waits.json", {"open": [], "past": [past("gone", midnight(1) + 50000, 10, "needs"), past("alone", midnight(1) + 51000, 30, "permission"), past("alone", midnight(1) + 52000, 99, "needs", "held back: no")]})

day = report("day", 1, "--page")
made = lambda i: 0 if i == 3 or i < 1 else 40 - i + 2 + (2 if i == 1 else 0)  # the branch and its merge
check("a day has its commits", (chart(day, "Commits")["value"], chart(day, "Commits")["of"]), (str(made(1)), "of 240"))
bars = chart(day, "Commits an hour")
check("each hour has its own", ([(h, v) for h, v in enumerate(bars["values"]) if v], sum(bars["part"])), ([(1, 2), (12, 39), (19, 2)], 2))
check("against the day before", (sum(bars["earlier"]), chart(day, "Commits")["under"]), (made(2), [f"the day before: {made(2)}", f"+{made(1) - made(2)}"]))
line = chart(day, "Sessions at work")
check("sessions at work", (line["values"][9:13], line["target"]), ([0.0, 1.5, 2.0, 0.0], 2.0))
check("a project has the hours of its coordinator, and who has none is told", (chart(report("day", 1, "--page"), "Projects")["rows"][0], json.load(open(BOX + "/data/days/" + time.strftime("%Y-%m-%d.json", time.localtime(midnight(1)))))["hours"]),
      ({"name": "one", "value": 41, "earlier": 38, "note": "3 h"}, {"one": 3.0, "": 0.5}))
check("somebody worked", chart(day, "Somebody worked")["of"], "2 h 00 of 24 h 00")
check("from a commit to main", (chart(day, "From a commit")["value"], chart(day, "From a commit")["of"]), ("30 min", "half of 1"))
check("a question waited, without one that was held back", (chart(day, "A question")["value"], chart(day, "A question")["of"]), ("20 min", "half of 2"))

week, month = report("week", 0, "--page"), report("month", 0, "--page")
for name, page, n in (("week", week, 7), ("month", month, 30)):
    values = chart(page, "Commits a day")["values"]
    check(f"a {name} is its days", (values, chart(page, "Commits")["value"]), ([made(i) for i in reversed(range(n))], f"{sum(map(made, range(n))):,}"))
    check(f"the projects of a {name} add up to it", sum(r["value"] for r in chart(page, "Projects")["rows"]), sum(map(made, range(n))))
check("before the log begins sessions are not counted, 3.5 hours are 0.1 of a day, and a quiet day is 0", chart(week, "Sessions")["values"][:4], [None, 0.1, 0.1, 0.0])
check("a week against the one before", chart(week, "Commits a day")["earlier"], [made(i) for i in reversed(range(7, 14))])
check("a month has none before it", "earlier" in chart(month, "Commits a day"), False)
check("an earlier week", chart(report("week", 1, "--page"), "Commits a day")["values"], [made(i) for i in reversed(range(7, 14))])
put("data/targets.json", [[now - 1, 480, [2, 6]]])
changed = report("week", 0, "--page")
bars = chart(changed, "Commits a day")
check("a target that changed is a step, and its name has no number", (bars["target"], bars["target_name"], chart(week, "Commits a day")["target_name"]), ([240] * 6 + [480], "target", "target 240"))
check("a rest from 2 to 6 is grey only there", chart(report("day", 0, "--page"), "Commits an hour").get("rest"), [[2, 6]])
os.remove(BOX + "/data/targets.json")
check("what is not kept is said", (report("month", 1, "--page"), report("day", 37, "--page")), ("nothing is kept of that time",) * 2)
subprocess.run(["rm", "-rf", BOX + "/work/two"], check=True)
check("a finished day stays when its repository is gone", chart(report("day", 1, "--page"), "Commits")["value"], str(made(1)))

for kind in ("day", "week", "month"):
    for size, cells in (("1040x1511", "65x46"), ("2352x1511", "147x46")):
        r = subprocess.run([sys.executable, ROOT + "/report.py", kind, "1" if kind == "day" else "0", "--png", BOX + "/picture.png", size], capture_output=True, text=True, env=env)
        got = json.loads(r.stdout) if r.returncode == 0 else {"charts": [None], "areas": []}
        check(f"the {kind} as a picture of {size}, all parts of it", (len(got["charts"]), None in got["charts"], len(got["areas"]) > 7), (8, False, True))
words = subprocess.run([sys.executable, ROOT + "/report.py", "day", "1"], capture_output=True, text=True, env=env).stdout
check("letters into a file", (time.strftime("%A", time.localtime(midnight(1))) in words, str(made(1)) in words, "\x1b" in words), (True, True, False))
alone = subprocess.run([sys.executable, ROOT + "/report.py"], capture_output=True, text=True, env=env)
check("without a word it says what to type, and whose charts it needs", (alone.returncode, "report.py day|week|month" in alone.stderr, "phantom-charts" in alone.stderr), (1, True, True))

shutil.rmtree(BOX)
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
