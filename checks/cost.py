#!/usr/bin/env python3
"""Makes up records of Claude Code with known answers, and looks whether each day costs what it should.

  checks/cost.py    all of it, in tmp/cost
"""
import calendar, fcntl, json, os, shutil, subprocess, sys, time

os.environ["TZ"] = "America/Los_Angeles"  # where neither a day nor a month begins with GitHub's
time.tzset()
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
env = {**os.environ, "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_DATA": BOX + "/data", "METRICS_CLAUDE": BOX + "/claude", "METRICS_COPILOT": BOX + "/copilot", "METRICS_SETTINGS": BOX + "/settings.conf",
       "METRICS_WAITS": BOX + "/waits.json", "METRICS_LS": BOX + "/ls.json", "GIT_CONFIG_GLOBAL": BOX + "/gitconfig"}

def put(name, what, how="w"):
    with open(f"{BOX}/{name}", how) as f:
        f.write(what if isinstance(what, str) else json.dumps(what))

def answer(id_, at, model="claude-opus-5-6", new=0, five=0, hour=0, read=0, out=0, **more):
    return json.dumps({"type": "assistant", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(at)), "message": {"id": id_, "model": model, "content": "a secret word", "usage": {
        "input_tokens": new, "cache_creation_input_tokens": five + hour, "cache_creation": {"ephemeral_5m_input_tokens": five, "ephemeral_1h_input_tokens": hour}, "cache_read_input_tokens": read, "output_tokens": out, **more}}}) + "\n"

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
check("the answers of a day are not kept once the next one is finished too", [i for i in "fghi" if i in got["open"]], [])
put("claude/one/f.jsonl", answer("n", at(40), out=M) + answer("o", at(2), "claude-next-9", out=M) + answer("p", at(2), out=M) + answer("q", at(1), "<synthetic>", out=M) + answer("r", at(1), out=M))
got = counted()
check("a day before the last 30 is not counted", key(40) in got["days"] | got["today"], False)
check("a model without a price is named and its day stays open", (got["unknown"], key(2) in got["days"], got["days"][key(1)]), ({key(2): ["claude-next-9"]}, False, 20.0))



def alone(now=NOW, **records):
    """The count of these records and no others, in a box of its own that is empty at first. Called again with again=True it goes on in it."""
    if not records.pop("again", False):
        shutil.rmtree(BOX + "/alone", ignore_errors=True)
        os.makedirs(BOX + "/alone/claude/deep"), os.makedirs(BOX + "/alone/data")
    for name, text in records.items():
        put(f"alone/claude/deep/{name}.jsonl", text)
    r = subprocess.run([sys.executable, ROOT + "/cost.py"], env=env | {"METRICS_NOW": str(now), "METRICS_CLAUDE": BOX + "/alone/claude", "METRICS_DATA": BOX + "/alone/data"}, capture_output=True, text=True)
    try:
        with open(BOX + "/alone/data/cost.json") as f:
            return json.load(f)
    except (OSError, ValueError):
        return r.stderr


usd = lambda got: round(sum((got["days"] | got["today"]).values()), 2)
each = {"opus-5-6": 37.2, "opus-5-5": 37.2, "opus-5": 46.75, "opus-4-8": 46.75, "opus-4-7": 46.75, "opus-4-6": 46.75, "opus-4-5": 46.75, "sonnet-5-6": 18.6, "sonnet-5-5": 18.6, "sonnet-5": 18.7, "sonnet-4-6": 28.05,
        "sonnet-4-5": 28.05, "fable-5-2": 74.2, "fable-5-1": 92.75, "fable-5": 93.5, "haiku-5-5": 4.67, "haiku-4-5": 9.35}
check("a million of each kind costs what Anthropic's page of prices says, for each model", {m: usd(alone(a="".join(answer(str(n), at(3), f"claude-{m}", **{k: M}) for n, k in enumerate(("new", "five", "hour", "read", "out"))))) for m in each},
      each | {"haiku-5-5": round(4 * 5 * .10875 + .5, 2)})
check("a later model does not get the price of one whose name begins the same", alone(a=answer("a", at(0), "claude-opus-5-9", out=M))["unknown"], {key(0): ["claude-opus-5-9"]})
check("the fast mode costs twice as much, and a search in the web a cent", (usd(alone(a=answer("a", at(0), out=M, speed="fast"))), usd(alone(a=answer("a", at(0), out=M, speed="standard", server_tool_use={"web_search_requests": 100})))), (40.0, 21.0))
check("of several lines the largest counts, also when it is not the last", usd(alone(a=answer("a", at(0), out=M) + answer("a", at(0), out=5))), 20.0)

