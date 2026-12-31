#!/usr/bin/env python3
"""Makes up records of Claude Code with known answers, and looks whether each day costs what it should.

  checks/cost.py    all of it, in tmp/cost
"""
import json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX, DAY = ROOT + "/tmp/cost", 86400
NOW = int(time.mktime((2026, 3, 11, 14, 40, 0, 0, 0, -1)))
midnight = lambda i: int(time.mktime((2026, 3, 11 - i, 0, 0, 0, 0, 0, -1)))
failed = 0

def check(what, got, want):
    global failed
    failed += got != want
    print(("ok    " if got == want else "WRONG ") + what + ("" if got == want else f": {got!r} and not {want!r}"))

shutil.rmtree(BOX, ignore_errors=True)
for d in ("claude/one/subagents", "data", "work", "ph"):
    os.makedirs(f"{BOX}/{d}")
env = {**os.environ, "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_DATA": BOX + "/data", "METRICS_CLAUDE": BOX + "/claude", "METRICS_SETTINGS": BOX + "/settings.conf",
       "METRICS_WAITS": BOX + "/waits.json", "METRICS_LS": BOX + "/ls.json", "GIT_CONFIG_GLOBAL": BOX + "/gitconfig"}

def put(name, what, how="w"):
    with open(f"{BOX}/{name}", how) as f:
        f.write(what if isinstance(what, str) else json.dumps(what))

def answer(id_, at, model="claude-opus-5-6", new=0, five=0, hour=0, read=0, out=0):
    return json.dumps({"type": "assistant", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(at)), "message": {"id": id_, "model": model, "content": "a secret word", "usage": {
        "input_tokens": new, "cache_creation_input_tokens": five + hour, "cache_creation": {"ephemeral_5m_input_tokens": five, "ephemeral_1h_input_tokens": hour}, "cache_read_input_tokens": read, "output_tokens": out}}}) + "\n"

def counted(now=NOW):
    subprocess.run([sys.executable, ROOT + "/cost.py"], env=env | {"METRICS_NOW": str(now)}, check=True)
    with open(BOX + "/data/cost.json") as f:
        return json.load(f)

M = 10 ** 6
at = lambda i, h=12: midnight(i) + h * 3600
key = lambda i: str(midnight(i))
put("gitconfig", "[user]\n\temail = me@example.test\n")
put("settings.conf", "target = 240\nusual = 5\ncost = 0.80\n")
put("waits.json", {"open": [], "past": []}), put("ls.json", [])
put("ph/log.jsonl", json.dumps({"t": midnight(9) * 1000, "op": "version"}) + "\n")

put("claude/one/a.jsonl", answer("a", at(3), new=M) + answer("b", at(3), five=M) + answer("c", at(3), hour=M) + answer("d", at(3), read=M) + answer("e", at(3), out=M))
put("claude/one/b.jsonl", answer("f", at(4), "claude-sonnet-5-6", out=M) + answer("g", at(4), "claude-haiku-5-5", read=50000, out=M) + answer("h", at(4), "claude-haiku-5-5", read=100001) + answer("i", at(4), "claude-fable-5-2-20260101", out=M))
got = counted()
check("each of the five kinds of tokens has its price", got["days"][key(3)], 4 + 5 + 8 + .2 + 20)
check("each model has its price, and long ones of Haiku five times as much", got["days"][key(4)], round(10 + .0005 + .5 + .005 + 40, 2))
check("nothing of what was said is kept", "secret" in open(BOX + "/data/cost.json").read(), False)

