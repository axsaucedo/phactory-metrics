#!/usr/bin/env python3
"""Counts made-up repositories and a made-up log of ph, and looks whether the word, the comparison and the cause are right.

  checks/now.py    all of it, in tmp/check
"""
import gzip, json, os, shutil, subprocess, sys, time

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
        f.write("# made up\ntarget = 240\nusual = 5\ncopies = carried aside\nleft_out = attic\ncost = 0.80\n")  # 10 an hour, so 2 sessions are needed
    env = {**os.environ, "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_CLAUDE": BOX + "/claude", "METRICS_COPILOT": BOX + "/copilot", "METRICS_DATA": BOX + "/data", "METRICS_SETTINGS": BOX + "/settings.conf", "METRICS_WAITS": BOX + "/waits.json",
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
check("nobody works", (d["cause"], d["cause_lines"], d["short"]), ("Nobody works", ["since 14:40"], "since 14:40"))
world(3, turns=busy(1))
d = count()
check("too few sessions", (d["cause"], d["cause_lines"]), ("Too few agents in the last 60 min", ["1.0 in this hour, about 2 needed"]))
for n, cause in ((2, "Each session is slow"), (1, "Too few agents in the last 60 min")):  # 7 commits an hour, so 2.3 sessions
    world(3, turns=busy(n))
    with open(BOX + "/seven.conf", "w") as f:
        f.write("target = 168\nusual = 3\n")
    check(f"{n} at work where about 2 are needed, as the gauge says", count(METRICS_SETTINGS=BOX + "/seven.conf")["cause"], cause)
world(4, turns=busy(4), errors=[NOW - 60, NOW - 7200])
d = count()
check("enough sessions, each slow", (d["cause"], d["cause_lines"]), ("Each session is slow", ["1 commits an hour each, usually 5", "1 error in this hour"]))
# The same log in days beside the present one: packed, plain, and one that is just being packed
whole = count()
log_ = BOX + "/ph/log.jsonl"
with open(log_) as f:
    parts = f.readlines()
cut = [0, len(parts) // 3, 2 * len(parts) // 3, len(parts)]
day_ = lambda i: time.strftime("%Y-%m-%d", time.gmtime(NOW - i * 86400))
with gzip.open(f"{BOX}/ph/log-{day_(2)}.jsonl.gz", "wt") as f:
    f.writelines(parts[:cut[1]])
with open(f"{BOX}/ph/log-{day_(1)}.jsonl", "w") as f:
    f.writelines(parts[cut[1]:cut[2]])
with open(f"{BOX}/ph/log-{day_(1)}.jsonl.gz", "wb") as f:
    f.write(b"half")
with open(f"{BOX}/ph/log-2020-01-01.jsonl", "w") as f:
    f.write("too old to be read\n" + parts[0].replace("working", "error"))
with open(log_, "w") as f:
    f.writelines(parts[cut[2]:])
split = count()
check("a log that lies in days gives the same", {k: split[k] for k in split if split[k] != whole[k]}, {})
for name in os.listdir(BOX + "/ph"):
    if name.startswith("log-"):
        os.remove(f"{BOX}/ph/{name}")
with open(log_, "w") as f:
    f.writelines(parts)
check("the same in one line", d["short"], "1 an hour, usually 5")
world(10, turns=busy(1))
check("on target, so nothing holds it up", count()["cause"], "Nothing")
world(3, turns=[("phantom", NOW - 3600, None)])
check("the phantom does not count as a session at work", count()["cause"], "Nobody works")

# What is counted
world(5, turns=busy(1))
repository("other", some(3, NOW, "feat: by another"), OTHER)
repository("carried/one", some(3, NOW, "feat: a thing"))
repository("tmp/trial", some(4, NOW, "test: made up"))
d = count()
check("a copy counts once, a stranger and a trial not at all", (d["last"], d["projects"]), (5, [["one", 5, 0]]))
os.remove(BOX + "/data/repositories.json")
repository("carried/late", [(NOW - 20, "feat: a thing 0 " + str(NOW)), (NOW - 10, "feat: made only there")])
check("what is carried over later counts once, by its title", count()["last"], 6)
repository("aside/before", [*some(3, NOW), *some(2, NOW, "fix: a thing"), (NOW - 15, "feat: a thing 0 " + str(NOW)), (NOW - 5, "feat: made only there")])
os.remove(BOX + "/data/repositories.json")
d = count()
check("copies names several folders, and the project gives its own name to what lies in each of them", (d["last"], dict((p[0], p[1]) for p in d["projects"])), (6, {"one": 5, "before": 1}))
shutil.rmtree(BOX + "/work/carried/late"), shutil.rmtree(BOX + "/work/aside")
with open(BOX + "/data/me", "w") as f:
    f.write(OTHER + "\n")
check("a further address of yours counts", count()["last"], 8)

world(5, turns=busy(1))
count()
os.rename(BOX + "/work/one", BOX + "/work/moved")
check("a folder that was moved is found at once, not after an hour", count()["projects"], [["moved", 5, 0]])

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

# The target that was set, and the hours of rest. 240 a day are 10 an hour.
def targets(*held):
    with open(BOX + "/data/targets.json", "w") as f:
        json.dump(held, f)


world(9, turns=busy(1))
targets([NOW - 60, 480, None])
d, was = count(), count("--at", str(NOW - 61))
check("a new target changes the word from then on", (d["word"], d["target_day"], d["target_hour"]), ("Behind", 480, 20))
check("and not before", (was["word"], was["target_day"], was["target_hour"]), ("Nearly", 240, 10))
world(10, turns=busy(1))
targets([0, 240, [2, 6]])
d = count()
check("with four hours of rest the other twenty need more", (d["word"], d["target_hour"], d["by_midnight"]), ("Nearly", 12, 100))
targets([0, 240, [22, 6]])
d = count()
check("a rest over midnight", (d["target_hour"], d["by_midnight"]), (15, 80))
world(0, turns=busy(1))
targets([0, 240, [14, 16]])
d = count()
check("a rest is not judged", (d["word"], d["cause"], d["cause_lines"][0]), ("Resting", "Nothing", "your hours of rest, until 16:00"))
targets([0, 240, [12, 14]])
check("half an hour after the rest half of it is needed", (count("--at", str(NOW - 1800))["word"], count("--at", str(NOW - 1800))["target_hour"]), ("Stopped", 5))


world(10, turns=busy(1))
with open(BOX + "/data/settings.conf", "w") as f:
    f.write("target = 480\n")
d = count()
check("what is set in data goes over settings.conf, line by line", (d["target_day"], d["usual"]), (480, 5))


def ask(*words):
    r = subprocess.run([sys.executable, ROOT + "/count.py", "--target", *words], capture_output=True, text=True, env={**os.environ, "METRICS_DATA": BOX + "/data", "METRICS_SETTINGS": BOX + "/settings.conf"})
    return r.stderr.strip()


world(0)
count()
for words, says in ((["0"], "from 1 to 100,000 commits a day"), (["300", "2"], "a rest needs two hours, from and to"), (["300", "2", "2"], "a rest cannot begin and end at the same hour"), (["300", "2", "25"], "an hour is from 0 to 24"), (["many"], "only whole numbers")):
    check("refused: " + " ".join(words), (ask(*words), os.path.exists(BOX + "/data/targets.json")), (says, False))
said = [ask("240"), os.path.exists(BOX + "/data/targets.json"), ask("300", "2", "6"), ask("300", "2", "6"), ask("240")]
with open(BOX + "/data/targets.json") as f:
    held = json.load(f)
check("each change is kept once, and the same again is none", (said, [h[1:] for h in held]), (["", False, "", "", ""], [[300, [2, 6]], [240, None]]))
with open(BOX + "/data/targets.json", "w") as f:
    f.write("[[")
check("a broken list of targets is not written over", ("cannot be read" in ask("300"), os.path.getsize(BOX + "/data/targets.json")), (True, 2))

# A quiet stretch in ph's log ends no turn by itself: what the session says next decides
def quiet(*rows, gap=(NOW - 2700, NOW - 1500)):
    """One session at work from 50 minutes ago, a log that says something each minute but in the gap, and then these rows."""
    world(1)
    every = [(t, {"op": "version"}) for t in range(NOW - 7200, NOW + 1, 60) if not gap or not gap[0] < t < gap[1]]
    with open(BOX + "/ph/log.jsonl", "w") as f:
        f.writelines(json.dumps({"t": t * 1000, **r}) + "\n" for t, r in sorted([*every, (NOW - 3000, {"pane": "a", "state": "working"}), *rows], key=lambda r: r[0]))
    return count()["sessions"]


done = (NOW - 1200, {"pane": "a", "state": "done"})
check("a turn that ends after a quiet stretch went on through it", quiet(done), 0.5)
check("one that begins again after it had ended before it", quiet((NOW - 1500, {"pane": "a", "state": "working"}), done), 0.2)
check("a start of ph ends a turn at the last line before it", quiet((NOW - 1501, {"op": "start"}), done), 0.1)
check("also without a quiet stretch", quiet((NOW - 2690, {"op": "start"}), done, gap=None), 0.1)
check("and one that says nothing more is still at work", quiet(), 0.8)

# ph empties the name of a pane that is closed and keeps who it was. What the phantom held was never yours.
world(1)
with open(BOX + "/waits.json", "w") as f:
    json.dump({"open": [], "past": [{"pane": p, "who": w, "since": NOW - 1000, "left": NOW - 800, "kind": "needs", "group": "holds", "held": h}
                                    for p, w, h in (("open", "open", 0), ("", "closed", 0), ("", "phantom", 0), ("held", "held", NOW - 990), ("", "", 0))]}, f)
check("who waited counts also when the session is closed since, and not what the phantom held", count()["waiting"][-3], 2)

# The work that is scheduled: what each accepted piece still holds, and the commits that so many hours made in the last day
def page(name, session="", state="going", guess="", given=None, said=(), ended=None, project="one"):
    utc = lambda t: time.strftime("%Y-%m-%d %H:%M", time.gmtime(t)) if t else ""
    os.makedirs(BOX + "/ph/phantom/work", exist_ok=True)
    with open(f"{BOX}/ph/phantom/work/{name}.md", "w") as f:
        f.write(f"id: {name}\nproject: {project}\nstate: {state}\nsession: {session}\nguess: {guess}\nstarted: {utc(given)}\nended: {utc(ended)}\n\n## Pieces, each with its check\n\n## Reports\n\n" + "".join(f"- {utc(t)} {what}: made up\n" for t, what in said))


def plan():
    with open(BOX + "/ls.json", "w") as f:
        f.write("[]")
    count("live", METRICS_NOW=str(NOW), METRICS_LS=BOX + "/ls.json")
    with open(BOX + "/data/now.json") as f:
        return json.load(f).get("scheduled")


# In the last day two sessions worked 10 hours together and made 40 commits, so 4 an hour.
world(30, before=10, turns=[("a", NOW - 6 * 3600, NOW - 60), ("b", NOW - 5 * 3600, NOW - 3600), ("b", NOW - 30 * 60, NOW - 29 * 60 + 60)])
check("without ph work there is no such line", plan(), None)
page("aaa", "a", guess=480, given=NOW - 3 * 3600)  # 8 hours, of which 3 are worked
page("bbb", state="next", guess=120)
got = plan()
check("a piece that runs counts what is left of its guess, one that is next all of it", (got["hours"], got["pieces"], got["over"]), (7.0, 2, 0))
check("and the commits are those that such hours made", (got["each"], got["commits"]), (4.0, 28))
for name, said in (("ccc", "review"), ("ddd", "done"), ("eee", "question")):
    page(name, "b", guess=600, given=NOW - 7200, said=[(NOW - 6000, "going"), (NOW - 60, said)])
page("fff", state="dropped", guess=600)
with open(BOX + "/ph/phantom/work/skipped.md", "w") as f:
    f.write("no piece\n")
page("ggg", state="next", guess=600)
os.makedirs(BOX + "/ph/phantom/board", exist_ok=True)
with open(BOX + "/ph/phantom/board/card.json", "w") as f:
    json.dump({"work": "ggg", "state": "open"}, f)
check("what waits for you, is done or dropped does not count", plan()["hours"], 7.0)
page("hhh", state="next", guess="")
check("one without a guess counts as the usual one of its project", (plan()["pieces"], plan()["hours"]), (3, 17.0))
os.remove(BOX + "/ph/phantom/work/hhh.md")
page("iii", "b", state="done", guess=60, given=NOW - 5 * 3600, said=[(NOW - 3 * 3600, "done")], ended=NOW - 3600)  # it still took an hour after its guess
page("jjj", "b", guess=30, given=NOW - 5 * 3600)
check("one over its guess counts as long as the finished ones that ran over still took", (plan()["over"], plan()["hours"]), (1, 8.0))

# Back in time: 24 hours in one reading are the same as each by itself
world(6, before=11, yesterday=4, turns=[("a", NOW - 9000, NOW - 5000), ("b", NOW - 12000, None), ("c", NOW - 80000, NOW - 70000)], errors=[NOW - 9500])
targets([NOW - 5400, 480, [3, 5]])
waiting([("a", NOW - 900, "needs", "idle")], [("b", NOW - 9000, NOW - 3000)])
hours = count("--hours", str(NOW))
check("an earlier hour is what the counting gives for that second", [i for i in range(24) if hours[i] != count("--at", str(NOW - i * 3600))], [])
check("the hours differ, and who waited then", ([h["last"] for h in hours[:3]], [[w[0] for w in h["waits"]] for h in hours[:3]]), ([6, 11, 0], [["a"], ["b"], ["b"]]))

# What cannot be read is said
world(5, turns=busy(1))
os.remove(BOX + "/ph/log.jsonl")
d = count()
check("without ph's log the word holds and the cause is unknown", (d["word"], d["cause"], d["cause_lines"]), ("Behind", "Unknown", ["ph's log cannot be read: No such file or directory"]))
world(5, turns=busy(1))
torn = "log-" + time.strftime("%Y-%m-%d", time.gmtime(NOW - 86400)) + ".jsonl.gz"
for what, data in (("cut short", gzip.compress(b"x" * 9999)[:-12]), ("broken inside", gzip.compress(b"")[:10] + b"\xff" * 30)):
    with open(f"{BOX}/ph/{torn}", "wb") as f:
        f.write(data)
    d = count() or {}
    check(f"a packed day that is {what} is named, and the commits still count", (d.get("last"), d.get("cause_lines")), (5, [f"ph's log cannot be read: {torn} is broken"]))
world(5, turns=busy(1))
shutil.rmtree(BOX + "/work")
d = count()
check("without the folder of the work it is unknown and not stopped", (d["word"], "last" in d), ("Unknown", False))
# A count that fails takes nothing away: neither a minute after a good one, nor when the list of the repositories is over an hour old
def live(at):
    count("live", METRICS_NOW=str(at), METRICS_LS=BOX + "/ls.json")
    with open(BOX + "/data/now.json") as f:
        return json.load(f), os.path.getsize(BOX + "/data/logs.json")


world(5, turns=busy(1))
with open(BOX + "/ls.json", "w") as f:
    f.write("[]")
good, said = live(NOW)
os.rename(BOX + "/work", BOX + "/away")
for later in (60, 7200):
    d, size = live(NOW + later)
    check(f"a count that fails after {later} seconds leaves the good numbers, their time and what git said", ({k: d.get(k) for k in good} == good, size), (True, said))
    check("  and says why, and when", (d.get("failed"), d.get("tried")), (BOX + "/work cannot be read", NOW + later))
os.rename(BOX + "/away", BOX + "/work")
d, _ = live(NOW)
check("the next good count takes that away again", (d.get("last"), "failed" in d), (5, False))
world(5, turns=busy(1))
repository("broken", some(1, NOW))
count()
os.remove(BOX + "/work/broken/.git/HEAD")
d = count()
check("one repository that cannot be read is named", (d["last"], d["unread"]), (5, ["broken"]))

# What a repository holds decides nothing but its own numbers
world(5, turns=busy(1))
one = BOX + "/work/one"
raw = lambda *a, say=b"": subprocess.run(["git", "-C", one, *a], input=say, capture_output=True, check=True).stdout.decode().strip()
who = f"Me <{ME}> {NOW - 60} +0000"
with open(BOX + "/says", "w") as f:
    f.write(f"#!/bin/sh\ntouch '{BOX}/started'\nexit 1\n")
os.chmod(BOX + "/says", 0o755)
raw("config", "log.showSignature", "true"), raw("config", "gpg.program", BOX + "/says")
raw("update-ref", "refs/heads/signed", raw("hash-object", "-t", "commit", "-w", "--stdin", say=f"tree {raw('rev-parse', 'main^{tree}')}\nauthor {who}\ncommitter {who}\ngpgsig -----BEGIN PGP SIGNATURE-----\n \n made up\n -----END PGP SIGNATURE-----\n\nfeat: signed\n".encode()))
raw("update-ref", "refs/heads/odd", raw("hash-object", "-t", "commit", "-w", "--stdin", say=f"tree {raw('rev-parse', 'main^{tree}')}\nauthor {who}\ncommitter {who}\n\nfeat: one\rtwo\n".encode()))
check("a title with a carriage return in it is one commit as any other", (count() or {}).get("last"), 7)
raw("update-ref", "-d", "refs/heads/odd")
check("a signed commit counts, and no program of its repository starts", (count()["last"], os.path.exists(BOX + "/started")), (6, False))

# Live: ph's own word, and the days that are kept
now = int(time.time())
world(0)
start = int(time.mktime((*time.localtime(now)[:3], 0, 0, 0, 0, 0, -1)))
repository("days", [(start - 3600, "feat: yesterday"), (start - 1, "fix: the last second"), (start, "feat: today")])
with open(BOX + "/ph/log.jsonl", "w") as f:
    for t, r in ((now - 100, {"pane": "a", "state": "working"}), (now - 90, {"pane": "cut", "state": "working"}), (now - 50, {"op": "restart"}), (now - 1, {"op": "version"})):
        f.write(json.dumps({"t": t * 1000, **r}) + "\n")
with open(BOX + "/ls.json", "w") as f:
    json.dump([{"pane": p, "state": s, "level": l} for p, s, l in (("a", "working", "worker"), ("cut", "idle", "worker"), ("b", "blocked", "coordinator"), ("shell", "idle", ""), ("free", "working", ""), ("phantom", "working", "phantom"))], f)
waiting([("b", now - 50, "needs", "blocked"), ("b", now - 90, "permission", "blocked"), ("shut", now - 99, "needs", "gone")])
targets([now - 5, 480, None])
check("counting prints nothing", count("live", METRICS_LS=BOX + "/ls.json"), None)
with open(BOX + "/data/now.json") as f:
    d = json.load(f)
check("who waits and who has no work", d["cause_lines"][-1], "1 waits for you, 1 has no work")
check("how many work at this moment, without the phantom as in their average, and how many rest", d["agents"], {"now": 2, "rest": 1})
check("without Claude Code the cost says so, and has no number", d["cost"], {"why": "no records of Claude Code here"})
check("who waits, the longest, once, and none that is closed", d["waits"], [["b", now - 90, "a permission"]])
with open(BOX + "/waits.json") as f:
    rows = json.load(f)
with open(BOX + "/waits.json", "w") as f:
    json.dump(rows | {"open": [{"pane": "", "who": "tide", "waiting_since": now - 70, "kind": "needs", "group": "holds", "state": "done"}]}, f)
count("live", METRICS_LS=BOX + "/ls.json")
check("a question whose session has no pane any more keeps its name", json.loads(open(BOX + "/data/now.json").read())["waits"], [["tide", now - 70, "a question"]])
with open(BOX + "/waits.json", "w") as f:
    json.dump(rows, f)
kept = sorted(os.listdir(BOX + "/data/days"))
check("seven finished days are kept, and not today", (len(kept), time.strftime("%Y-%m-%d.json") in kept), (7, False))
with open(f"{BOX}/data/days/{kept[-1]}") as f:
    day = json.load(f)
check("today has the new target, and yesterday keeps its own", (d["target_day"], day["target"]), (480, 240))
check("yesterday has its commits and its target, and no sessions, since the log begins today", ([c[1:] for c in day["commits"]], day["target"], day["sessions"]), ([["days", False], ["days", True]], 240, None))
before = os.stat(f"{BOX}/data/days/{kept[-1]}").st_mtime_ns
count("live", METRICS_LS=BOX + "/ls.json")
check("a day that is kept is not written again", os.stat(f"{BOX}/data/days/{kept[-1]}").st_mtime_ns, before)
# But a question of its evening may be answered the next day.
with open(BOX + "/waits.json") as f:
    rows = json.load(f)
rows["past"].append({"pane": "", "who": "late", "since": start - 3600, "left": start + 60, "kind": "needs", "group": "holds"})
with open(BOX + "/waits.json", "w") as f:
    json.dump(rows, f)
count("live", METRICS_LS=BOX + "/ls.json")
with open(f"{BOX}/data/days/{kept[-1]}") as f:
    late = json.load(f)
check("a question that is answered after midnight comes into its day, and nothing else changes", (late["asked"], {**late, "asked": 0} == {**day, "asked": 0}), ([61.0], True))
with open(f"{BOX}/data/days/{kept[-1]}", "w") as f:  # as a version before this one has kept it, when ph's log still had that day
    json.dump(day | {"form": 0, "sessions": [2] * 24, "active": 600, "hours": {"one": 48}, "to_main": [5, 7], "asked": [3, 90]}, f)
count("live", METRICS_LS=BOX + "/ls.json")
with open(f"{BOX}/data/days/{kept[-1]}") as f:
    anew = json.load(f)
check("a day that is counted anew for another form keeps what ph no longer has", [anew["form"] == day["form"], *(anew[k] for k in ("sessions", "active", "hours", "to_main", "asked"))], [True, [2] * 24, 600, {"one": 48}, [5, 7], [3, 90]])
# A day of form 3 has 5 values for each commit. It is read, and never counted anew, since its commits may be gone from git.
yesterday = f"{BOX}/data/days/{sorted(os.listdir(BOX + '/data/days'))[-1]}"
begin = int(time.mktime((2026, 3, 10, 0, 0, 0, 0, 0, -1)))
for form, commits in ((2, [[begin + 60, "gone", False], [begin + 7200, "gone", True]]), (3, [[begin + 60, "gone", False, 0, "aa"], [begin + 7200, "gone", True, 3, "bb"], [begin + 7300, "saves", False, 4, "cc"]])):
    with open(yesterday, "w") as f:
        json.dump(day | {"form": form, "day": "2026-03-10", "commits": commits, "asked": [1] * 99}, f)
    with open(yesterday) as f:
        before = f.read()
    count("live", METRICS_LS=BOX + "/ls.json")
    with open(yesterday) as f, open(BOX + "/data/now.json") as n:
        check(f"a kept day of form {form} stays as it is, and its commits count", (f.read() == before, json.load(n)["sums"]["yesterday"][-1]), (True, 2))

shutil.rmtree(BOX)
# What is not on main yet, by project, and a folder with old work
def branch(name, commits):
    say = "".join(f"commit refs/heads/side\nauthor Me <{ME}> {at} +0000\ncommitter Me <{ME}> {at} +0000\ndata {len(t)}\n{t}\n" + ("from refs/heads/main^0\n" if not i else "") for i, (at, t) in enumerate(commits))
    subprocess.run(["git", "-C", f"{BOX}/work/{name}", "fast-import", "--quiet"], input=say, text=True, check=True)


world(4)
repository("two", some(1, NOW, "feat: on main"))
repository("alone", some(2, NOW, "feat: of its own"))
for name in ("one", "two"):
    subprocess.run(["git", "-C", f"{BOX}/work/{name}", "remote", "add", "origin", f"https://github.com/me/{name}.git"], check=True)
branch("two", some(3, NOW, "feat: beside"))
branch("one", some(1, NOW - 86400, "feat: of yesterday"))
d = count()
check("what is not on main stands by project, the most first, and says who has no repository at GitHub", d["not_on_main"], [["two", 3, True], ["alone", 2, False]])
check("its sum is the strip's first less its second", sum(p[1] for p in d["not_on_main"]), d["sums"]["all"][-1] - d["sums"]["main"][-1])
os.makedirs(BOX + "/work/attic"), os.rename(BOX + "/work/two", BOX + "/work/attic/two")
repository("three", some(1, NOW, "feat: on main") + some(3, NOW, "feat: beside"))
d = count()
check("a folder that is left out gives its work no name", (sorted(p[0] for p in d["projects"]), d["last"]), (["alone", "one", "three"], 10))
shutil.rmtree(BOX + "/work/attic"), os.rename(BOX + "/work/alone", BOX + "/work/attic")
check("and a repository can be left out by its own name", sorted(p[0] for p in count()["projects"]), ["one", "three"])
check("the same with a slash at the end of the folder of all of them", sorted(p[0] for p in count("--at", str(NOW), METRICS_WORK=BOX + "/work/")["projects"]), ["one", "three"])
inside = BOX + "/attic"
os.rename(BOX + "/work", inside)
check("a folder of that name above all of them leaves only that one out", count("--at", str(NOW), METRICS_WORK=inside)["last"], 8)

shutil.rmtree(BOX)
# What git said is kept until something changes, and then it is asked again
world(3)
repository("two", some(4, NOW, "feat: another"))
one, live = BOX + "/work/one", lambda **env: (count("", METRICS_NOW=str(NOW), **env), json.load(open(BOX + "/data/now.json")))[1]
once = {"GIT_AUTHOR_DATE": f"{NOW - 60} +0000", "GIT_COMMITTER_DATE": f"{NOW - 60} +0000", "GIT_AUTHOR_NAME": "Me", "GIT_COMMITTER_NAME": "Me", "GIT_AUTHOR_EMAIL": ME, "GIT_COMMITTER_EMAIL": ME}
do = lambda *a, **e: subprocess.run(["git", "-C", one, *a], check=True, capture_output=True, text=True, env={**os.environ, **once, **e}).stdout.strip()
live()
with open(BOX + "/trace", "w"):
    pass
first = live()["last"]
count("", METRICS_NOW=str(NOW), GIT_TRACE=BOX + "/trace")
with open(BOX + "/trace") as f:
    check("where nothing changed git is not asked", (first, sum(" log " in l for l in f)), (7, 0))
tree = do("rev-parse", "main^{tree}")
do("update-ref", "refs/heads/main", do("commit-tree", tree, "-p", "main", "-m", "feat: one more"))
check("a new commit counts at once", (live()["last"], live()["landed"][0][2]), (8, "one more"))
do("update-ref", "refs/heads/feat/deep/branch", do("commit-tree", tree, "-p", "main", "-m", "feat: on a branch"))
check("one on a new branch too", live()["last"], 9)
do("pack-refs", "--all")
check("packed refs change no number", live()["last"], 9)
do("update-ref", "refs/heads/feat/deep/branch", do("commit-tree", tree, "-p", "main", "-m", "feat: a third", "-m", "x"))
check("a rewritten commit takes the place of the old one", live()["last"], 9)
do("branch", "-D", "feat/deep/branch")
check("a branch that goes takes its commit along", live()["last"], 8)
do("update-ref", "refs/heads/main", do("commit-tree", tree, "-p", "main", "-m", "feat: by another address", GIT_AUTHOR_EMAIL="second@example.test"))
check("one by an address that is not yours does not count", live()["last"], 8)
do("config", "user.email", "second@example.test")
check("and does once the repository has it", live()["last"], 9)
with open(BOX + "/data/logs.json", "w") as f:
    f.write('{"half')
check("a broken memory is no end of it", live()["last"], 9)

# What fails for a moment is no 0: the last numbers stay, with the reason.
was = live()
with open(BOX + "/broken", "w") as f:
    f.write("[user\n")
d = live(GIT_CONFIG_GLOBAL=BOX + "/broken")
check("settings of git that cannot be read take no commit away", (d["last"], d["today"], d.get("failed")), (was["last"], was["today"], "git's settings cannot be read"))
with open(BOX + "/closed", "w") as f:
    f.write("")
os.chmod(BOX + "/closed", 0o000)
check("nor do settings that may not be read", live(GIT_CONFIG_GLOBAL=BOX + "/closed").get("failed"), "git's settings cannot be read")
os.remove(BOX + "/data/repositories.json")
os.chmod(BOX + "/work", 0o300)
d = live()
os.chmod(BOX + "/work", 0o700)
check("a folder of work that cannot be listed is not one without commits", (d["last"], d["today"], d.get("failed")), (was["last"], was["today"], BOX + "/work cannot be read"))
d = live()
check("and the next count is whole again", (d["last"], d.get("failed")), (was["last"], None))
os.rename(BOX + "/work", BOX + "/away")
os.makedirs(BOX + "/work")
d = live()
os.rmdir(BOX + "/work")
os.rename(BOX + "/away", BOX + "/work")
check("a folder of work that is empty for a moment, as a disk that is not there, is no 0", (d["last"], d.get("failed")), (was["last"], BOX + "/work has no repositories any more"))
check("and its repositories are back at once", live()["last"], was["last"])
with open(BOX + "/ls.json", "w") as f:
    f.write("[]")
check("a ph that has only begun and names no session has not 0 at work", "agents" in live(METRICS_LS=BOX + "/ls.json"), False)
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
