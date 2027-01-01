#!/usr/bin/env python3
"""Plays the keys of the screen for real, in a ph of its own with made-up numbers: a target, back in time, and to a session that waits.

  checks/keys.py    in tmp/keys. The ph that is in use is not touched, and what is started here is ended by its process id.
"""
import json, os, shutil, signal, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX, SOCK, PH = ROOT + "/tmp/keys", f"/tmp/metrics-{os.getpid()}.s", shutil.which("ph")
failed = 0
shutil.rmtree(BOX, ignore_errors=True)
for d in ("work/one", "ph", "data", "bin"):
    os.makedirs(f"{BOX}/{d}")
now = int(time.time())
env = {k: v for k, v in os.environ.items() if not k.startswith("PH_")} | {
    "PH_DIR": BOX + "/ph", "PH_STORES": BOX, "PH_SOCK": SOCK, "PH_NOTIFY_DRY": BOX + "/banners", "PH_CAFFEINATE": "/usr/bin/true", "PH_NO_PHANTOM": "1", "PH_DEFAULT_CMD": "/bin/sh",
    "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/log", "METRICS_CLAUDE": BOX + "/claude", "METRICS_COPILOT": BOX + "/copilot", "METRICS_DATA": BOX + "/data", "METRICS_WAITS": BOX + "/waits.json",
    "GIT_CONFIG_GLOBAL": BOX + "/gitconfig", "PATH": BOX + "/bin:" + os.environ["PATH"]}


def put(name, text):
    with open(f"{BOX}/{name}", "w") as f:
        f.write(text)


def ph(*args):
    return subprocess.run([PH, *args], env=env, cwd=BOX, capture_output=True, text=True).stdout


def panes():
    return {p["pane"]: p for p in json.loads(ph("ls", "--json") or "[]")}


def until(what, true, seconds=25):
    global failed
    end = time.time() + seconds
    while time.time() < end:
        try:
            if true():
                return print("ok    " + what)
        except (OSError, ValueError, KeyError):
            pass
        time.sleep(0.2)
    failed += 1
    print("WRONG " + what)


def data(name):
    with open(f"{BOX}/data/{name}") as f:
        return json.load(f)


def calls():
    with open(BOX + "/calls") as f:
        return f.read()


os.makedirs(BOX + "/log")
put("log/log.jsonl", json.dumps({"t": now * 1000, "pane": "other", "state": "idle"}) + "\n")
put("gitconfig", "[user]\n\tname = Me\n\temail = me@example.test\n")
put("waits.json", json.dumps({"open": [{"pane": p, "waiting_since": now - s, "kind": "needs", "state": "idle", "group": "holds"} for p, s in (("first", 900), ("other", 300))], "past": []}))
# Says what the screen runs, and then runs it.
put("bin/python3", f'#!/bin/sh\necho "$@" >> {BOX}/calls\nexec {sys.executable} "$@"\n')
put("bin/ph", f'#!/bin/sh\necho "ph $@" >> {BOX}/calls\nexec {PH} "$@" 2>> {BOX}/calls\n')
os.chmod(BOX + "/bin/python3", 0o755), os.chmod(BOX + "/bin/ph", 0o755)
subprocess.run(["git", "init", "-q", BOX + "/work/one"], env=env, check=True)
subprocess.run(["git", "-C", BOX + "/work/one", "commit", "-q", "--allow-empty", "-m", "feat: a thing"], env=env, check=True)

def behind():
    """What this check started and nobody ended: a screen with its numbers, or a count whose screen has gone. Another check may run beside it."""
    all_ = [l.split(None, 2) for l in subprocess.run(["ps", "-axo", "pid,ppid,args"], capture_output=True, text=True).stdout.split("\n") if ROOT + "/" in l]
    return [a for _, parent, a in all_ if ("now.js" in a and BOX in a) or ("count.py" in a and parent == "1")]


