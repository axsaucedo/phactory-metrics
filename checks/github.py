#!/usr/bin/env python3
"""Looks whether each commit gets its place: on the main branch at GitHub or here, on a side branch there or here, or apart. GitHub is made up by checks/gh.py.

  checks/github.py    all of it, in tmp/hub
"""
import json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX, HUB = ROOT + "/tmp/hub", ROOT + "/tmp/hub/hub.json"
NOW = int(time.mktime((2026, 3, 11, 15, 0, 0, 0, 0, -1)))
midnight = lambda i: int(time.mktime((2026, 3, 11 - i, 0, 0, 0, 0, 0, -1)))
failed, moment = 0, NOW
shutil.rmtree(BOX, ignore_errors=True)
for d in ("work", "ph", "data/days", "bin"):
    os.makedirs(f"{BOX}/{d}")
env = {**os.environ, "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_DATA": BOX + "/data", "METRICS_SETTINGS": BOX + "/settings.conf", "METRICS_WAITS": BOX + "/waits.json", "METRICS_LS": BOX + "/ls.json",
       "GIT_CONFIG_GLOBAL": BOX + "/gitconfig", "HUB": HUB, "PATH": BOX + "/bin:" + os.environ["PATH"]}
os.symlink(ROOT + "/checks/gh.py", BOX + "/bin/gh")


def check(what, got, want=True):
    global failed
    failed += got != want
    print(("ok    " if got == want else "WRONG ") + what + ("" if got == want else f": {got!r} and not {want!r}"), flush=True)


def put(name, what):
    with open(f"{BOX}/{name}", "w") as f:
        f.write(what if isinstance(what, str) else json.dumps(what))


def read(name):
    with open(f"{BOX}/data/{name}") as f:
        return json.load(f)


def day(i):
    return read("days/" + time.strftime("%Y-%m-%d.json", time.localtime(midnight(i))))


def repository(name, commits, branch="main"):
    where = f"{BOX}/work/{name}"
    if not os.path.exists(where):
        subprocess.run(["git", "init", "-q", "-b", "main", where], check=True)
        subprocess.run(["git", "-C", where, "remote", "add", "origin", f"git@github.com:me/{name}.git"], check=True)
    say = "".join(f"commit refs/heads/{branch}\nauthor Me <me@example.test> {at} +0000\ncommitter Me <me@example.test> {at} +0000\ndata {len(t)}\n{t}\n" for at, t in commits)
    subprocess.run(["git", "-C", where, "fast-import", "--quiet", "--force"], input=say, text=True, check=True)


def look(**more):
    """What github.py finds, some minutes later than the last time, and then a count."""
    global moment
    moment += 60
    open(HUB + ".calls", "w").close()
    subprocess.run([sys.executable, ROOT + "/github.py"], env={**env, "METRICS_NOW": str(moment), **more}, check=True)
    return count(**more)


def count(**more):
    subprocess.run([sys.executable, ROOT + "/count.py"], env={**env, "METRICS_NOW": str(moment), **more}, check=True)
    return read("now.json")


def calls():
    with open(HUB + ".calls") as f:
        return len(f.readlines())


put("gitconfig", "[user]\n\temail = me@example.test\n")
put("settings.conf", "target = 240\nusual = 5\n")
put("waits.json", {"open": [], "past": []}), put("ls.json", [])
put("ph/log.jsonl", "".join(json.dumps({"t": t * 1000, **r}) + "\n" for t, r in ((midnight(1) + 43200, {"op": "version"}), (midnight(1) + 43260, {"pane": "a", "state": "working"}), (midnight(1) + 46800, {"pane": "a", "state": "done"}), (NOW - 60, {"op": "version"}))))

# Without a line github the main branches here count, and the screen says so
A, B, C, D = [(NOW - 1000 + i * 100, f"feat: number {i}") for i in range(4)]
repository("one", [A, B])
repository("one", [C], "side"), repository("one", [D], "other")
d = count()
check("without a line github what is on a main branch here is the number", (d["last"], d["kinds"], d["github"]["read"]), (2, [0, 2, 0, 2], False))
check("  and that is said", "Without a line github" in d["github"]["says"])