late, early = answer("a", midnight(0) - 5, out=M), answer("a", midnight(0) + 5, out=M)
check("a day is open for an hour after its end, since its last answers may still be written", [key(1) in alone(midnight(0) + s, a=late)["days"] for s in (3500, 3700)], [False, True])
alone(midnight(0) + 7200, a=late + early)
check("an answer over midnight counts once, also when a copy comes after its day is finished", (usd(alone(midnight(0) + 7300, again=True, b=late + early)), usd(alone(midnight(-1) + 7300, again=True, c=late + early)), usd(alone(midnight(-2) + 7300, again=True, d=late + early))), (20.0, 20.0, 20.0))

alone(a=answer("a", at(0), out=M))
put("alone/claude/deep/a.jsonl", answer("b", at(0), out=M) + answer("c", at(0), out=M))  # b stands where a was read already
check("what was read is not read again, only what is behind it", sorted(alone(again=True)["open"]), ["a", "c"])
put("alone/claude/deep/a.jsonl", answer("a", at(0), out=M)[:-1] + " " * 50 + "\n"), alone(again=True)
check("a record that became shorter is read from its beginning", usd(alone(again=True, a=answer("d", at(0), out=M))), 60.0)

for name, place in (("record", "claude/deep/b.jsonl"), ("folder", "claude/deep")):
    alone(a=answer("a", at(1), out=M), b=answer("b", at(0), out=M))
    places = alone(again=True)["files"]
    put("alone/claude/deep/b.jsonl", answer("c", at(0), out=M), "a"), put("alone/claude/new.jsonl", answer("d", at(2), out=M))
    os.chmod(f"{BOX}/alone/{place}", 0)
    got = alone(again=True)
    os.chmod(f"{BOX}/alone/{place}", 0o700)
    check(f"a {name} that cannot be read is told, its place is kept and no day is finished without it", (got["unread"], got["files"].get(BOX + "/alone/claude/deep/b.jsonl"), key(2) in got["days"]), (1, places[BOX + "/alone/claude/deep/b.jsonl"], False))
    check("and it counts when it can be read again", (usd(alone(again=True)), key(2) in alone(again=True)["days"]), (80.0, True))

