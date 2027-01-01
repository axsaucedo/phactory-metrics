#!/usr/bin/env python3
"""Makes up each sign of signs.py once, and looks whether exactly that one is told, and none where nothing is wrong.

  checks/signs.py         the messages go to a stand-in for ph, which writes them down
  checks/signs.py real    the messages of the signs go to the phantom by the real ph tell, and the notifications to this Mac, each marked as made up.
                          real memory: only that sign
"""
import json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW, MIN, HOUR = 1_800_000_000, 60, 3600
real, failed = sys.argv[1:2] == ["real"], 0
utc = lambda t: time.strftime("%Y-%m-%d %H:%M", time.gmtime(t))
session = lambda pane, program="claude", state="working", **more: {"pane": pane, "program": program, "state": state, "phantom": False, "parent": "phantom", "waiting_since": None, "kind": "", **more}
piece = lambda place, who, state="going", ended=0: {"id": f"x{place}", "place": place, "session": who, "state": state, "proof": "a test" if ended else "", "ended": utc(ended) if ended else ""}
run = lambda pane, ago, what="make test-all": {"what": what, "piece": "x12" if pane == "tide" else "x1", "folder": "/made/up/lighthouse", "pane": pane, "asked": NOW - ago, "began": 0}
heavy = lambda waits=(), runs=(), idle=20, **more: {"heavy": {"places": 6, "load": 21.6, "idle": idle, "free": 42, "memory": "well", "runs": list(runs), "waits": sorted(waits, key=lambda r: r["asked"]), **more}}
FINE = {"held": "0", "ls": [session("phantom", phantom=True), session("harbour"), session("tide", "copilot"), session("p9", "zsh", "working", parent="harbour")],
        "work": [piece(1, "harbour"), piece(12, "tide"), piece(None, "old", "done", NOW - HOUR)], "credits": "used 5 left 1000 overage 0", **heavy([run("harbour", 5 * MIN), run("tide", 50 * MIN)])}
WAIT = FINE["heavy"]["waits"]


def told(steps, seen=None, stop=0, send=False, rests=0, slow=0, notes=False, noter=0, hangs=0, bare="", **more):
    """Plays looks, as (seconds after NOW, what differs from FINE), and gives what each told the phantom, or with notes the host user."""
    os.makedirs(ROOT + "/tmp", exist_ok=True)
    box, out = tempfile.mkdtemp(dir=ROOT + "/tmp"), []
    try:
        os.makedirs(box + "/bin")
        with open(box + "/bin/ph", "w") as f:
            f.write(f'#!/bin/sh\nprintf "%s\\n" "$3" > "{box}/heard"\nsleep {slow}\nexit {stop}\n')
        with open(box + "/bin/terminal-notifier", "w") as f:
            f.write(f'#!/bin/sh\nprintf "%s. %s%s" "$2" "$6" "${{9:+ }}${{10}}" > "{box}/noted"\nsleep {hangs}\nexit {noter}\n')
        os.chmod(box + "/bin/ph", 0o755), os.chmod(box + "/bin/terminal-notifier", 0o755)
        if bare:
            os.remove(f"{box}/bin/{bare}")
        if seen is not None:
            with open(box + "/signs.json", "w") as f:
                json.dump({"at": NOW - 5 * MIN, "seen": seen}, f)
        for after, other in steps:
            for name, what in (FINE | other).items():
                with open(f"{box}/{name}" + ("" if name in ("credits", "held") else ".json"), "w") as f:
                    f.write(what if isinstance(what, str) else json.dumps({**what, "t": NOW + after - what["t"]} if name == "guard" else what))
            with open(box + "/now", "w") as f:
                f.write(str(NOW + after))
            for name in ("heard", "noted"):
                if os.path.exists(f"{box}/{name}"):
                    os.remove(f"{box}/{name}")
            env = os.environ | {"SIGNS_FROM": box, "SIGNS_LONGEST": "5" if slow or hangs else "30", "METRICS_DATA": box, "METRICS_SETTINGS": ROOT + "/settings.conf", **more} | ({} if send else {"PATH": box + "/bin:" + ("/usr/bin:/bin" if bare else os.environ["PATH"])})
            subprocess.run([sys.executable, ROOT + "/signs.py", *(["rests", str(rests)] if rests and not after else [])], env=env, check=True, stdout=subprocess.DEVNULL)
            if notes:
                out.append(open(box + "/noted").read().removeprefix("Trial: ") if os.path.exists(box + "/noted") else "")
            elif send:
                with open(box + "/signs.log") as f:
                    out.append(f.read().strip())
            else:
                out.append(open(box + "/heard").read().strip().removeprefix("Trial, all made up. From phactory-metrics: ") if os.path.exists(box + "/heard") else "")
        return out
    finally:
        shutil.rmtree(box)