# The four places, each commit once
put("data/settings.conf", "github = me\napart = saves\n")
hub = {"repos": {"me/one": {"pushed": NOW - 50, "main": [["a1", *A]], "sides": {"side": [["a1", *A], ["c1", *C]]}}}, "total": 9, "other": 2}
put("hub.json", hub)
d = look()
check("on the main branch at GitHub, on one here only, on a side branch there, on one here only", (d["last"], d["kinds"], d["today_kinds"]), (1, [1, 1, 1, 1], [1, 1, 1, 1]))
check("the hour, the day, the pace and the projects all count what is on the main branch at GitHub", (d["today"], d["pace"][-1], d["projects"], d["project_kinds"]), (1, 1, [["one", 1, 0]], {"one": [1, 1, 1, 1]}))
check("a first look takes few calls", calls(), 5)
d = look()
check("and one where nothing was pushed 2", (calls(), d["kinds"]), (2, [1, 1, 1, 1]))

repository("a/clone", [A, B])
os.remove(BOX + "/data/repositories.json")
check("a clone further down does not give its name to the commits of a project", look()["project_kinds"], {"one": [1, 1, 1, 1]})
shutil.rmtree(BOX + "/work/a"), os.remove(BOX + "/data/repositories.json")

# A commit goes its way: a side branch here, there, and then the main one
one, other = hub["repos"]["me/one"], []
one["sides"]["other"] = [["a1", *A], ["d1", *D]]
one["pushed"] += 1
put("hub.json", hub)
check("a side branch that is pushed", look()["kinds"], [1, 1, 2, 0])
one["main"] += [["b1", *B], ["d1", *D]]
one["pushed"] += 1
put("hub.json", hub)
d = look()
check("and that comes to the main branch there", (d["kinds"], d["last"]), ([3, 0, 1, 0], 3))
del one["sides"]["side"], one["sides"]["other"]
one["pushed"] += 1
put("hub.json", hub)
check("a side branch that goes takes nothing along", look()["kinds"], [3, 0, 1, 0])

# What only GitHub has, by the name of the folder here
os.rename(BOX + "/work/one", BOX + "/work/here"), os.remove(BOX + "/data/repositories.json")
one["main"].append(["pr1", NOW - 30, "Merge pull request 1"])
one["pushed"] += 1
put("hub.json", hub)
d = look()
check("a commit that this Mac does not have counts, under the name that its repository has here", (d["last"], d["projects"]), (4, [["here", 4, 0]]))

# A history that is replaced, longer than one page
many = [[f"m{i}", NOW - 7000 - i, f"feat: old {i}"] for i in range(250)]
one["main"] += many
one["pushed"] += 1
put("hub.json", hub)
check("a history of more than 100 commits is read whole", look()["today"], 254)
one["main"] = [["n" + c[0], *c[1:3], moment] for c in one["main"] if c[2] not in ("feat: old 7", "feat: number 1")] + [["new", NOW - 20, "feat: after it"]]
one["pushed"] += 1
put("hub.json", hub)
d = look()
check("one that is replaced doubles nothing, and what was there once stays", (d["today"], d["kinds"]), (255, [5, 0, 1, 0]))
one["main"].append(["newer", NOW - 10, "feat: one on top", moment + 1])
one["pushed"] += 1
put("hub.json", hub)
d = look()
check("and after it a look reads only what is new", (d["today"], calls()), (256, 3))

# Two repositories with the same commit, one that stands apart, and one of others
hub["repos"]["me/two"] = {"pushed": NOW - 5, "main": [["x1", *A], ["x2", NOW - 40, "feat: only there"]]}
hub["repos"]["me/saves"] = {"pushed": NOW - 4, "main": [["s1", NOW - 15, "save"], ["s2", NOW - 14, "save"]], "sides": {"side": [["s3", NOW - 13, "save"]]}}
hub["repos"]["them/their"] = {"pushed": NOW - 3, "main": [["t1", NOW - 12, "fix: for them"]]}
hub["repos"]["me/fork"] = {"pushed": NOW - 2, "main": [["f1", NOW - 11, "feat: in a fork"]], "fork": True}
put("hub.json", hub)
repository("saves", [(NOW - 15, "save"), (NOW - 9, "save that is not pushed")])
os.remove(BOX + "/data/repositories.json")
moment += 3600
d = look()
today = read("today.json")
check("in 2 repositories it counts once, in one of others too, in a fork not", (d["today"], sorted(p for p, *_ in d["projects"]) or None, [c[1] for c in today["commits"] if c[0] in (NOW - 40, NOW - 12, NOW - 11)]), (258, None, ["two", "their"]))
check("what stands apart counts nowhere, and its number is kept", (today["apart"], [c for c in today["commits"] if c[1] == "saves" and c[3] != 4], sum(d["today_kinds"])), (3, [], 259))
check("what GitHub's own number has beside ours", {k: d["github"].get(k) for k in ("total", "other", "twice", "apart")}, {"total": 9, "other": 2, "twice": 1, "apart": 3})

