#!/usr/bin/env python3
"""Makes up 38 days of a factory in tmp/demo: repositories, a log of ph, and sessions that wait. Nothing in it is real.

tmp/demo/env has what count.py, report.py and now need to take it for the real one, with a clock that stands still. The same
numbers each time, and once made it stays: delete tmp/demo to make it anew.
"""
import json, os, random, shlex, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX, NOW, DAYS = ROOT + "/tmp/demo", int(time.mktime((2026, 3, 11, 14, 40, 0, 0, 0, -1))), 38
if os.path.exists(BOX + "/env") and "METRICS_COPILOT" in open(BOX + "/env").read():  # one of an earlier version has no records of its own
    sys.exit()
dice = random.Random(7)
midnight = lambda i: int(time.mktime((2026, 3, 11 - i, 0, 0, 0, 0, 0, -1)))
PROJECTS = {"lighthouse": 9, "paper-boat": 6, "tide-table": 5, "harbour": 4, "little-kite": 3, "compass-rose": 2, "salt-and-rope": 2, "foghorn": 1}
SESSIONS = [(p, p) for p in PROJECTS] + [(f"{p}-{n}", p) for p in ("lighthouse", "paper-boat", "tide-table", "harbour") for n in ("two", "three")]
DID = ["the lamp turns at a steady pace", "a boat keeps its course in a side wind", "high water is told an hour before", "two ships no longer get the same berth", "the kite comes down by itself when the wind goes",
       "north stays north beside iron", "a rope says how old it is", "the horn is quiet while nobody is near", "charts of the coast open twice as fast", "the harbour closes its gate at night",
       "one list of all buoys", "a storm is seen on the map before it is here", "the log can be read by a person", "sails are set with one key"]
# How many commits an hour, by the hour of the clock: a usual day, yesterday, and today.
USUAL = [20, 10, 5, 0, 0, 0, 5, 30, 70, 90, 110, 120, 80, 85, 100, 125, 130, 100, 60, 45, 70, 80, 55, 35]
YESTERDAY = [30, 25, 10, 0, 0, 0, 5, 30, 70, 95, 120, 135, 90, 80, 110, 140, 150, 120, 60, 40, 70, 90, 60, 45]
TODAY = [35, 20, 10, 0, 0, 0, 10, 45, 85, 110, 130, 95, 70, 85, 72]

shutil.rmtree(BOX, ignore_errors=True)
for d in ("work", "ph", "data"):
    os.makedirs(f"{BOX}/{d}")
made, log = {p: [] for p in PROJECTS}, []
for i in range(DAYS, -1, -1):
    grown = (0.35 + 0.65 * (DAYS - i) / DAYS) * dice.uniform(0.75, 1.2) * (0.35 if time.localtime(midnight(i)).tm_wday == 6 else 1)
    for h, n in enumerate(TODAY if i == 0 else YESTERDAY if i == 1 else [round(n * grown) for n in USUAL]):
        begin, long = midnight(i) + h * 3600, 2400 if (i, h) == (0, 14) else 3600
        for _ in range(n):
            project = dice.choices(list(PROJECTS), [w * (1 + (h + i + w) % 3) for w in PROJECTS.values()])[0]
            made[project].append((begin + dice.randrange(long), f"{dice.choices(['feat', 'fix', 'docs', 'test'], [5, 1, 2, 3])[0]}: {dice.choice(DID)}"))
        if i < DAYS - 8:  # ph came later than git
            for who, _ in dice.sample(SESSIONS, min(len(SESSIONS), round(n / 13 + dice.uniform(-0.4, 0.4)))):
                a = begin + dice.randrange(long)
                b = a + 2700 + dice.randrange(1500)
                log += [(a, {"pane": who, "state": "working"})] + ([(b, {"pane": who, "state": "done"})] if b < NOW else [])
log = [(t, r) for t, r in log if t <= NOW]
log += [(t, {"op": "version"}) for t in range(midnight(DAYS - 9), NOW + 1, 60)]


def history(project, commits):
    """Some commits on a branch, and then the merge that brings them to main, over and over, as git fast-import reads it."""
    out, mark, main, commits = [], 0, 0, sorted(commits)

    def commit(branch, at, title, *parents):
        nonlocal mark
        mark += 1
        out.append(f"commit refs/heads/{branch}\nmark :{mark}\nauthor Me <me@example.test> {at} +0000\ncommitter Me <me@example.test> {at} +0000\ndata {len(title)}\n{title}\n"
                   + "".join(f"{'merge' if k else 'from'} :{p}\n" for k, p in enumerate(parents)))
        return mark
    main = commit("main", commits[0][0] - 60, "chore: begin")
    while commits:
        some, commits, side = commits[:dice.randrange(2, 7)], commits, main
        commits = commits[len(some):]
        for at, title in some:
            side = commit("work", at, title, side)
        landing = some[-1][0] + dice.randrange(60, 900)
        if landing <= NOW:
            main = commit("main", landing, f"Merge work: {some[-1][1].split(': ')[1]}", main, side)
        out.append(f"reset refs/heads/work\nfrom :{main if landing <= NOW else side}\n")
    return "".join(out)


