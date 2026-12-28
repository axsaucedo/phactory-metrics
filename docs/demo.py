#!/usr/bin/env python3
"""Makes up two days of a factory, with repositories, a log of ph and sessions that wait, counts them, and writes docs/demo.json.

  docs/demo.py    the same numbers each time. Nothing in it is real
"""
import json, os, random, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX, NOW = ROOT + "/tmp/demo", int(time.mktime((2026, 3, 11, 14, 40, 0, 0, 0, -1)))
START, dice = NOW - 14 * 3600 - 2400, random.Random(7)  # the midnight before
PROJECTS = {"lighthouse": 9, "paper-boat": 6, "tide-table": 5, "harbour": 4, "little-kite": 3, "compass-rose": 2, "salt-and-rope": 2, "foghorn": 1}
DID = ["the lamp turns at a steady pace", "a boat keeps its course in a side wind", "high water is told an hour before", "two ships no longer get the same berth", "the kite comes down by itself when the wind goes",
       "north stays north beside iron", "a rope says how old it is", "the horn is quiet while nobody is near", "charts of the coast open twice as fast", "the harbour closes its gate at night",
       "one list of all buoys", "a storm is seen on the map before it is here", "the log can be read by a person", "sails are set with one key"]
# How many commits an hour, by the hour, yesterday and today.
PACE = [[30, 25, 10, 0, 0, 0, 5, 30, 70, 95, 120, 135, 90, 80, 110, 140, 150, 120, 60, 40, 70, 90, 60, 45], [35, 20, 10, 0, 0, 0, 10, 45, 85, 110, 130, 95, 70, 85, 108]]
shutil.rmtree(BOX, ignore_errors=True)
for d in ("work", "ph", "data"):
    os.makedirs(f"{BOX}/{d}")
made, log = {p: [] for p in PROJECTS}, [(t, {"op": "version"}) for t in range(START - 86400, NOW, 60)]
for day, hours in enumerate(PACE):
    for h, n in enumerate(hours):
        begin = START + (day - 1) * 86400 + h * 3600
        for i in range(round(n * (2 / 3 if (day, h) == (1, 14) else 1))):
            at = begin + dice.randrange(2400 if (day, h) == (1, 14) else 3600)
            project = dice.choices(list(PROJECTS), [w * (1 + ((i + day + w) % 3)) for w in PROJECTS.values()])[0]
            made[project].append((at, f"{dice.choices(['feat', 'fix', 'docs', 'test'], [5, 1, 3, 3])[0]}: {dice.choice(DID)}"))
        for s in range(round(n / 15)):
            a = begin + dice.randrange(300)
            b = min(NOW - 30, a + 3000 + dice.randrange(500))
            log += [(a, {"pane": f"s{s}", "state": "working"})] + ([(b, {"pane": f"s{s}", "state": "done"})] if b < NOW - 60 else [])
for p, commits in made.items():
    where = f"{BOX}/work/{p}"
    subprocess.run(["git", "init", "-q", "-b", "main", where], check=True)
    say = "".join(f"commit refs/heads/main\nauthor Me <me@example.test> {at} +0000\ncommitter Me <me@example.test> {at} +0000\ndata {len(t)}\n{t}\n" for at, t in sorted(commits))
    subprocess.run(["git", "-C", where, "fast-import", "--quiet"], input=say, text=True, check=True)
wait = lambda who, ago, kind: {"pane": who, "waiting_since": NOW - ago * 60, "kind": kind, "state": "idle", "group": "holds"}
was = lambda who, h, minutes: {"pane": who, "since": START + int(h * 3600), "left": START + int(h * 3600) + minutes * 60, "kind": "needs", "group": "holds"}
files = {"gitconfig": "[user]\n\temail = me@example.test\n", "settings.conf": "target = 3000\nusual = 15\n",
         "ph/log.jsonl": "".join(json.dumps({"t": t * 1000, **r}) + "\n" for t, r in sorted(log, key=lambda r: r[0])),
         "waits.json": json.dumps({"open": [wait("harbour", 96, "needs"), wait("tide-table", 41, "needs"), wait("foghorn", 7, "permission")],
                                   "past": [was("lighthouse", 8.2, 70), was("paper-boat", 9, 100), was("little-kite", 9.4, 130), was("compass-rose", 11, 45)]})}
for name, text in files.items():
    with open(f"{BOX}/{name}", "w") as f:
        f.write(text)
env = {**os.environ, "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_DATA": BOX + "/data", "METRICS_SETTINGS": BOX + "/settings.conf", "METRICS_WAITS": BOX + "/waits.json", "GIT_CONFIG_GLOBAL": BOX + "/gitconfig"}
numbers = subprocess.run([sys.executable, ROOT + "/count.py", "--at", str(NOW)], env=env, capture_output=True, text=True, check=True).stdout
with open(ROOT + "/docs/demo.json", "w") as f:
    f.write(numbers.replace(" waited for you", " wait for you, 4 have no work"))
shutil.rmtree(BOX)