# One repository that GitHub does not give: the others count, and the number is never shown as whole
two = hub["repos"]["me/two"]
two["main"].append(["x3", NOW - 39, "feat: late"])
two["pushed"] += 9
one["main"].append(["late", NOW - 38, "feat: late too", moment + 2])
one["pushed"] += 1
hub["silent"] = ["me/two"]
put("hub.json", hub)
d = look()
check("one that GitHub does not give keeps what it had, and the others go on", (d["today_kinds"][0], d["github"]["says"].startswith("Not complete yet: 1 of")), (259, True))
del hub["silent"]
put("hub.json", hub)
d = look()
check("  it is asked again at the next look, and then the number is whole", (d["today_kinds"][0], d["github"]["says"]), (260, ""))

# GitHub that does not answer
good, at = d["today_kinds"], moment
put("hub.json.slow", "30")
begin = time.time()
d = look(METRICS_LIMIT="1")
check("one that says nothing is left after the time for a call", time.time() - begin < 8)
check("  and the last numbers stay", (d["today_kinds"], d["github"]["read"], d["github"]["says"]), (good, True, ""))
moment += 1000
begin = time.time()
d = count()
check("a count does not wait for it", (time.time() - begin < 4, d["today_kinds"]), (True, good))
check("  and says from when they are, and why", (time.strftime("%H:%M", time.localtime(at)) in d["github"]["says"], "did not answer in 1 seconds" in d["github"]["says"]), (True, True))
time.sleep(1)
asking = [l.split(None, 1)[0] for l in subprocess.run(["ps", "-axo", "pid,args"], capture_output=True, text=True).stdout.split("\n") if ROOT + "/github.py" in l]
check("  but it asked again beside it", len(asking), 1)
for pid in asking:
    os.kill(int(pid), 15)
time.sleep(0.5)
os.remove(HUB + ".slow")
put("hub.json.broken", "")
check("one that fails is said too", ("no way to GitHub" in look()["github"]["says"], read("now.json")["today_kinds"]), (True, good))
os.remove(HUB + ".broken")
os.remove(BOX + "/bin/gh")
check("and a Mac without gh", "gh is not there" in look(PATH=BOX + "/bin:/usr/bin:/bin")["github"]["says"])
os.symlink(ROOT + "/checks/gh.py", BOX + "/bin/gh")
put("data/settings.conf", "apart = saves\n")
moment += 1000
d = count()
check("without the line again the numbers of GitHub stay, with their time", (d["today_kinds"], "no line github" in d["github"]["says"]), (good, True))
put("data/settings.conf", "github = me\napart = saves\n")
check("and the next good look takes that away", look()["github"]["says"], "")

# Days of before, counted anew for the new form
def old(i, **what):
    d = {"form": 2, "until": midnight(i - 1), "day": time.strftime("%Y-%m-%d", time.localtime(midnight(i))), "target": 240, "rest": None, "commits": [], "sessions": None, "active": None, "hours": None, "to_main": [], "ways_at": 0, "asked": []}
    put("data/days/" + d["day"] + ".json", d | what)


for f in os.listdir(BOX + "/data/days"):
    os.remove(f"{BOX}/data/days/{f}")
