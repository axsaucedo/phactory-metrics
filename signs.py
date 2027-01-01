#!/usr/bin/env python3
"""Looks for 6 signs that something holds the work up, and wakes the phantom of ph by ph tell only for those. No model, and no message without a sign.

  signs.py              look once, and tell what is new. A timer calls it every 5 minutes
  signs.py show         look once and print it, and tell and keep nothing
  signs.py rests HOURS  the work rests for so long, so an idle Copilot is no sign. 0 ends the rest

1. Copilot has been idle for 10 minutes, and credits are left. Needs the line credits in the settings, a command that prints "left N".
2. Sessions have worked for 3 hours, and no piece was finished with proof in that time.
3. A session has stood at a question for 15 minutes.
4. The Mac has been idle by half or more for 5 minutes, and runs wait in ph heavy.
5. Over 10 runs wait in ph heavy, or one of a piece at the places 1 to 10 has waited over 20 minutes.
6. The processor has been full, with less than 10 % idle, for 5 minutes while several runs of ph heavy go.

Signs 4 to 6 come in one line, and below it stand the numbers to judge by how many runs may go side by side. Full memory is no sign here: the guard
of phtop tells it. They need a ph with ph heavy --now and --places, and stay off with an older one.

All that is new at one look is one message. A sign is told once until it is over, and one that comes back is told at most once an hour. What was seen and
told is in data/signs.json. A source that doesn't answer gives no sign, and data/signs.log names it. For a check SIGNS_FROM is a folder with made-up
answers: ls.json, work.json, heavy.json, credits and now.
"""
import calendar, json, os, re, subprocess, sys, time
import count

MIN, HOUR = 60, 3600
OF_RUNS = {"mac", "line", "full"}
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
    return json.loads(ask("heavy.json", "ph", "heavy", "--now", "--json"))


def numbers(mac):
    """What the phantom needs to say how many runs may go side by side, and how it says so."""
    runs, known = mac["waits"], lambda n, unit="": "unknown" if n is None else f"{n:.0f}{unit}"
    oldest = f", the oldest {long(now - runs[0]['asked'])}" if runs else ""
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

    command = count.settings().get("credits", "") or MADE_UP

    def copilot():
        idle_for = since("copilot", not rests and not any(p["program"] == "copilot" and p["state"] == "working" for p in sessions))
        if idle_for >= 10 * MIN and (left := int(re.search(r"left (\d+)", ask("credits", os.path.expanduser(command)))[1])) > 0:
            signs["copilot"] = f"No Copilot session has worked for {long(idle_for)}, and {left:,} credits are left."

    def finished():
        busy = since("finished", any(p["state"] == "working" for p in sessions))
        ends = [calendar.timegm(time.strptime(p["ended"], "%Y-%m-%d %H:%M")) for p in work if p["state"] == "done" and p["proof"] and p["ended"]]
        if busy >= 3 * HOUR and not any(now - 3 * HOUR < t <= now for t in ends):
            signs["finished"] = f"No piece was finished with proof in 3 hours, and sessions worked all the time. The last one was {long(now - max(ends))} ago." if ends else "No piece was finished with proof in 3 hours."

    def questions():
        stand = []
        for p in sessions:
            first = since("questions " + p["pane"], p["state"] == "blocked")
            waited = max(first, now - p["waiting_since"] if p["state"] == "blocked" and p.get("waiting_since") else -1)
            if waited >= 15 * MIN:
                stand.append((waited, p["pane"], "a permission" if p.get("kind") == "permission" else "a question"))
        for t, who, what in sorted(stand, reverse=True):
            signs["questions " + who] = f"{who} ({what}, {long(t)})"

    def room():
        if since("mac", bool(runs) and free >= 50) >= 5 * MIN:
            signs["mac"] = f"{'A run waits' if len(runs) == 1 else 'Runs wait'} though the Mac has room."

    def full():
        full_for = since("full", len(go) > 1 and free < 10)
        if full_for >= 5 * MIN:
            signs["full"] = f"The processor has been full for {long(full_for)} while {len(go)} runs go."

    def line():
        places = {p["id"]: p["place"] for p in work if p.get("place")}
        place = lambda r: places.get(r["piece"], 999)
        first = [(place(r), r) for r in runs if now - r["asked"] > 20 * MIN and place(r) <= 10]
        name = lambda r: f"{r['what']} of {os.path.basename(r['folder'])}, {r['pane'] or 'no pane'}, {long(now - r['asked'])}"
        why = [f"{len(runs)} runs wait in ph heavy"] * (len(runs) > 10) + [f"place {n} of the work waits {long(now - r['asked'])} for its run" for n, r in sorted(first, key=lambda f: f[0])[:1]]
        if why:
            text = ", and ".join(why)
            signs["line"] = text[0].upper() + text[1:] + ". The oldest: " + "; ".join(map(name, runs[:3])) + "."

    if sessions is not None:
        part("questions", questions)
        if command:
            part("copilot", copilot)
    if sessions is not None and work is not None:
        part("finished", finished)
    if free is not None:
        part("mac", room), part("full", full)
    if None not in (work, mac):
        part("line", line)
    if signs.keys() & OF_RUNS:
        signs["numbers"] = numbers(mac)
    still.update({k: t for k, t in seen.items() if k.split()[0] not in looked})
    return signs, still, silent, looked


def text(signs, keys):
    """The message for these signs, in at most 5 lines: one for all of the runs and one for their numbers, and one for all questions."""
    asks = [signs[k] for k in keys if k.startswith("questions ")]
    of_runs = [signs[k] for k in keys if k in OF_RUNS]
    more = f", and {len(asks) - 3} more" if len(asks) > 3 else ""
    return "\n".join([signs[k] for k in keys if k in ("copilot", "finished")] + [" ".join(of_runs), signs.get("numbers")] * bool(of_runs)
                     + ["At a question for over 15 minutes: " + ", ".join(asks[:3]) + more + "."] * bool(asks))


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
    signs, still, silent, looked = look(seen, now < int(read(BOX + "/signs.rest") or 0))
    if words:
        return print(text(signs, list(signs)) or "No sign.", *silent, sep="\n")
    told = {}  # sign: [when it was told, whether it was over since]
    for k, (t, over) in kept.get("told", {}).items():
        over = over or k not in signs and k.split()[0] in looked
        if not over or now - t < HOUR:
            told[k] = [t, over]
    new = [k for k in signs if k not in told and k != "numbers"]
    if new:
        say = text(signs, new)
        r = subprocess.run(["ph", "tell", "phantom", ("Trial, all made up. " if MADE_UP else "") + "From phactory-metrics: " + say], capture_output=True, text=True, timeout=20)
        if r.returncode == 0:  # else it is told at the next look
            told |= {k: [now, False] for k in new}
        log(f"{(r.stdout or r.stderr).strip()}: {say}")
    if silent and silent != kept.get("silent"):
        log("left out: " + "; ".join(silent))
    with open(BOX + "/signs.json.new", "w") as f:
        json.dump({"at": now, "seen": still, "told": told, "silent": silent}, f)
    os.replace(BOX + "/signs.json.new", BOX + "/signs.json")


if __name__ == "__main__":
    main(sys.argv[1:])