daemon = subprocess.Popen([PH, "daemon", SOCK, BOX + "/ph/layout.json", BOX + "/ph/log.jsonl"], env=env, cwd=BOX, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    until("a ph of its own", lambda: os.path.exists(SOCK))
    if set(panes()) & {"phantom", "metrics"}:
        sys.exit("this is not a ph of its own, so no key is sent")
    for name in ("first", "other"):
        ph("new", "-n", name, "/bin/sh")
    ph("new", "-n", "now", ROOT + "/now")
    until("it counts", lambda: data("now.json")["last"] == 1)
    time.sleep(1)
    ph("send", "now", "t"), ph("send", "now", "4800"), ph("send", "now", "--key", "Tab"), ph("send", "now", "2")
    ph("send", "now", "--key", "Tab"), ph("send", "now", "6", "--key", "Enter")
    until("t, 4800, a rest from 2 to 6 and Enter set the target", lambda: data("targets.json")[-1][1:] == [4800, [2, 6]])
    until("the numbers follow at once and not after a minute", lambda: data("now.json")["target_full"] == 240, 15)
    at = data("now.json")["at"]
    time.sleep(1)
    for _ in range(3):
        ph("send", "now", "--key", "Left")
    until("three times left reads the hours before", lambda: f"--hours {at - 3600}" in calls())
    time.sleep(3)
    check = calls().count("--hours")
    until("in one reading", lambda: check == 1, 1)
    ph("send", "now", "--key", "Home"), ph("send", "now", "--key", "Enter"), ph("send", "now", "--key", "Down")
    until("the screen has the hand", lambda: panes()["now"]["focused"], 3)
    ph("send", "now", "--key", "Enter")
    until("Enter, down and Enter go to the second session that waits", lambda: panes()["other"]["focused"], 10)
    ph("send", "now", "--key", "Escape")
    time.sleep(1)
    until("Escape does not end it", lambda: "now" in panes(), 2)
    for key, kind in (("2", "day 0"), ("3", "week 0"), ("4", "month 0")):
        ph("send", "now", key)
        until(f"{key} opens the {kind[:-2]}", lambda: f"report.py {kind} --png" in calls() and any(f.endswith(".png") for f in os.listdir(BOX + "/data/pictures")), 60)
        time.sleep(2)
    n = calls().count("report.py")
    for key in "wmdfsb":
        ph("send", "now", key)
    time.sleep(1)
    until("the letters of the Floor's other screens do nothing here", lambda: calls().count("report.py") == n and panes()["now"]["exit"] == "", 1)
    ph("send", "now", "3")
    time.sleep(2)
    ph("send", "now", "--key", "Left")
    until("left goes to the week before", lambda: "report.py week 1 --png" in calls(), 10)
    time.sleep(1)
    ph("send", "now", "--key", "Escape")
    time.sleep(1)
    until("Escape goes back to now and does not end it", lambda: panes()["now"]["exit"] == "", 2)
    ph("send", "now", "q")
    until("q ends it", lambda: "now" not in panes() or panes()["now"]["exit"] != "", 5)
    # As a screen of the Phactory Floor: lent its pane, and back in it afterwards
    def lent():
        """A shell that lends its pane to the screen, and says how it ended."""
        ph("new", "-n", "floor", "/bin/sh", "-c", f"{ROOT}/now floor; echo it ended with $?; read x")
        ph("focus", "floor")
        time.sleep(3)

    ended = lambda: "it ended with 0" in ph("read", "floor")
    counts = lambda: len([l for l in calls().split("\n") if l.endswith("count.py")])
    lent()
    n = calls().count("report.py day 0")
    ph("send", "floor", "2")
    until("on the Floor 2 is the day", lambda: calls().count("report.py day 0") > n, 10)
    time.sleep(2)
    ph("send", "floor", "--key", "Backspace")
    time.sleep(1)
    until("Backspace goes from the report to now", lambda: not ended(), 1)
    ph("send", "floor", "--key", "Left")
    time.sleep(3)
    ph("send", "floor", "--key", "Backspace")
    time.sleep(1)
    until("and from an earlier hour to now", lambda: not ended(), 1)
    ph("send", "floor", "--key", "Backspace")
    until("and from now back to the Floor, with 0", ended, 5)
    ph("close", "floor")
    time.sleep(1)
    lent()
    ph("send", "floor", "--key", "Enter"), ph("send", "floor", "--key", "Down"), ph("send", "floor", "--key", "Enter")
    until("Enter goes to a session that waits, and the Floor is there again", lambda: panes()["other"]["focused"] and ended(), 10)
    ph("close", "floor")
    time.sleep(1)
    # One count a minute, however many are open: the numbers are fresh, so a second screen makes none.
    count_now = subprocess.run([sys.executable, ROOT + "/count.py"], env=env).returncode
    n = counts()
    lent()
    until("a second screen does not count again", lambda: count_now == 0 and counts() == n, 1)
    ph("send", "floor", "q")
    until("q leads back too", ended, 5)
    time.sleep(1)
    until("and leaves nothing behind that counts", lambda: not behind(), 3)
    far = tempfile.mkdtemp()  # outside of this repository, where nothing stands beside it
    shutil.copy(ROOT + "/now", far + "/now")
    alone = lambda what: subprocess.run([far + "/now", what], env={"PATH": "/usr/bin:/bin", "HOME": far}, capture_output=True, text=True, cwd=far)
    until("now can says yes here", lambda: subprocess.run([ROOT + "/now", "can"], env=env).returncode == 0, 1)
    without = alone("can"), alone("floor")
    until("without the engine it says no, and floor one line", lambda: [r.returncode for r in without] == [1, 1] and without[0].stderr == "" and without[1].stderr.count("\n") == 1, 1)
    # The program that make install puts elsewhere, into a folder with a blank and a quote in its name
    put_in = lambda *more: subprocess.run([ROOT + "/checks/install.sh", far + "/it's a bin", *more], capture_output=True, text=True)
    program = far + "/it's a bin/phactory-metrics"
    until("make install puts a program there that runs this now, twice too", lambda: [put_in().returncode, put_in().returncode, subprocess.run([program, "can"], cwd="/", env=env).returncode] == [0, 0, 0], 1)
    until("and takes it away", lambda: put_in("remove").returncode == 0 and not os.path.exists(program), 1)
    with open(program, "w") as f:
        f.write("somebody else's")
    until("a file that is not ours stays", lambda: put_in().returncode == 1 and put_in("remove").returncode == 1 and open(program).read() == "somebody else's", 1)
    shutil.rmtree(far)
finally:
    daemon.send_signal(signal.SIGTERM)
    try:
        daemon.wait(5)
    except subprocess.TimeoutExpired:
        daemon.kill()
    for left in (SOCK, SOCK + ".lock"):
        if os.path.exists(left):
            os.remove(left)
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