shutil.rmtree(BOX + "/data/days-before-github", ignore_errors=True)
noon = lambda i: midnight(i) + 43200
repository("here", [(noon(1), "feat: yesterday"), (noon(1) + 5, "fix: too"), (noon(2), "feat: before that")], "days")
two["main"] += [["y1", noon(1), "feat: yesterday"], ["y2", noon(20), "feat: long ago"]]
two["pushed"] = NOW + 11
put("hub.json", hub)
# Yesterday ph's log begins in the middle. The day before was quiet, and the log no longer has it.
old(1, commits=[[noon(1), "here", False], [noon(1) + 5, "here", True], [noon(1) + 7, "gone", False], [noon(1) + 7, "gone", False], [noon(1) + 9, "saves", False]], sessions=[2.0] * 24, active=900, hours={"here": 48.0}, to_main=[1.0, 2.0, 2.0], asked=[3.0, 4.0])
old(2, commits=[[noon(2), "here", False]], sessions=[0.0] * 24, active=0, hours={})
old(20, commits=[[noon(20), "two", False], [noon(20) + 1, "gone", False]], sessions=[1.0] * 24, active=600, hours={"two": 24.0}, to_main=[9.0])
before = {f: open(f"{BOX}/data/days/{f}").read() for f in os.listdir(BOX + "/data/days")}
aside = lambda: {f: open(f"{BOX}/data/days-before-github/{f}").read() for f in os.listdir(BOX + "/data/days-before-github")}
look()
d = day(1)
check("a day that is counted anew has the new kinds, and each commit that git no longer has", sorted((c[0] - noon(1), c[1], c[3]) for c in d["commits"]), [(0, "here", 0), (5, "here", 3), (7, "gone", 3), (7, "gone", 3), (9, "saves", 4)])
check("  it keeps its hours, where the log begins in the middle of it", (d["sessions"], d["active"], d["hours"], d["to_main"], d["asked"]), ([2.0] * 24, 900, {"here": 48.0}, [1.0, 2.0, 2.0], [3.0, 4.0]))
check("a quiet day is kept whole", [day(2)[k] for k in ("sessions", "active", "hours")], [[0.0] * 24, 0, {}])
check("a day without hours has none after it either", [day(3)[k] for k in ("sessions", "active", "hours")], [None] * 3)
check("the days of before are laid aside whole", aside() == before)
two["main"].append(["y3", noon(2), "feat: before that"])
two["main"].append(["y4", noon(7), "feat: from elsewhere"])
two["pushed"] += 1
put("hub.json", hub)
look()
check("a day that is kept follows what comes to GitHub later, also what this Mac has not", ([(c[0] - noon(2), c[3]) for c in day(2)["commits"]], [(c[1], c[3]) for c in day(7)["commits"]]), ([(0, 0)], [("two", 0)]))
r = subprocess.run([sys.executable, ROOT + "/report.py", "month", "0", "--page"], capture_output=True, text=True, env={**env, "METRICS_NOW": str(moment)})
page = json.loads(r.stdout) if r.returncode == 0 else {"charts": [{"title": "Commits", "value": r.stderr}]}
check("the reports count the same", (page["charts"][0]["value"], [v for v in page["charts"][1]["part"] if v] if len(page["charts"]) > 1 else None), ("264", [1, 1, 1, 1, 260]))
check("  and a bar has what only waits for a push, and what is on side branches", (page["charts"][1].get("second", [])[-2:], page["charts"][1].get("values", [])[-2:]), ([0, 0], [4, 261]))
d = day(20)
check("and an old day that they count anew loses nothing", ([(c[1], c[3]) for c in d["commits"]], d["active"], d["to_main"]), ([("two", 0), ("gone", 3)], 600, [9.0]))
check("what was laid aside is not written again", aside() == before)

# A look takes several rounds, and the count of a minute may come between two of them
two["main"].append(["z1", noon(2) + 60, "feat: in the first round"])
two["pushed"] += 1
one["main"] = [["r" + c[0], *c[1:]] for c in one["main"]] + [["z2", noon(2) + 61, "feat: in the last round"]]
one["pushed"] += 1
put("hub.json", hub)
put("hub.json.between", [sys.executable, ROOT + "/count.py"])
look()
check("a count came in the middle of the look", os.path.exists(HUB + ".between"), False)
check("  and a day that is kept has what came before it and after it", [c[0] - noon(2) for c in day(2)["commits"] if c[0] >= noon(2) + 60], [60, 61])

token = subprocess.run(["grep", "-rl", "made-up-token", BOX], capture_output=True, text=True).stdout.split()
check("the token is in no file and no command line", [f for f in token if not f.endswith("/bin/gh")], [])
shutil.rmtree(BOX)
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
