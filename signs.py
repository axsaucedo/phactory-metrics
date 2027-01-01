#!/usr/bin/env python3
"""Looks for 7 signs that something holds the work up, and wakes the phantom of ph by ph tell only for those. No model, and no message without a sign.
Of a hold-up, which is sign 5 or 7, you hear too, by a notification of the Mac.

  signs.py              look once, and tell what is new. A timer calls it every 5 minutes
  signs.py show         look once and print it, and tell and keep nothing
  signs.py rests HOURS  the work rests for so long, so an idle Copilot is no sign. 0 ends the rest

1. Copilot was idle at each look for 10 minutes, and credits are left. Needs the line credits in the settings, a command that prints "left N".
   The hours of rest that t on the screen sets count as rest too.
2. Sessions worked at each look for 3 hours, and no piece was finished with proof in that time.
3. A session has stood at a question for 15 minutes.
4. At each look for 5 minutes the processor was idle by half or more and runs waited in ph heavy, and the memory isn't critical, since then they have to.
5. Over 10 runs wait in ph heavy, or one of a piece at the places 1 to 10 has waited over 20 minutes.
6. The processor was full, with less than 10 % idle, at each look for 5 minutes while several runs of ph heavy went.

7. The guard of phtop holds runs back, with its reason. Only if that is macOS saying that memory is critical, and 30% or less is available, it names a browser that
   uses 1 GB or more, since to close that can help then.

Signs 4 to 7 come in one line, and below it stand the numbers to judge by how many runs may go side by side. Signs 4 to 6 need a ph with ph heavy
--now and --places, and stay off with an older one.

The notification comes at once, every 10 minutes while the hold-up lasts and you can do something, and once when it's over. It needs terminal-notifier,
and has a sound only if you can do something.

All that is new at one look is one message. A sign is told once until it is over, and one that comes back is told at most once an hour. Each
question is a sign of its own, if ph knows since when it waits. What was seen and
told is in data/signs.json. A source that doesn't answer gives no sign, and data/signs.log names it. For a check SIGNS_FROM is a folder with made-up
answers: ls.json, work.json, heavy.json, guard.json, held, credits and now.
"""
import calendar, json, os, re, shlex, subprocess, sys, time
import count

MIN, HOUR = 60, 3600
LONGEST = float(os.environ.get("SIGNS_LONGEST", 90))
OF_RUNS = {"memory", "mac", "line", "first", "full"}
HOLD_UPS = {"memory", "line", "first"}
BROWSERS = {"firefox": "Firefox", "google chrome": "Chrome", "safari": "Safari", "brave browser": "Brave", "microsoft edge": "Edge", "arc": "Arc"}
CLOSE = ": close it if you can."
LARGE = 28  # GB of a system program from which on the guard of phtop holds runs, as in its guard.py
MADE_UP = os.environ.get("SIGNS_FROM")
BOX = MADE_UP or count.DATA


def read(path, other=None):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return other


now = int(read(MADE_UP + "/now") if MADE_UP else time.time())


