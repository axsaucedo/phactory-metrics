#!/usr/bin/env python3
"""Plays the keys of the screen for real, in a ph of its own with made-up numbers: a target, back in time, and to a session that waits.

  checks/keys.py    in tmp/keys. The ph that is in use is not touched, and what is started here is ended by its process id.
"""
import json, os, shutil, signal, socket, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX, SOCK, PH = ROOT + "/tmp/keys", f"/tmp/metrics-{os.getpid()}.s", shutil.which("ph")
failed = 0
shutil.rmtree(BOX, ignore_errors=True)
for d in ("work/one", "ph", "data", "bin"):
    os.makedirs(f"{BOX}/{d}")
now = int(time.time())
env = {k: v for k, v in os.environ.items() if not k.startswith("PH_")} | {
    "PH_DIR": BOX + "/ph", "PH_SOCK": SOCK, "PH_NOTIFY_DRY": BOX + "/banners", "PH_CAFFEINATE": "/usr/bin/true", "PH_NO_PHANTOM": "1", "PH_DEFAULT_CMD": "/bin/sh",
    "METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/log", "METRICS_DATA": BOX + "/data", "METRICS_WAITS": BOX + "/waits.json",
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
    for key, kind in (("d", "day 0"), ("w", "week 0"), ("m", "month 0")):
        ph("send", "now", key)
        until(f"{key} opens the {kind[:-2]}", lambda: f"report.py {kind} --png" in calls() and any(f.endswith(".png") for f in os.listdir(BOX + "/data/pictures")), 60)
        time.sleep(2)
    ph("send", "now", "w")
    time.sleep(2)
    ph("send", "now", "--key", "Left")
    until("left goes to the week before", lambda: "report.py week 1 --png" in calls(), 10)
    time.sleep(1)
    ph("send", "now", "--key", "Escape")
    time.sleep(1)
    until("Escape goes back to now and does not end it", lambda: panes()["now"]["exit"] == "", 2)
    ph("send", "now", "q")
    until("q ends it", lambda: "now" not in panes() or panes()["now"]["exit"] != "", 5)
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