for p, commits in made.items():
    subprocess.run(["git", "init", "-q", "-b", "main", f"{BOX}/work/{p}"], check=True)
    if p != "foghorn":  # one has no repository at GitHub
        subprocess.run(["git", "-C", f"{BOX}/work/{p}", "remote", "add", "origin", f"https://github.com/me/{p}.git"], check=True)
    subprocess.run(["git", "-C", f"{BOX}/work/{p}", "fast-import", "--quiet", "--force"], input=history(p, commits), text=True, check=True)
wait = lambda who, ago, kind: {"pane": who, "waiting_since": NOW - ago * 60, "kind": kind, "state": "idle", "group": "holds"}
waits = [wait("harbour", 96, "needs"), wait("tide-table", 41, "needs"), wait("foghorn", 7, "permission")]
past = [{"pane": who, "since": midnight(i) + a, "left": midnight(i) + a + dice.randrange(120, 5400), "kind": "needs", "group": "holds"}
        for i in range(DAYS - 9) for a in (dice.randrange(28800, 43200) for _ in range(9)) for who in [dice.choice(SESSIONS)[0]]]
at_work = {who for who, _ in SESSIONS if [r["state"] for t, r in sorted(log, key=lambda r: r[0]) if r.get("pane") == who][-1:] == ["working"]}
files = {"gitconfig": "[user]\n\temail = me@example.test\n", "settings.conf": "target = 3600\nusual = 16\ncost = 0.80\ncopilot = 900000\n",
         "ph/log.jsonl": "".join(json.dumps({"t": t * 1000, **r}) + "\n" for t, r in sorted(log, key=lambda r: r[0])),
         "waits.json": json.dumps({"open": waits, "past": past}),
         "ls.json": json.dumps([{"pane": who, "level": "coordinator" if who == p else "worker", "parent": "phantom" if who == p else p, "project": f"{BOX}/work/{p}",
                                 "state": "working" if who in at_work else "idle"} for who, p in SESSIONS])}
# What Claude Code used, one answer every two hours, so that a commit costs between half a dollar and a dollar and a half.
fall = random.Random(3)
for i in range(29, -1, -1):
    n, each = sum(midnight(i) <= at < midnight(i) + 86400 and at <= NOW for commits in made.values() for at, _ in commits), fall.uniform(0.5, 1.4)
    moments = [t for t in range(midnight(i) + 3600, midnight(i) + 86400, 7200) if t <= NOW]
    files[f"claude/made-up/{i}.jsonl"] = "".join(json.dumps({"type": "assistant", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)), "message": {
        "id": f"{i}-{t}", "model": "claude-opus-5-6", "usage": {k: round(n * each * part / len(moments) / dollars) for k, part, dollars in (("cache_read_input_tokens", .3, .2e-6), ("input_tokens", .16, 4e-6), ("output_tokens", .54, 20e-6))}}}) + "\n" for t in moments)
    # And Copilot, one answer at the same times, at about half a dollar for a commit.
    files[f"copilot/made-up-{i}/events.jsonl"] = "".join(json.dumps({"type": "session.usage_record", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)), "data": {"usage": {
        "provider": {"kind": "copilot"}, "copilotUsage": {"totalNanoAiu": round(n * 48e9 / len(moments))}}}}) + "\n" for t in moments)
names = {"METRICS_NOW": NOW, "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_CLAUDE": BOX + "/claude", "METRICS_COPILOT": BOX + "/copilot", "METRICS_DATA": BOX + "/data", "METRICS_SETTINGS": BOX + "/settings.conf",
         "METRICS_WAITS": BOX + "/waits.json", "METRICS_LS": BOX + "/ls.json", "GIT_CONFIG_GLOBAL": BOX + "/gitconfig"}
utc = lambda ago: time.strftime("%Y-%m-%d %H:%M", time.gmtime(NOW - ago * 60))
plan = [("aa1", "harbour", "harbour", "going", 240, 50, "going"), ("aa2", "tide-table", "tide-table", "going", 30, 300, "going"), ("aa3", "foghorn", "", "next", 180, None, ""),
        ("aa4", "harbour", "", "next", 0, None, ""), ("aa5", "tide-table", "tide-table", "going", 600, 90, "review"), ("aa6", "foghorn", "foghorn", "done", 40, 600, "done")]
for id_, project, session, state, guess, ago, said in plan:
    files[f"ph/phantom/work/{id_}.md"] = f"id: {id_}\ntitle: Made up\nproject: {project}\nstate: {state}\nsession: {session}\nguess: {guess or ''}\nstarted: {utc(ago) if ago else ''}\nended: {utc(60) if state == 'done' else ''}\n\n## Pieces, each with its check\n\n## Reports\n\n" + (f"- {utc(70 if state == 'done' else 20)} {said}: made up\n" if said else "")
files["env"] = "".join(f"export {k}={shlex.quote(str(v))}\n" for k, v in names.items())
for d in ("ph/phantom/work", "claude/made-up"):
    os.makedirs(f"{BOX}/{d}", exist_ok=True)
for name, text in files.items():
    os.makedirs(os.path.dirname(f"{BOX}/{name}"), exist_ok=True)
    with open(f"{BOX}/{name}", "w") as f:
        f.write(text)
subprocess.run([sys.executable, ROOT + "/cost.py"], env={**os.environ, **{k: str(v) for k, v in names.items()}}, check=True)