def ask(name, *command, limit=20):
    """What a source says. Made up, it is the file of that name."""
    if MADE_UP:
        return read(f"{MADE_UP}/{name}") or ""
    r = subprocess.run(command, capture_output=True, text=True, timeout=limit, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise OSError(f"{name} ended with {r.returncode}")
    return r.stdout


def heavy():
    """What goes and waits in ph heavy, and how the Mac is. An older ph would take --now for a command and put it into the line, so its help is asked first."""
    if not MADE_UP and "--places" not in ask("help", "ph", "help", "heavy"):
        raise OSError("this ph has no ph heavy --now and --places yet")
    said = json.loads(ask("heavy.json", "ph", "heavy", "--now", "--json"))
    return {k: said[k] for k in ("waits", "runs", "places", "load", "idle", "free", "memory")}


def held():
    """How many runs wait in ph heavy, by the files of its line whose program still lives. This works with each ph."""
    if MADE_UP:
        return int(ask("held") or 0)
    pids = [n.split(".")[-1] for n in os.listdir(count.PH + "/heavy/next")]
    return subprocess.run(["ps", "-o", "command=", "-p", ",".join(pids or ["0"])], capture_output=True, text=True, timeout=20).stdout.count("ph heavy ")


def memory(free):
    """What the guard of phtop says in its last minute: None if it holds nothing, and no words if it holds and nobody waits right now.

    free: how much of the memory is available, in %, or None. Only when little is left does it help to close a browser."""
    said = read((MADE_UP + "/guard.json") if MADE_UP else count.PH + "/plugins-data/phtop/now.json")
    if not said:
        return None  # no guard here
    last = json.loads(said)
    if now - last["t"] > 5 * MIN:
        raise OSError("the guard of phtop is silent")
    if not last["guard"]["holds"]:
        return None
    n = held()
    if not n:
        return ""
    large, critical = last.get("system") or 0, last.get("pressure", 1) >= 4
    why = f"a system program uses {large:.0f} GB" if large >= LARGE else "macOS says that memory is critically short" if critical else "memory was short a moment ago"
    words = f"phtop holds {n} {'run' if n == 1 else 'runs'} back, since {why}." + ("" if free is None else f" {free:.0f}% of the memory is available.")
    use = {BROWSERS[k[4:].lower()]: r["mb"] / 1024 for k, r in last["rows"].items() if k.startswith("app:") and k[4:].lower() in BROWSERS}
    most = max(use, key=use.get, default=None)
    helps = critical and large < LARGE and free is not None and free <= 30 and most and use[most] >= 1
    return words + (f" {most} uses {use[most]:.0f} GB{CLOSE}" if helps else "")


def numbers(mac):
    """What the phantom needs to say how many runs may go side by side, and how it says so."""
    runs, known = mac["waits"], lambda n, unit="": "unknown" if n is None else f"{n:.0f}{unit}"
    oldest = ", the oldest: " + "; ".join(f"{r['what']} of {os.path.basename(r['folder'])}, {r['pane'] or 'no pane'}, {long(now - r['asked'])}" for r in runs[:3]) if runs else ""
    return (f"Runs: {len(mac['runs'])} go of at most {mac['places']}, {len(runs)} wait{oldest}. Load {known(mac['load'])}, processor idle {known(mac['idle'], '%')}, memory available {known(mac['free'], '%')}. "
            "Judge how much should run side by side and change it with: ph heavy --places N \"WHY\". Aim for the most finished work.")


def long(seconds):
    m = int(seconds) // MIN
    return f"{m} min" if m < 120 else f"{m // 60} h {m % 60:02}"


def look(seen, rests):
    """The signs of this moment as {key: line}, since when each state holds, the sources that were silent, and the signs that were looked for.

    seen: since when each state held at the look before."""
    signs, silent, still, looked = {}, [], {}, set()

    def since(key, holds):
        if holds:
            still[key] = seen.get(key, now)
        return now - still[key] if holds else -1

    def part(name, f):
        try:
            got = f()
            looked.add(name)
            return got
        except Exception as e:  # one that doesn't answer may not hide the others
            silent.append(f"{name}: {type(e).__name__} {e}"[:200])

    sessions = part("sessions", lambda: [p for p in json.loads(ask("ls.json", "ph", "ls", "--json")) if not p.get("phantom") and p["pane"] != "phantom"])
    work = part("work", lambda: json.loads(ask("work.json", "ph", "work", "ls", "--json")))
    mac = part("runs", heavy)
    runs, go, free = (mac["waits"], mac["runs"], mac["idle"]) if mac else ([], [], None)

    short = part("memory", lambda: memory(mac and mac["free"]))
    if short:
        signs["memory"] = short
    elif short == "":  # the line can be empty for a moment, and that ends no hold
        looked.discard("memory")

    command = str(count.settings().get("credits", "")) or MADE_UP

    def copilot():
        idle_for = since("copilot", not rests and not any(p["program"] == "copilot" and p["state"] == "working" for p in sessions))
        if idle_for >= 10 * MIN and (left := int(re.search(r"left (\d+)", ask("credits", *map(os.path.expanduser, shlex.split(command))))[1])) > 0:
            signs["copilot"] = f"No Copilot session worked at any look for {long(idle_for)}, and {left:,} credits are left."

    def finished():
        busy = since("finished", any(p["state"] == "working" for p in sessions))
        ends = [calendar.timegm(time.strptime(p["ended"], "%Y-%m-%d %H:%M")) for p in work if p["state"] == "done" and p["proof"] and p["ended"]]
        if busy >= 3 * HOUR and not any(now - 3 * HOUR < t <= now for t in ends):
            signs["finished"] = f"No piece was finished with proof in 3 hours, and sessions worked at each look. The last one was {long(now - max(ends))} ago." if ends else "No piece was finished with proof in 3 hours."

    def questions():
        for p in sessions:
            if p["state"] == "blocked":
                at = p.get("waiting_since")
                key = f"questions {p['pane']} {at or ''}"
                first = since(key, True)
                waited = now - at if at else first
                if waited >= 15 * MIN:
                    signs[key] = (waited, f"{p['pane']} ({'a permission' if p.get('kind') == 'permission' else 'a question'}, {long(waited)})")

    def room():
        if since("mac", bool(runs) and free >= 50 and mac["memory"] != "critical" and short is None) >= 5 * MIN:
            signs["mac"] = f"{'A run waits' if len(runs) == 1 else 'Runs wait'} though the Mac has room."

    def full():
        full_for = since("full", len(go) > 1 and free < 10)
        if full_for >= 5 * MIN:
            signs["full"] = f"The processor was full at each look for {long(full_for)}, and {len(go)} runs go."

    def line():
        if len(runs) > 10:
            signs["line"] = f"{len(runs)} runs wait in ph heavy."

    def first():
        places = {p["id"]: p["place"] for p in work if p.get("place")}
        for r in runs:  # the longest first
            n, waited = places.get(r["piece"], 999), now - r["asked"]
            if n <= 10 and waited > 20 * MIN:
                signs.setdefault("first " + r["piece"], f"Place {n} of the work waits {long(waited)} for its run.")

    if sessions is not None:
        part("questions", questions)
        if command:
            part("copilot", copilot)
    if sessions is not None and work is not None:
        part("finished", finished)
    if free is not None:
        part("mac", room), part("full", full)
    if mac:
        part("line", line)
    if None not in (work, mac):
        part("first", first)
    if mac and any(k.split()[0] in OF_RUNS for k in signs):
        signs["numbers"] = numbers(mac)
    still.update({k: t for k, t in seen.items() if k.split()[0] not in looked})
    return signs, still, silent, looked


def text(signs, keys):
    """The message for these signs, in at most 5 lines: one for all of the runs and one for their numbers, and one for all questions."""
    asks = [s[1] for s in sorted((signs[k] for k in keys if k.startswith("questions ")), reverse=True)]
    of_runs = [signs[k] for k in keys if k.split()[0] in OF_RUNS]
    more = lambda what, most: f"{len(what) - most} more" if len(what) > most else ""
    return "\n".join([signs[k] for k in keys if k in ("copilot", "finished")]
                     + [" ".join(of_runs[:4] + [f"And {more(of_runs, 4)}."] * (len(of_runs) > 4))] * bool(of_runs) + [signs.get("numbers")] * (bool(of_runs) and "numbers" in signs)
                     + ["At a question for over 15 minutes: " + ", ".join(asks[:3] + [f"and {more(asks, 3)}"] * (len(asks) > 3)) + "."] * bool(asks))


def notify(words, sound, title="Work is held up"):
    try:
        r = subprocess.run(["terminal-notifier", "-title", ("Trial: " if MADE_UP else "") + title, "-subtitle", "phactory-metrics", "-message", words, "-group", "phactory-metrics"]
                           + ["-sound", "Glass"] * sound, capture_output=True, text=True, timeout=min(20, LONGEST))
        came, why = r.returncode == 0, r.stderr.strip()[:200]
    except subprocess.TimeoutExpired:  # it may have been shown, and too often is worse
        came, why = True, "no answer"
    log(f"notification{' (' + why + ')' if why else ''}: {words}")
    return came


def alert(signs, looked, was):
    """Tells the host user of a hold-up. was and the answer: its signs, since when it lasts and was last seen, what of it was told, and when."""
    by = [k for k in signs if k.split()[0] in HOLD_UPS]
    unknown = [k for k in was.get("by", []) if k not in by and k.split()[0] not in looked]
    at, told, sure = was.get("at", 0), was.get("told", []), now - was.get("last", 0) <= 20 * MIN  # after a gap nobody knows how long it took
    if not by:
        if unknown or not was.get("by"):
            return was
        if told:
            notify("Nothing holds the runs up any more." + (f" It took {long(now - was['since'])}." if sure else ""), False, "Work goes on")
        return {"at": at}
    since = was["since"] if was.get("by") and sure else now
    kinds = sorted({"memory" if k == "memory" else "runs" for k in by})
    words = " ".join(signs[k] for k in by[:2])
    due = not told or CLOSE in words or "memory" in kinds and "memory" not in told
    if due and now - at >= 10 * MIN - 15:  # a timer isn't on the second
        if notify(words + (f" For {long(now - since)} now." if told and now > since else ""), CLOSE in words):
            told, at = sorted({*told, *kinds}), now
    return {"since": since, "last": now, "by": by + unknown, "told": told, "at": at}


def log(what):
    with open(BOX + "/signs.log", "a") as f:
        f.write(f"{time.strftime('%d %b %H:%M', time.localtime(now))} {what}\n")


def main(words):
    os.makedirs(BOX, exist_ok=True)
    if words[:1] == ["rests"]:
        try:
            until = now + int(float(words[1]) * HOUR)
        except (IndexError, ValueError):
            sys.exit("signs.py rests HOURS")
        with open(BOX + "/signs.rest", "w") as f:
            f.write(str(until))
        return print("The work rests until " + time.strftime("%d %b %H:%M", time.localtime(until)) if until > now else "The work goes on")
    if words not in ([], ["show"]):
        sys.exit("signs.py [show | rests HOURS]")
    kept = json.loads(read(BOX + "/signs.json") or "{}")
    # After a gap, as when the Mac slept, nobody knows whether a state held all the time.
    seen = kept.get("seen", {}) if now - kept.get("at", 0) <= 20 * MIN else {}
    signs, still, silent, looked = look(seen, now < int(read(BOX + "/signs.rest") or 0) or count.rests(now, count.target_at(now, count.settings())[1]))
    if words:
        return print(text(signs, list(signs)) or "No sign.", *silent, sep="\n")
    told = {}  # sign: [when it was told, whether it was over since]
    for k, (t, over) in kept.get("told", {}).items():
        over = over or k not in signs and k.split()[0] in looked
        if not over or now - t < HOUR:
            told[k] = [t, over]
    try:
        alerted = alert(signs, looked, kept.get("alert", {}))
    except OSError as e:
        alerted = kept.get("alert", {})
        silent.append(f"notification: {type(e).__name__}")
    new = [k for k in signs if k not in told and k != "numbers"]
    if new:
        say = text(signs, new)
        try:  # ph itself waits up to 60 seconds for its answer
            r = subprocess.run(["ph", "tell", "phantom", ("Trial, all made up. " if MADE_UP else "") + "From phactory-metrics: " + say], capture_output=True, text=True, timeout=LONGEST)
            arrived, answer = r.returncode == 0, (r.stdout or r.stderr).strip()
        except subprocess.TimeoutExpired:  # it may have arrived, and twice is worse
            arrived, answer = True, "no answer from ph tell"
        except OSError as e:
            arrived, answer = False, f"ph tell: {type(e).__name__}"
        if arrived:  # else it is told at the next look
            told |= {k: [now, False] for k in new}
        log(f"{answer}: {say}")
    if silent and silent != kept.get("silent"):
        log("left out: " + "; ".join(silent))
    with open(BOX + "/signs.json.new", "w") as f:
        json.dump({"at": now, "seen": still, "told": told, "silent": silent, "alert": alerted}, f)
    os.replace(BOX + "/signs.json.new", BOX + "/signs.json")


if __name__ == "__main__":
    main(sys.argv[1:])