def check(what, got, want):
    global failed
    failed += got != want
    print(("ok    " if got == want else "WRONG ") + what + ("" if got == want else f"\n  {got!r}\n  and not\n  {want!r}"))


no_copilot = [p for p in FINE["ls"] if p["program"] != "copilot"]
asks = lambda *who: {"ls": FINE["ls"] + [session(w, state="blocked", waiting_since=t, kind=k) for w, t, k in who]}
old_work = {"work": FINE["work"][:2] + [piece(None, "old", "done", NOW - 5 * HOUR)]}
GO = [run("harbour", 9 * MIN), run("tide", 9 * MIN)]
JUDGE = " Judge how much should run side by side and change it with: ph heavy --places N \"WHY\". Aim for the most finished work."
guard = lambda holds=True, ago=30, held=8, pressure=4, system=5, **gb: {"guard": {"t": ago, "pressure": pressure, "system": system, "guard": {"holds": holds}, "rows": {"app:" + k: {"mb": v * 1024} for k, v in gb.items()}}, "held": str(held)}
FULL = guard(firefox=8.2, lighthouse=12) | heavy(free=12)
ONE = {  # each sign: what is made up, since when, and what is told
    "Copilot idle": ({"ls": no_copilot}, {"copilot": NOW - 12 * MIN}, "No Copilot session worked at any look for 12 min, and 1,000 credits are left."),
    "no piece in 3 hours": (old_work, {"finished": NOW - 4 * HOUR}, "No piece was finished with proof in 3 hours, and sessions worked at each look. The last one was 5 h 00 ago."),
    "a question": (asks(("kite", NOW - 16 * MIN, "permission")), {}, "At a question for over 15 minutes: kite (a permission, 16 min)."),
    "the Mac idle": (heavy(WAIT, idle=90), {"mac": NOW - 6 * MIN}, "Runs wait though the Mac has room.\nRuns: 0 go of at most 6, 2 wait, the oldest: make test-all of lighthouse, tide, 50 min; make test-all of lighthouse, harbour, 5 min. Load 22, processor idle 90%, memory available 42%." + JUDGE),
    "the processor full": (heavy(WAIT, GO, 3), {"full": NOW - 6 * MIN}, "The processor was full at each look for 6 min, and 2 runs go.\nRuns: 2 go of at most 6, 2 wait, the oldest: make test-all of lighthouse, tide, 50 min; make test-all of lighthouse, harbour, 5 min. Load 22, processor idle 3%, memory available 42%." + JUDGE),
    "the line": (heavy([run("tide", i * MIN) for i in range(1, 11)] + [run("p9", 25 * MIN, "make lint")]), {},
                 "11 runs wait in ph heavy. Place 1 of the work waits 25 min for its run.\nRuns: 0 go of at most 6, 11 wait, the oldest: make lint of lighthouse, p9, 25 min; make test-all of lighthouse, tide, 10 min; make test-all of lighthouse, tide, 9 min. Load 22, processor idle 20%, memory available 42%." + JUDGE),
    "memory": (FULL, {}, "phtop holds 8 runs back, since macOS says that memory is critically short. 12% of the memory is available. Firefox uses 8 GB: close it if you can.\nRuns: 0 go of at most 6, 0 wait. Load 22, processor idle 20%, memory available 12%." + JUDGE),
}
if real:
    for name, (other, seen, _) in ONE.items():
        if sys.argv[2:] and name not in sys.argv[2:]:
            continue
        print(name, "->", told([(0, other)], seen, send=True)[0])
    sys.exit()
for name, (other, seen, want) in ONE.items():
    check(f"{name} is told, and nothing else", told([(0, other)], seen)[0], want)
