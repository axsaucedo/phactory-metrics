#!/usr/bin/env python3
"""Looks at the strip for the top of the Floor: its size, its points against its own pixels, when it counts, and what it says when it cannot. And at the head of the screen.

  checks/strip.py    in tmp/strip, with the made-up numbers of docs/demo.py
"""
import json, os, shlex, shutil, subprocess, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = ROOT + "/tmp/strip"
failed = 0


def check(what, got, want=True):
    global failed
    failed += got != want
    print(("ok    " if got == want else "WRONG ") + what + ("" if got == want else f": {got!r} and not {want!r}"))


subprocess.run([ROOT + "/docs/demo.py"], check=True)
shutil.rmtree(BOX, ignore_errors=True)
os.makedirs(BOX + "/data")
with open(ROOT + "/tmp/demo/env") as f:
    demo = dict(shlex.split(l)[1].split("=", 1) for l in f)
env = {**os.environ, **demo, "METRICS_DATA": BOX + "/data"}


def strip(*args, out="a", **more):
    return subprocess.run([ROOT + "/now", "strip", *map(str, args), f"{BOX}/{out}"], env={**env, **more}, capture_output=True, text=True)


def read(out="a"):
    with open(f"{BOX}/{out}.rgba", "rb") as f, open(f"{BOX}/{out}.json") as g:
        return f.read(), json.load(g)


r = strip(608, 231)
check("without numbers it counts first, and says nothing", (r.returncode, r.stdout, r.stderr), (0, "", ""))
with open(BOX + "/data/now.json") as f:
    now = json.load(f)
for w, h in ((608, 231), (1040, 231), (608, 66), (1040, 66), (997, 217), (300, 120)):
    r = strip(w, h)
    px, d = read()
    at = lambda x, y: px[(int(y) * w + int(x)) * 4:][:4]
    check(f"{w} by {h}: its size, and a clear ground", (r.returncode, len(px), [at(x, y)[3] for x, y in ((0, 0), (w - 1, 0), (w - 1, h - 1))]), (0, w * h * 4, [0, 0, 0]))
    xs = [p["x"] for p in d["points"]]
    inside = all(d["left"] <= p["x"] <= d["right"] and d["top"] <= p["y"] <= d["bottom"] for p in d["points"])
    check("  the points go from left to right and stay inside", (xs == sorted(xs), inside, len(xs) > 95), (True, True, True))
    # The curve itself is under each point that is over: purple, or the white of the last one.
    done = [p for p in d["points"] if p["words"][1].startswith("commits")]
    off = [p for p in done if not any(at(p["x"], y)[3] > 120 and at(p["x"], y)[2] > 150 for y in range(max(0, int(p["y"]) - 2), min(h, int(p["y"]) + 3)))]
    check("  and each lies on the curve that is drawn", len(off), 0)

# What a commit cost is counted for the screen alone. A stand-in for python3 writes down what is started.
os.makedirs(BOX + "/bin")
with open(BOX + "/bin/python3", "w") as f:
    f.write(f'#!/bin/sh\necho "$*" >> "{BOX}/started"\nexec "{sys.executable}" "$@"\n')
os.chmod(BOX + "/bin/python3", 0o755)
with open(BOX + "/data/now.json", "w") as f:
    json.dump({**now, "at": int(time.time()), "cost": {"until": time.time() - 900}}, f)
real = {k: v for k, v in env.items() if k != "METRICS_NOW"}  # made-up numbers never start one
subprocess.run([ROOT + "/now", "strip", "608", "231", BOX + "/real"], env={**real, "PATH": BOX + "/bin:" + os.environ["PATH"]}, check=True)
started = open(BOX + "/started").read() if os.path.exists(BOX + "/started") else ""
check("the strip starts no count of the cost", ("strip.py" in started, "cost.py" in started), (True, False))
with open(BOX + "/data/now.json", "w") as f:
    json.dump(now, f)

# The day adding up stands on the right where there is room for both, and only there.
sums, whole = now["sums"], lambda d: [p for p in d["points"] if p["words"][0].startswith("The day until")]
for w, h, there in ((1040, 231, True), (1792, 231, True), (608, 231, False), (1040, 66, False)):
    strip(w, h, out="both")
    px, d = read("both")
    at = lambda x, y: px[(int(y) * w + int(x)) * 4:][:4]
    day = whole(d)
    check(f"{w} by {h}: the day adding up is {'there' if there else 'not there'}", len(day) > 90, there)
    if there:
        done = [p for p in day if p["words"][1].startswith("commits")]
        says = [[int(p["words"][k].split(": ")[1].replace(",", "")) for k in (1, 2)] for p in done]
        check("  its points stand on the right half, and those of the hour on the left", (min(p["x"] for p in day) > w / 2, max(p["x"] for p in d["points"] if p not in day) < w / 2), (True, True))
        check("  they say what was counted, and older work apart", (says[-1], says[0], done[-1]["words"][3]), ([sums["all"][-1], sums["main"][-1]], [sums["all"][0], sums["main"][0]], f"older work that came to main today: {sums['older']}"))
        # Straight down from an earlier point it is green until the ground, from the height that its own two numbers give.
        p, (all_, main), foot = done[-6], says[-6], int(d["bottom"])
        green = [y for y in range(int(d["top"]), foot) if at(p["x"], y)[1] > at(p["x"], y)[2] and at(p["x"], y)[3] > 30]
        want = foot - (foot - p["y"]) * main / all_
        check("  the fill is as high as its number", (abs(green[0] - want) < 4, len(green) > 0.95 * (foot - green[0])), (True, True))