alone(a=answer("a", at(3), out=M)), os.remove(BOX + "/alone/claude/deep/a.jsonl")
kept = json.load(open(BOX + "/alone/data/cost.json"))
put("alone/data/cost.json", kept | {"form": 0})
check("a new form of the file keeps the finished days", (lambda d: (d[key(3)], sum(d.values())))(alone(again=True)["days"]), (20.0, 20.0))
put("alone/data/cost.json", '{"form": 1, "da')
check("a broken file is left as it is, and that is told", ("cannot be read" in alone(again=True), open(BOX + "/alone/data/cost.json").read(), "cannot be read" in json.load(open(BOX + "/alone/data/cost.failed"))), (True, '{"form": 1, "da', True))
os.remove(BOX + "/alone/data/cost.json"), alone(again=True)
check("and no longer after a count that went well", os.path.exists(BOX + "/alone/data/cost.failed"), False)
alone(a=answer("a", at(0), out=M))
with open(BOX + "/alone/data/cost.lock", "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    check("two do not count at once", usd(alone(again=True, b=answer("b", at(0), out=M))), 20.0)
check("and the next one does", usd(alone(again=True)), 40.0)

# What the gauge gets: dollars, tokens and the share of the cache for each commit until the count, or a reason.
sys.path.insert(0, ROOT)
os.environ |= {"METRICS_DATA": BOX + "/alone/data", "METRICS_CLAUDE": BOX + "/alone/claude"}
import count
made, gauge = [(at(0) + i, "one", False) for i in range(4)] + [(NOW - 1, "one", False)], lambda **more: count.paid(NOW, made, {"cost": "0.80", **more})
alone(at(0, 13), a=answer("a", at(0), new=M, read=3 * M, out=M))
check("a commit of today costs what was used until the count, by those made until then", {k: v for k, v in gauge().items()}, {"until": at(0, 13), "hold": .8, "usd": 24.6, "commits": 4, "each": 6.15, "tokens": 5 * M // 4, "cached": .75})
check("without a line in the settings there is none", gauge(cost=None)["hold"], None)
check("a line that is no number stops nothing and is named", [(g["hold"], g["each"], g["wrong"]) for g in map(lambda c: gauge(cost=c), ("$0.80", "0,80", "nan"))], [(None, 6.15, "cost = $0.80 is no number"), (None, 6.15, "cost = 0,80 is no number"), (None, 6.15, "cost = nan is no number")])
kept = json.load(open(BOX + "/alone/data/cost.json"))
put("alone/data/cost.json", {k: v for k, v in kept.items() if k != "tokens"})
check("a count of an earlier version has no tokens, so it is not counted yet", gauge()["why"], "not counted yet")
alone(a=answer("a", at(0), out=M) + answer("b", at(0), "claude-next-9", out=M))
check("a model without a price leaves no number", (gauge().get("each"), gauge()["why"]), (None, "no price for claude-next-9"))
alone(midnight(0) - 60, a=answer("a", at(1), out=M))
check("nor does a count of yesterday", (gauge().get("each"), gauge()["why"]), (None, "not counted yet"))
alone(a=answer("a", at(1), out=M))
check("a day on which nothing was used says so", (gauge().get("each"), gauge()["why"]), (None, "nothing used yet"))

# Copilot's credits. Its month begins at 0:00 UTC on the 1st.
def used(at, credits, kind="session.usage_record", provider="copilot"):
    u = {"provider": {"kind": provider}, **({} if credits is None else {"copilotUsage": {"totalNanoAiu": round(credits * 1e9)}})}
    return json.dumps({"type": kind, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(at)), "data": {"usage" if kind == "session.usage_record" else "compactionTokensUsed": u, "summaryContent": "a secret word"}}) + "\n"

def copilot(now=at(0, 13), limit=None, **records):
    for name, text in records.items():
        os.makedirs(f"{BOX}/copilot/{name}", exist_ok=True), put(f"copilot/{name}/events.jsonl", text)
    subprocess.run([sys.executable, ROOT + "/cost.py"], env=env | {"METRICS_NOW": str(now), "METRICS_DATA": BOX + "/alone/data"}, stderr=subprocess.DEVNULL)
    return count.credits(now, made, {"copilot": limit})

count.COPILOT = BOX + "/copilot"
first = calendar.timegm((2026, 3, 1, 0, 0, 0))
check("without Copilot there is nothing of it", count.credits(NOW, made, {}), None)
got = copilot(a=used(first - 1, 1000) + used(first, 100) + used(at(0), 30.5) + used(at(0), 9.5, "session.compaction_complete"), b=used(at(0, 1), 40))
check("the month begins with GitHub's, and today's credits go by the commits of today. Summaries count too", got, {"until": at(0, 13), "name": "March", "month": 180, "day": 80, "commits": 4, "each": 20, "without": 0, "unread": 0})
check("nothing of what Copilot said is kept", "secret" in open(BOX + "/alone/data/copilot.json").read(), False)
check("a second count adds nothing", copilot()["month"], 180)
line = used(at(0, 1), 5)  # in the quarter of an hour of the one before
put("copilot/b/events.jsonl", line[:40], "a")
check("half a line of Copilot waits", copilot()["month"], 180)
put("copilot/b/events.jsonl", line[40:], "a")
check("  and counts once it is whole", copilot()["month"], 185)
check("a record that was written anew counts anew", copilot(b=used(at(0), 1))["month"], 141)
os.chmod(BOX + "/copilot/a/events.jsonl", 0), os.utime(BOX + "/copilot/a/events.jsonl", (NOW, NOW)), put("copilot/a/more", "")
with open(BOX + "/alone/data/copilot.json") as f:
    before = json.load(f)
put("alone/data/copilot.json", {**before, "files": {k: v | {"at": v["at"] - 1} if k == "a" else v for k, v in before["files"].items()}})
check("a record that can't be read keeps what was counted, is named and stops no other", [copilot(b=used(at(0), 1) * 2)[k] for k in ("month", "unread")], [142, 1])
copilot(b=used(at(0), 1)), shutil.rmtree(BOX + "/copilot/a")
check("what a deleted session had used stays", copilot()["month"], 141)
check("a model that somebody else is paid for isn't in it, and an answer without a number is named", [copilot(c=used(at(0), 70, provider="other") + used(at(0), None))[k] for k in ("month", "without")], [141, 1])
check("the credits of a month come from the settings", copilot(limit=500)["of"], 500)
check("  and one that is no number is named", (copilot(limit="7,000").get("of"), copilot(limit="7,000")["wrong"]), (None, "copilot = 7,000 is no number"))
check("under 10 credits for a commit have a decimal", (copilot(), count.credits(at(0, 13), made * 20, {})["each"])[1], .5)
check("a new month begins at 0", copilot(calendar.timegm((2026, 4, 2, 12, 0, 0)))["month"], 0)
check("before the first count of a day there is no number", count.credits(NOW + 40 * DAY, made, {})["why"], "not counted yet")
put("alone/data/copilot.json", "{half")
check("a broken file of Copilot is left as it is and named, and Claude is still counted", ("cannot be read" in copilot()["why"], open(BOX + "/alone/data/copilot.json").read(), json.load(open(BOX + "/alone/data/cost.json"))["until"]), (True, "{half", at(0, 13)))
os.remove(BOX + "/alone/data/copilot.json")
check("  and is no longer named once it is gone", copilot()["month"], 1)
put("alone/data/cost.json", "{half")
check("Copilot is counted also where Claude's count fails", copilot(d=used(at(0), 4))["month"], 5)
os.remove(BOX + "/alone/data/cost.json")
shutil.rmtree(BOX + "/copilot")

# The first count takes minutes, and the screen that started it may end before.
shutil.rmtree(BOX + "/alone/data"), os.makedirs(BOX + "/alone/data")
subprocess.run([sys.executable, ROOT + "/cost.py", "start"], env=env | {"METRICS_NOW": str(NOW), "METRICS_CLAUDE": BOX + "/alone/claude", "METRICS_DATA": BOX + "/alone/data"}, check=True)
end = time.time() + 30
while not os.path.exists(BOX + "/alone/data/cost.json") and time.time() < end:
    time.sleep(0.05)
check("a count that was started in the background ends by itself", os.path.exists(BOX + "/alone/data/cost.json"), True)

# The report: 50 commits yesterday, 100 today, 50 on the day with the unknown model, 49 four days ago.
subprocess.run(["git", "init", "-q", "-b", "main", BOX + "/work/one"], check=True)
say = "".join(f"commit refs/heads/main\nauthor Me <me@example.test> {t} +0000\ncommitter Me <me@example.test> {t} +0000\ndata {len(s)}\n{s}\n"
              for i, n in ((4, 49), (3, 60), (2, 50), (1, 50), (0, 100)) for k in range(n) for t, s in [(at(i) + k, f"feat: {i} {k}")])
subprocess.run(["git", "-C", BOX + "/work/one", "fast-import", "--quiet"], input=say, text=True, check=True)

def until_counted():
    """Waits for the count that a report has started."""
    end = time.time() + 20
    while time.time() < end and (not os.path.exists(BOX + "/data/cost.json") or json.load(open(BOX + "/data/cost.json"))["until"] < NOW):
        time.sleep(0.05)


def report(kind, now=NOW, head=False):
    r = subprocess.run([sys.executable, ROOT + "/report.py", kind, "0", "--page"], capture_output=True, text=True, env=env | {"METRICS_NOW": str(now)})
    return json.loads(r.stdout)["note" if head else "charts"] if r.returncode == 0 else sys.exit(r.stderr)

chart = report("week")[1]
check("the week divides each day by its commits: none where a price or enough commits are missing", chart["values"], [None, None, None, .62, None, .4, .6])
check("a model without a price is said", chart["note"], "no price for claude-next-9")
os.remove(BOX + "/claude/one/f.jsonl"), os.remove(BOX + "/data/cost.json")
counted()
chart, bars = report("week")[1:3]
check("it stands above the commits, with its line and what isn't in it", (bars["title"], chart["target"], chart["target_name"], chart["note"]), ("Commits a day", .8, "hold 0.80", "Claude's list price, no Copilot"))
check("the month has it too, and the day has not", [any("Cost" in c["title"] for c in report(k)) for k in ("month", "day")], [True, False])
save = json.load(open(BOX + "/data/cost.json"))
put("data/cost.json", save | {"unread": 1})
chart = report("week")[1]
check("a record that is not read leaves the open days without a value, and says so", (chart["values"][-1], chart["values"][3], chart["note"]), (None, .33, "1 records not read"))
put("data/cost.json", save), put("data/cost.failed", '"OSError: no room"')
check("a count that failed says so, and the reason stands at the head where it has room", (report("week")[1]["note"], report("week", head=True)), ("counting failed", "OSError: no room"))
os.remove(BOX + "/data/cost.failed"), os.remove(BOX + "/data/cost.json")
chart = report("week")[1]
check("the first time it says that it counts, and waits for nothing", (set(chart["values"]), chart["note"]), ({None}, "counting, takes some minutes"))
until_counted()
check("and the numbers are there the next time", report("week")[1]["values"][-1], .6)
put("data/cost.json", save | {"until": NOW - 3600})
check("an old count says until when it is", report("week")[1]["note"], time.strftime("counted until %-d %b, %H:%M", time.localtime(NOW - 3600)))
until_counted()
env["METRICS_CLAUDE"] = BOX + "/nothing"
check("without Claude Code there is no such chart", any("Cost" in c["title"] for c in report("week")), False)

shutil.rmtree(BOX)
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