put("claude/one/c.jsonl", answer("j", at(0), out=1) + answer("j", at(0), out=M) + answer("j", at(0), out=M))
put("claude/one/subagents/d.jsonl", answer("j", at(0), out=M) + answer("k", at(0), out=M))
got = counted()
check("an answer that stands in several lines and records counts once, and so does one of a subagent", got["today"], {key(0): 40.0})
line = answer("l", at(0, 13), out=M)
put("claude/one/c.jsonl", line[:50], "a")
check("half a line waits", counted()["today"], {key(0): 40.0})
put("claude/one/c.jsonl", line[50:] + "no json with \"usage\" and \"assistant\"\n", "a")
check("and counts once it is whole, and a broken one is passed over", counted()["today"], {key(0): 60.0})
check("the same again counts nothing twice", counted()["today"], {key(0): 60.0})
put("claude/one/c.jsonl", answer("m", NOW + 60, out=M), "a")
check("what is written while it counts is not lost", (counted()["today"], counted(NOW + 120)["today"]), ({key(0): 60.0}, {key(0): 80.0}))

os.remove(BOX + "/claude/one/a.jsonl")
put("claude/one/e.jsonl", answer("e", at(3), out=M))
got = counted()
check("a finished day stays when its record is deleted, and a copy of it adds nothing", got["days"][key(3)], 37.2)
check("the answers of a finished day are not kept", sorted(got["open"]), ["j", "k", "l", "m"])
os.chmod(BOX + "/claude/one/e.jsonl", 0)
put("claude/one/f.jsonl", answer("n", at(40), out=M) + answer("o", at(2), "claude-next-9", out=M) + answer("p", at(2), out=M) + answer("q", at(1), "<synthetic>", out=M) + answer("r", at(1), out=M))
got = counted()
check("a day before the last 30 is not counted", key(40) in got["days"] | got["today"], False)
os.chmod(BOX + "/claude/one/e.jsonl", 0o600)
got = counted()
check("a model without a price is named and its day stays open", (got["unknown"], key(2) in got["days"], got["days"][key(1)]), ({key(2): ["claude-next-9"]}, False, 20.0))

# The report: 40 commits yesterday, 100 today, 50 on the day with the unknown model, 5 four days ago.
subprocess.run(["git", "init", "-q", "-b", "main", BOX + "/work/one"], check=True)
say = "".join(f"commit refs/heads/main\nauthor Me <me@example.test> {t} +0000\ncommitter Me <me@example.test> {t} +0000\ndata {len(s)}\n{s}\n"
              for i, n in ((4, 5), (3, 60), (2, 50), (1, 40), (0, 100)) for k in range(n) for t, s in [(at(i) + k, f"feat: {i} {k}")])
subprocess.run(["git", "-C", BOX + "/work/one", "fast-import", "--quiet"], input=say, text=True, check=True)

def report(kind, now=NOW):
    r = subprocess.run([sys.executable, ROOT + "/report.py", kind, "0", "--page"], capture_output=True, text=True, env=env | {"METRICS_NOW": str(now)})
    return json.loads(r.stdout)["charts"] if r.returncode == 0 else sys.exit(r.stderr)

chart = report("week")[1]
check("the week divides each day by its commits: none where a price or enough commits are missing", chart["values"], [None, None, None, .62, None, .5, .6])
check("a model without a price is said", chart["note"], "no price for claude-next-9")
os.remove(BOX + "/claude/one/f.jsonl"), os.remove(BOX + "/data/cost.json")
counted()
chart, bars = report("week")[1:3]
check("it stands above the commits, with its line and what isn't in it", (bars["title"], chart["target"], chart["target_name"], chart["note"]), ("Commits a day", .8, "hold 0.80", "Claude's list price, no Copilot"))
check("the month has it too, and the day has not", [any("Cost" in c["title"] for c in report(k)) for k in ("month", "day")], [True, False])
os.remove(BOX + "/data/cost.json")

chart = report("week")[1]
check("the first time it says that it counts, and waits for nothing", (set(chart["values"]), chart["note"]), ({None}, "counting, takes some minutes"))
end = time.time() + 20
while not os.path.exists(BOX + "/data/cost.json") and time.time() < end:
    time.sleep(0.05)
check("and the numbers are there the next time", report("week")[1]["values"][-1], .6)
env["METRICS_CLAUDE"] = BOX + "/nothing"
check("without Claude Code there is no such chart", any("Cost" in c["title"] for c in report("week")), False)

shutil.rmtree(BOX)
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