d = read()[1]
last = [p for p in d["points"] if p["words"][1].startswith("commits")][-1]
check("the last point and the number say what was counted", (last["words"][1], d["number"]["words"][1], d["at"], d["old"]), (f"commits: {now['last']}", f"commits: {now['last']}", now["at"], False))

# When it counts. The clock of the made-up numbers stands still, so the numbers are made older.
def older(by):
    with open(BOX + "/data/now.json", "w") as f:
        json.dump({**now, "at": now["at"] - by}, f)


older(230)
strip(608, 231)
check("numbers of 230 seconds are taken as they are", read()[1]["at"], now["at"] - 230)
older(300)
seen, going = [], True


def watch():
    last = False
    while not last:
        last = not going  # once more after both have ended, or the last drawing could be missed
        try:
            seen.append((os.stat(BOX + "/data/now.json").st_ino, read("one")[1]["at"]))
        except (OSError, ValueError) as e:
            seen.append((0, repr(e))) if isinstance(e, ValueError) else None
        time.sleep(0.002)


t = threading.Thread(target=watch)
t.start()
two = [threading.Thread(target=strip, args=(608, 231), kwargs={"out": o}) for o in ("one", "other")]
[x.start() for x in two], [x.join() for x in two]
going = False
t.join()
check("older ones are drawn at once, and then counted anew", sorted({a for _, a in seen}), [now["at"] - 300, now["at"]])
check("two at once count only once", len({i for i, _ in seen}), 2)
check("both have the new ones", (read("one")[1]["at"], read("other")[1]["at"]), (now["at"], now["at"]))

# While one strip draws the old numbers another may have counted. This engine brings that about: after its first drawing the new numbers are there.
older(300)
beside = os.path.dirname(os.path.dirname(subprocess.run(["git", "-C", ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True).stdout.strip()))
engine = next(e for e in (os.environ.get("E2D"), shutil.which("e2d"), *(f"{beside}/{d}/tmp/target/release/e2d" for d in ("phantom-engine", "engine-2d"))) if e and os.path.exists(e))
with open(BOX + "/fresh", "w") as f:
    json.dump(now, f)
with open(BOX + "/engine", "w") as f:
    f.write(f"#!/bin/sh\n'{engine}' \"$@\"; code=$?\n[ -e '{BOX}/fresh' ] && mv '{BOX}/fresh' '{BOX}/data/now.json'\nexit $code\n")
os.chmod(BOX + "/engine", 0o755)
strip(608, 231, E2D=BOX + "/engine")
check("numbers that another strip counted meanwhile are drawn too", read()[1]["at"], now["at"])

# What cannot be read is said
r = strip(608, 231, METRICS_WORK=BOX + "/nowhere", METRICS_DATA=BOX + "/empty")
check("without a folder of work it says Unknown, and has no points", (r.returncode, read()[1]["points"], read()[1]["number"]["words"][0]), (0, [], "Unknown"))
for by, face in ((300, "old, %H:%M"), (90000, "old, %-d %b")):
    older(by)
    for h in (66, 231):
        r, d = strip(608, h, METRICS_WORK=BOX + "/nowhere"), read()[1]
        words = " ".join(d["number"]["words"])
        check(f"a count that fails leaves the curve of {by} seconds ago, {h} high", (r.returncode, len(d["points"]) > 95, d["at"], d["old"]), (0, True, now["at"] - by, True))
        check("  its face says from when", d.get("state"), time.strftime(face, time.localtime(now["at"] - by)))
        check("  and the box how old, and why", ("5 min ago" if by == 300 else "25 h 00 ago") in words and BOX + "/nowhere cannot be read" in words)
for args in ((608,), ("wide", 231), (10, 231)):
    r = strip(*args)
    check(f"refused with one line: {args}", (r.returncode, r.stdout, r.stderr.count("\n")), (1, "", 1))
r = strip(608, 231, E2D="/usr/bin/false")
check("an engine that fails is said in one line, and the last strip stays", (r.returncode, r.stderr.count("\n"), len(read()[0])), (1, 1, 608 * 231 * 4))
check("nothing half is left", sorted(f for f in os.listdir(BOX) if f.count(".") > 1), [])

# The head of the whole screen, one cell wider each time: "t target" comes once there is room beside the time, and never lies on it.
with open(BOX + "/data/now.json", "w") as f:
    json.dump(now, f)
r = subprocess.run([ROOT + "/now", "demo", "test", BOX + "/data/now.json"], input="".join(f"size {n}x47\nwait 100\ntexts\nhints\n" for n in range(28, 48)), capture_output=True, text=True)
said = r.stdout.split("\n")
there = sum(l.endswith('"t target"') and not l.startswith("hint") for l in said)
check("the target's key stands in the head only where there is room", (r.returncode, 0 < there < 20, [l for l in said if "stand on each other" in l and "t target" in l]), (0, True, []))

shutil.rmtree(BOX)
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