check("an hour without a sign says nothing", told([(i * 5 * MIN, {**heavy([run("harbour", -i * 5 * MIN)]), "work": FINE["work"][:2] + [piece(None, "old", "done", NOW)]}) for i in range(13)], {"finished": NOW - 9 * HOUR}), [""] * 13)
check("without credits Copilot may be idle", told([(0, {"ls": no_copilot, "credits": "used 5 left 0 overage 0"})], {"copilot": NOW - HOUR})[0], "")
check("idle for a moment is no sign, and for 10 minutes it is", [bool(t) for t in told([(i * 5 * MIN, {"ls": no_copilot}) for i in range(3)], {})], [False, False, True])
check("a night in which nobody works has no piece and no sign of it", told([(0, old_work | {"ls": [session("harbour", state="idle"), session("tide", "copilot")][:1], "credits": "left 0"})], {"finished": NOW - 4 * HOUR})[0], "")
check("one that asks without a time counts from when it was first seen", [bool(t) for t in told([(i * 5 * MIN, asks(("kite", None, "needs"))) for i in range(4)], {})], [False, False, False, True])
check("10 that wait are not over 10, and place 12 may wait", told([(0, heavy([run("tide", 50 * MIN)] * 10))], {})[0], "")
check("what runs doesn't wait", told([(0, heavy(runs=[run("harbour", 50 * MIN)] * 30))], {})[0], "")
KITE, FREE = ONE["a question"][0], heavy()
fresh = lambda i, *parts: (i * 10 * MIN, FREE | {"work": FINE["work"][:2] + [piece(None, "old", "done", NOW + i * 10 * MIN)]} | {k: v for p in parts for k, v in p.items()})
spoke = lambda steps, **more: [i for i, t in enumerate(told(steps, {}, **more)) if t]
check("1 run that fills the processor is no sign", told([(0, heavy(runs=GO[:1], idle=3))], {"full": NOW - HOUR})[0], "")
check("  and a full one for a moment neither", told([(0, heavy(runs=GO, idle=3))], {})[0], "")
check("numbers of the Mac that ph can't read are named, and hide no sign", told([(0, heavy([run("harbour", 25 * MIN)], load=None, idle=None, free=None))], {"mac": NOW - HOUR, "full": NOW - HOUR})[0].split("\n")[1],
      "Runs: 0 go of at most 6, 1 wait, the oldest: make test-all of lighthouse, harbour, 25 min. Load unknown, processor idle unknown, memory available unknown." + JUDGE)
check("a sign of the runs that was told already brings no numbers to another", told([(0, ONE["the line"][0]), (5 * MIN, {**ONE["the line"][0], **KITE})], {})[1], "At a question for over 15 minutes: kite (a permission, 21 min).")
check("a sign that stands for 5 hours is told once", spoke([fresh(i, KITE) for i in range(30)]), [0])
check("one that comes and goes is told once an hour", spoke([fresh(i, KITE if i % 2 == 0 else {}) for i in range(20)]), [0, 6, 12, 18])
check("one that came back within the hour is told when the hour is over", spoke([fresh(i, {} if i == 1 else KITE) for i in range(20)]), [0, 6])
check("one that is over for more than an hour is told at once", spoke([fresh(i, {} if 1 <= i <= 8 else KITE) for i in range(20)]), [0, 9])
both = asks(("kite", NOW - 16 * MIN, "permission"), ("gull", NOW - HOUR, "needs"))
check("a second session that asks is told alone", told([fresh(0, KITE), fresh(1, both)], {})[1], "At a question for over 15 minutes: gull (a question, 70 min).")
check("a source that is silent for a look doesn't end a sign", spoke([fresh(i, {"ls": "no json"} if i == 7 else KITE) for i in range(20)]), [0])
check("  and not what has lasted", told([(0, {"ls": no_copilot}), (5 * MIN, {"ls": "no json"}), (10 * MIN, {"ls": no_copilot})], {})[2][:10], "No Copilot")
check("while the work rests an idle Copilot is no sign, and after it once it has been idle for 10 minutes", spoke([fresh(i, {"ls": no_copilot}) for i in range(12)], rests=1), [7])
check("  and the other signs are told", bool(told([fresh(0), fresh(1, KITE)], {}, rests=1)[1]), True)
check("one that the phantom didn't get is told at the next look", [bool(t) for t in told([(0, ONE["a question"][0]), (5 * MIN, ONE["a question"][0])], {}, stop=1)], [True, True])
check("a source that doesn't answer hides no other sign", told([(0, {"heavy": "no json", "work": "", **ONE["a question"][0]})], {})[0], ONE["a question"][2])
check("after a gap nothing is taken for having lasted", told([(HOUR, {"ls": no_copilot, **heavy()})], {"copilot": NOW - HOUR})[0], "")
# The notifications of the Mac.
noted = lambda steps, **more: told(steps, {}, notes=True, **more)
at = lambda m, *parts: (m * MIN, {k: v for p in (FREE, guard(False), *parts) for k, v in p.items()})
short = "phtop holds 8 runs back, since macOS says that memory is critically short. 12% of the memory is available."
close = " Firefox uses 8 GB: close it if you can."
check("a hold-up is noted at once, again after 10 minutes, and once when it is over", noted([at(m, FULL) for m in (0, 5, 10, 15, 20)] + [at(25), at(30)]),
      ["Work is held up. " + short + close + " Glass", "", "Work is held up. " + short + close + " For 10 min now. Glass", "", "Work is held up. " + short + close + " For 20 min now. Glass", "Work goes on. Nothing holds the runs up any more. It took 25 min.", ""])
check("where nobody can do anything it is noted once, without a sound, and at its end", noted([at(m, guard(lighthouse=12, firefox=0.4), heavy(free=12)) for m in (0, 5, 10, 15)] + [at(20)]), ["Work is held up. " + short, "", "", "", "Work goes on. Nothing holds the runs up any more. It took 20 min."])
check("a program that is no browser has no name in it", "lighthouse" in noted([at(0, FULL)])[0], False)
check("one that comes and goes is noted every 10 minutes at most", [bool(t) for t in noted([at(0, FULL), at(3), at(6, FULL), at(9, FULL), at(12, FULL)])], [True, True, False, False, True])
check("runs that wait too long are noted too, once", [t[:60] for t in noted([at(0, ONE["the line"][0]), at(10, ONE["the line"][0]), at(15)])], ["Work is held up. 11 runs wait in ph heavy. Place 1 of the wo", "", "Work goes on. Nothing holds the runs up any more. It took 15"])
check("a hold with nobody waiting is none", noted([at(0, guard(held=0, firefox=8))]), [""])
check("a guard that holds nothing is none", noted([at(0, guard(False, firefox=8))]), [""])
check("a guard that fell silent neither begins nor ends one", [bool(t) for t in noted([at(0, FULL), at(5, guard(False, ago=600)), at(10, FULL)])], [True, False, True])
check("one that the Mac didn't take is tried again at the next look", [bool(t) for t in noted([at(0, FULL), at(5, FULL)], noter=1)], [True, True])
check("the phantom hears of it once", [bool(t) for t in told([at(m, FULL) for m in (0, 5, 10)], {})], [True, False, False])
check("without terminal-notifier the phantom still hears", told([at(0, FULL)], {}, bare="terminal-notifier")[0][:25], "phtop holds 8 runs back, ")

# The guard may hold while much is free. Then to close a browser helps nothing.
says = lambda free, **more: noted([at(0, guard(firefox=8.2, **more), heavy(free=free))])[0].removeprefix("Work is held up. phtop holds ")
check("the real one of 1 January, 13:50: no advice with 66% available, and no sound", says(66, held=4, pressure=1, system=None), "4 runs back, since memory was short a moment ago. 66% of the memory is available.")
check("  nor while macOS says critical", "close" in says(31), False)
check("  but with 30% there is", says(30).endswith(close + " Glass"), True)
check("a system program that holds the memory is the reason, and no browser helps against it, also while macOS says critical", [says(12, held=1, pressure=p, system=30.4) for p in (1, 4)], ["1 run back, since a system program uses 30 GB. 12% of the memory is available."] * 2)
check("where nobody knows what is available there is no advice", says(None), "8 runs back, since macOS says that memory is critically short.")

EMPTY = guard(held=0, firefox=8.2)
check("an empty line for a moment ends no hold", [t[:16] for t in noted([at(0, FULL), at(5, EMPTY), at(10, FULL), at(15, EMPTY), at(20)])], ["Work is held up.", "", "Work is held up.", "", "Work goes on. No"])
check("  and the phantom isn't told again", [bool(t) for t in told([at(0, FULL), at(5, EMPTY)] + [at(m, FULL if m % 10 else EMPTY) for m in range(10, 95, 5)], {})], [True] + [False] * 18)
check("runs that wait too long end no hold of the memory", [t[:16] for t in noted([at(0, FULL), at(5, EMPTY, ONE["the line"][0]), at(10, EMPTY), at(15)])], ["Work is held up.", "", "", "Work goes on. No"])
check("after a gap nobody says how long it took", noted([at(0, FULL), at(540)])[1], "Work goes on. Nothing holds the runs up any more.")
check("  nor for how long it has lasted", noted([at(0, FULL), at(540, FULL)])[1], "Work is held up. " + short + close + " Glass")
check("memory that joins runs that wait is noted too", [bool(t) for t in noted([at(0, ONE["the line"][0])] + [at(m, ONE["the line"][0], guard()) for m in (10, 20)])], [True, True, False])
check("a terminal-notifier that hangs is not asked again at once", [bool(t) for t in noted([at(0, FULL), at(5, FULL)], hangs=10)], [True, False])
check("without a ph the Mac still hears", noted([at(0, FULL)], bare="ph")[0][:16], "Work is held up.")

# What a reader found.
check("a ph tell that gives no answer in time is not told again", spoke([fresh(i, KITE) for i in range(4)], slow=10), [0])
check("while the memory is critical runs have to wait", told([(0, heavy(WAIT, idle=90, memory="critical"))], {"mac": NOW - HOUR})[0], "")
later = lambda at: asks(("kite", NOW + at * MIN, "needs"))
check("a second question of a session isn't taken for the first", spoke([fresh(0, later(0)), fresh(1, later(9)), fresh(2, later(9)), fresh(3, later(9))]), [3])
check("  and is told though the first was told a moment ago", spoke([fresh(0, later(-20)), fresh(1, later(5)), fresh(2, later(5)), fresh(3, later(5))]), [0, 2])
LONG = [run("tide", MIN)] * 11
check("a piece at the top that waits long is told also while over 10 wait", spoke([fresh(0, heavy(LONG)), fresh(1, heavy(LONG + [run("harbour", 30 * MIN)]))]), [0, 1])
check("  and the next such piece too", spoke([fresh(0, {**heavy([run("harbour", HOUR)])}), fresh(1, {"work": FINE["work"] + [piece(2, "gull")], **heavy([{**run("gull", HOUR), "piece": "x2"}])})]), [0, 1])
check("an answer of ph in another form hides no other sign", told([(0, {"heavy": {"waits": []}, **KITE})], {})[0], ONE["a question"][2])
asleep = time.localtime(NOW).tm_hour
with tempfile.TemporaryDirectory(dir=ROOT + "/tmp") as box:
    with open(box + "/settings.conf", "w") as f:
        f.write("target = 100\nusual = 5\ncredits = /bin/echo --json=yes left 5\n")
    seen = subprocess.run([sys.executable, "-c", "import count; print(count.settings()['credits'])"], cwd=ROOT, env=os.environ | {"METRICS_SETTINGS": box + "/settings.conf", "METRICS_DATA": box}, capture_output=True, text=True).stdout.strip()
    check("a command in the settings may have words and a = behind it", seen, "/bin/echo --json=yes left 5")
check("in the hours of rest that t sets an idle Copilot is no sign", told([(0, {"ls": no_copilot, "targets": [[0, 100, [asleep, (asleep + 1) % 24]]]})], {"copilot": NOW - HOUR})[0], "")
everything = told([(0, {"ls": no_copilot + asks(*((f"kite-{i}", NOW - HOUR, "needs") for i in range(6)))["ls"][4:], **old_work, **heavy(ONE["the line"][0]["heavy"]["waits"], idle=90)})], {"copilot": NOW - HOUR, "finished": NOW - 4 * HOUR, "mac": NOW - HOUR})[0]
check("all that can come at once is 5 lines", len(everything.split("\n")), 5)
sys.exit(failed > 0)
